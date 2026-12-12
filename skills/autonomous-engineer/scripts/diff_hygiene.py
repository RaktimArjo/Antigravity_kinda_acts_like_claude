#!/usr/bin/env python3
"""Zero-dependency Git diff hygiene scanner for Autonomous Engineer.

Scans added text lines in the selected Git scope for common pre-review mistakes:
- Merge conflict markers
- Debug statements (console.log, debugger, breakpoint, pdb, dbg!, fmt.Println)
- Type/lint suppressions (@ts-ignore, @ts-nocheck, eslint-disable, # type: ignore, # noqa)
- High-confidence secret patterns (reports file + line ONLY, never prints secret values)
- Sensitive filenames in the selected scope

This is a hygiene heuristic, not a security or secret-scanning audit.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, NoReturn

RULES: list[tuple[str, str, re.Pattern[str]]] = [
    ("high", "conflict-marker", re.compile(r"^(<{7}\s|={7}$|>{7}\s)")),
    (
        "high",
        "potential-secret",
        re.compile(
            r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
            r"sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----)"
        ),
    ),
    (
        "medium",
        "type-or-lint-suppression",
        re.compile(r"(@ts-ignore|@ts-nocheck|eslint-disable|#\s*type:\s*ignore|#\s*noqa\b)"),
    ),
    (
        "low",
        "debug-statement",
        re.compile(
            r"(\bconsole\.log\s*\(|\bdebugger\b|\bbreakpoint\s*\(|"
            r"\bpdb\.set_trace\s*\(|\bdbg!\s*\(|\bfmt\.Println\s*\()"
        ),
    ),
]

SENSITIVE_FILE_RE = re.compile(r"(^|/)\.env(\.[^/]+)?$|\.(pem|key|p12|pfx)$", re.IGNORECASE)
SAFE_ENV_EXAMPLE_RE = re.compile(r"\.env\.(example|sample|template)$", re.IGNORECASE)


MAX_UNTRACKED_BYTES = 1024 * 1024
MAX_UNTRACKED_FILES = 250


class ScanError(Exception):
    pass


def _run_git(root: Path, args: list[str]) -> bytes:
    operation = args[0]
    try:
        proc = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", *args], cwd=root, capture_output=True, timeout=5, check=False,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
    except subprocess.TimeoutExpired as exc:
        raise ScanError(f"git {operation} timed out") from exc
    except OSError as exc:
        raise ScanError(f"git {operation} could not start ({type(exc).__name__})") from exc
    if proc.returncode:
        # Git stderr can contain arbitrary repository data or credentials.
        raise ScanError(f"git {operation} failed (exit {proc.returncode})")
    return proc.stdout


_GIT_ESCAPES = {ord(k): v for k, v in zip('abtnvfr"\\', b'\a\b\t\n\v\f\r"\\')}
_GIT_ESCAPE = re.compile(rb'\\([0-7]{3}|.)')


def _patch_path(raw: bytes) -> str:
    # Git can append a tab to a patch filename containing spaces even if it
    # also C-quotes the filename for control or non-ASCII characters.
    raw = raw.removesuffix(b"\t")
    if raw.startswith(b'"') and raw.endswith(b'"'):
        def unescape(match: re.Match[bytes]) -> bytes:
            value = match[1]
            return bytes([int(value, 8) if len(value) == 3 else _GIT_ESCAPES.get(value[0], value[0])])

        raw = _GIT_ESCAPE.sub(unescape, raw[1:-1])
    return os.fsdecode(raw.removeprefix(b"b/"))


def _added_lines(patch: bytes):
    path = ""
    line = 0
    for raw in patch.split(b"\n"):
        if raw.startswith(b"diff --git "):
            path, line = "", 0
        elif line == 0 and raw.startswith(b"+++ ") and raw[4:] != b"/dev/null":
            path = _patch_path(raw[4:])
        elif match := re.match(rb"^@@ -\d+(?:,\d+)? \+(\d+)", raw):
            line = int(match[1])
        elif path and line and raw.startswith((b"+", b" ")):
            if raw.startswith(b"+"):
                yield path, line, raw[1:].decode("utf-8", "replace")
            line += 1


def _untracked_text(root: Path, path: str) -> str:
    target = root / path
    if not target.resolve().is_relative_to(root) or target.is_symlink():
        raise ScanError("symbolic link or path outside repository")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(target, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ScanError("not a regular file")
        if info.st_size > MAX_UNTRACKED_BYTES:
            raise ScanError("exceeds untracked file size limit")
        data = stream.read(MAX_UNTRACKED_BYTES + 1)
    if len(data) > MAX_UNTRACKED_BYTES:
        raise ScanError("exceeds untracked file size limit")
    if b"\x00" in data:
        raise ScanError("binary content")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ScanError("non-UTF-8 content") from exc


def scan_diff(root: Path, staged: bool = False, base: str | None = None,
              worktree: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {
        "workspace": str(root), "status": "error", "findings": [],
        "scopesChecked": [], "errors": [], "skipped": [],
    }
    found: dict[tuple, dict[str, Any]] = {}

    def finding(scope, severity, kind, path, line=0, text=None):
        key = (kind, path, line, text)
        item = found.setdefault(key, {"severity": severity, "kind": kind,
                                      "file": path, "line": line, "scopes": []})
        if scope not in item["scopes"]:
            item["scopes"].append(scope)

    def filename(scope, path):
        if SENSITIVE_FILE_RE.search(path) and not SAFE_ENV_EXAMPLE_RE.search(path):
            finding(scope, "high", "sensitive-file", path)

    def content(scope, path, line, text):
        for severity, kind, pattern in RULES:
            if pattern.search(text):
                finding(scope, severity, kind, path, line, text)

    try:
        top = _run_git(root, ["rev-parse", "--show-toplevel"])
        root = Path(os.fsdecode(top.removesuffix(b"\n"))).resolve()
        result["workspace"] = str(root)
        if base is not None:
            ref = _run_git(root, ["rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}"])
            scopes = {"branch": [f"{ref.decode('ascii').strip()}...HEAD"]}
        elif staged:
            scopes = {"staged": ["--cached"]}
        elif worktree:
            scopes = {"staged": ["--cached"], "unstaged": [], "untracked": []}
        else:
            scopes = {"unstaged": []}
    except (ScanError, OSError, ValueError) as exc:
        result["errors"].append({"scope": "setup", "message": str(exc) if isinstance(exc, ScanError) else "Invalid repository path"})
        return result

    for scope, revision in scopes.items():
        try:
            if scope == "untracked":
                paths = _run_git(root, ["ls-files", "--others", "--exclude-standard", "-z"]).split(b"\0")[:-1]
                for index, raw in enumerate(paths):
                    path = os.fsdecode(raw)
                    filename(scope, path)
                    if index >= MAX_UNTRACKED_FILES:
                        continue
                    try:
                        text = _untracked_text(root, path)
                    except (OSError, RuntimeError, ScanError) as exc:
                        reason = str(exc) if isinstance(exc, ScanError) else "could not read file safely"
                        result["skipped"].append({"scope": scope, "file": path, "reason": reason})
                        continue
                    for line, value in enumerate(text.split("\n"), 1):
                        content(scope, path, line, value.rstrip("\r"))
                if len(paths) > MAX_UNTRACKED_FILES:
                    result["skipped"].append({"scope": scope, "reason": "untracked file count limit exceeded",
                                              "count": len(paths) - MAX_UNTRACKED_FILES})
            else:
                args = ["diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--ignore-submodules=all"]
                names = _run_git(root, [*args, "--name-only", "-z", "--diff-filter=ACMRTUXB", *revision, "--"])
                for name in names.split(b"\0")[:-1]:
                    filename(scope, os.fsdecode(name))
                patch = _run_git(root, [*args, "--unified=0", "--inter-hunk-context=0", "--no-color", "--no-relative", "--no-indent-heuristic",
                                        "--src-prefix=a/", "--dst-prefix=b/", "--output-indicator-new=+",
                                        "--output-indicator-old=-", "--output-indicator-context= ", *revision, "--"])
                for path, line, value in _added_lines(patch):
                    content(scope, path, line, value.rstrip("\r"))
                if scope in {"staged", "unstaged"} and _run_git(root, ["ls-files", "--unmerged", "-z"]):
                    result["skipped"].append({"scope": scope, "reason": "unmerged paths require manual review"})
            result["scopesChecked"].append(scope)
        except ScanError as exc:
            result["errors"].append({"scope": scope, "message": str(exc)})

    result["findings"] = list(found.values())
    if not result["errors"] and not result["skipped"]:
        result["status"] = "complete"
    elif result["scopesChecked"] or found:
        result["status"] = "partial"
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise ScanError("invalid arguments (see --help)")


def main(argv: list[str]) -> int:
    parser = Parser(description=__doc__)
    parser.add_argument("workspace", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="exit 1 for high-severity findings on a complete scan")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--worktree", action="store_true", help="scan staged, unstaged and non-ignored untracked changes")
    mode.add_argument("--staged", action="store_true", help="scan staged changes only (default: unstaged only)")
    mode.add_argument("--base", help="scan merge-base to HEAD, without local changes")
    try:
        options = parser.parse_args(argv)
    except ScanError as exc:
        if "--json" in argv:
            print(json.dumps({"status": "error", "findings": [], "scopesChecked": [], "skipped": [],
                              "errors": [{"scope": "setup", "message": str(exc)}]}))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 2
    result = scan_diff(options.workspace, staged=options.staged, base=options.base, worktree=options.worktree)
    if options.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Diff hygiene: {result['status']} ({len(result['findings'])} findings; "
              f"scopes: {', '.join(result['scopesChecked']) or 'none'}).")
        for item in result["findings"]:
            loc = ascii(item["file"]) + (f":{item['line']}" if item["line"] else "")
            print(f"  [{item['severity'].upper()}] {item['kind']} — {loc} ({', '.join(item['scopes'])})")
        for issue in result["errors"] + result["skipped"]:
            path = f" {ascii(issue['file'])}" if "file" in issue else ""
            print(f"  [{issue['scope']}]{path}: {issue.get('message') or issue['reason']}", file=sys.stderr)
    if result["status"] != "complete":
        return 2
    return int(options.strict and any(f["severity"] == "high" for f in result["findings"]))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
