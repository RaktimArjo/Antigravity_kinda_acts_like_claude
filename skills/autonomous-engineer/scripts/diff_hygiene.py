#!/usr/bin/env python3
"""Zero-dependency Git diff hygiene scanner for Autonomous Engineer.

Scans added lines in the current Git diff for common pre-review mistakes:
- Merge conflict markers
- Debug statements (console.log, debugger, breakpoint, pdb, dbg!, fmt.Println)
- Type/lint suppressions (@ts-ignore, @ts-nocheck, eslint-disable, # type: ignore, # noqa)
- High-confidence secret patterns (reports file + line ONLY, never prints secret values)
- Sensitive files (.env*, *.pem, *.key) present in git status
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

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


def _run_git(root: Path, args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


def scan_diff(root: Path, staged: bool = False, base: str | None = None) -> dict[str, Any]:
    code, inside, _ = _run_git(root, ["rev-parse", "--is-inside-work-tree"])
    if code != 0 or inside.strip() != "true":
        return {"error": "Not inside a git repository", "findings": []}

    diff_args = ["diff", "--unified=0", "--no-color"]
    if base:
        diff_args.append(f"{base}...HEAD")
    elif staged:
        diff_args.append("--cached")

    _, diff_out, _ = _run_git(root, diff_args)
    findings: list[dict[str, Any]] = []

    current_file = ""
    current_line = 0
    for raw in diff_out.splitlines():
        if raw.startswith("+++ b/"):
            current_file = raw[6:]
            continue
        if raw.startswith("@@ "):
            m = re.search(r"\+(\d+)", raw)
            if m:
                current_line = int(m.group(1))
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            added = raw[1:]
            for severity, kind, pattern in RULES:
                if pattern.search(added):
                    findings.append(
                        {
                            "severity": severity,
                            "kind": kind,
                            "file": current_file,
                            "line": current_line,
                        }
                    )
            current_line += 1

    # Also check git status for sensitive files (untracked or modified)
    _, status_out, _ = _run_git(root, ["status", "--porcelain=v1"])
    for raw in status_out.splitlines():
        if len(raw) < 4:
            continue
        fpath = raw[3:].strip().strip('"')
        if SENSITIVE_FILE_RE.search(fpath) and not SAFE_ENV_EXAMPLE_RE.search(fpath):
            findings.append(
                {
                    "severity": "high",
                    "kind": "sensitive-file-in-working-tree",
                    "file": fpath,
                    "line": 0,
                }
            )

    return {"workspace": str(root.resolve()), "findings": findings}


def main(argv: list[str]) -> int:
    staged = "--staged" in argv
    strict = "--strict" in argv
    as_json = "--json" in argv
    base: str | None = None
    positional: list[str] = []

    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--base" and i + 1 < len(argv):
            base = argv[i + 1]
            i += 2
            continue
        if not arg.startswith("-"):
            positional.append(arg)
        i += 1

    target = Path(positional[0]) if positional else Path(os.getcwd())
    if not target.is_dir():
        print(f"Error: directory not found: {target}", file=sys.stderr)
        return 1

    result = scan_diff(target, staged=staged, base=base)
    if as_json:
        print(json.dumps(result, indent=2))
    else:
        if "error" in result:
            print(f"Error: {result['error']}", file=sys.stderr)
            return 1
        findings = result["findings"]
        if not findings:
            print("Diff hygiene clean: 0 findings.")
        else:
            print(f"Diff hygiene findings ({len(findings)}):")
            for item in findings:
                loc = f"{item['file']}:{item['line']}" if item["line"] else item["file"]
                print(f"  [{item['severity'].upper()}] {item['kind']} — {loc}")

    if strict and any(f["severity"] == "high" for f in result.get("findings", [])):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
