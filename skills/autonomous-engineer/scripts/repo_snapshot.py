#!/usr/bin/env python3
"""Zero-dependency repository preflight snapshot for Autonomous Engineer.

Inspects Git state, detected tech stack / runnable scripts, local agent rules,
and CI/migration folders with bounded Git and metadata reads. Safe for both CLI
use and import from hooks/session-start.py.
"""

from __future__ import annotations

import json
import os
import stat
from itertools import islice
import re
import subprocess
import sys
from time import monotonic
from pathlib import Path
from typing import Any


MAX_METADATA_BYTES = 128 * 1024
MAX_DIRECTORY_ENTRIES = 128


def _run_git(root: Path, args: list[str], deadline: float) -> subprocess.CompletedProcess[bytes] | None:
    remaining = min(1.5, deadline - monotonic())
    if remaining <= 0:
        return None
    try:
        return subprocess.run(
            ["git", "-c", "core.fsmonitor=false", *args], cwd=root,
            capture_output=True, timeout=remaining, check=False,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C"},
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _detect_git(root: Path, deadline: float) -> dict[str, Any]:
    status = _run_git(root, ["status", "--porcelain=v2", "--branch", "-z",
                             "--untracked-files=normal"], deadline)
    if status is None:
        return {"isRepo": None, "dirty": None}
    if status.returncode:
        if status.stderr.startswith(b"fatal: not a git repository"):
            return {"isRepo": False}
        return {"isRepo": None, "dirty": None}

    branch = "unknown"
    staged = unstaged = untracked = 0
    records = iter(status.stdout.split(b"\0"))
    for record in records:
        if record.startswith(b"# branch.head "):
            branch = record[14:].decode("utf-8", "replace")
        elif record.startswith(b"? "):
            untracked += 1
        elif record.startswith((b"1 ", b"2 ", b"u ")):
            staged += record[2:3] != b"."
            unstaged += record[3:4] != b"."
            if record.startswith(b"2 "):
                next(records, None)  # Rename source path is a separate NUL record.

    return {"isRepo": True, "branch": branch, "dirty": bool(staged or unstaged or untracked),
            "staged": staged, "unstaged": unstaged, "untracked": untracked}


def _read_metadata(path: Path) -> str:
    if path.is_symlink():
        raise OSError("symbolic link")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_METADATA_BYTES:
            raise OSError("metadata is not a small regular file")
        value = stream.read(MAX_METADATA_BYTES + 1)
    if len(value) > MAX_METADATA_BYTES:
        raise OSError("metadata size exceeded")
    return value.decode("utf-8", "replace")


def _detect_stack(root: Path) -> dict[str, Any]:
    manifests: list[str] = []
    scripts: list[str] = []
    package_manager: str | None = None

    # Node / JS / TS
    pkg_path = root / "package.json"
    if pkg_path.is_file():
        manifests.append("package.json")
        if (root / "pnpm-lock.yaml").is_file():
            package_manager = "pnpm"
        elif (root / "yarn.lock").is_file():
            package_manager = "yarn"
        elif (root / "bun.lockb").is_file() or (root / "bun.lock").is_file():
            package_manager = "bun"
        else:
            package_manager = "npm"
        try:
            pkg = json.loads(_read_metadata(pkg_path))
            if isinstance(pkg, dict) and isinstance(pkg.get("scripts"), dict):
                scripts.extend(list(pkg["scripts"].keys())[:12])
        except (OSError, json.JSONDecodeError):
            pass

    # Other common manifests
    for fname in (
        "pyproject.toml",
        "requirements.txt",
        "Cargo.toml",
        "go.mod",
        "Makefile",
        "composer.json",
        "Gemfile",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "plugin.json",
    ):
        if (root / fname).is_file():
            manifests.append(fname)

    # Makefile top-level targets (up to 8)
    make_targets: list[str] = []
    makefile = root / "Makefile"
    if makefile.is_file():
        try:
            for line in _read_metadata(makefile).splitlines():
                m = re.match(r"^([a-zA-Z0-9_.-]+)\s*:(?!=)", line)
                if m and not m.group(1).startswith("."):
                    make_targets.append(m.group(1))
                    if len(make_targets) >= 8:
                        break
        except OSError:
            pass

    # Migrations & CI
    migrations: list[str] = []
    for mig_dir in ("supabase/migrations", "prisma/migrations", "migrations", "db/migrate"):
        p = root / mig_dir
        if p.is_dir() and not p.is_symlink() and p.resolve().is_relative_to(root):
            entries = list(islice(p.iterdir(), MAX_DIRECTORY_ENTRIES + 1))
            count = sum(not item.name.startswith(".") for item in entries)
            suffix = "+" if len(entries) > MAX_DIRECTORY_ENTRIES else ""
            migrations.append(f"{mig_dir} ({count}{suffix})")

    ci_workflows: list[str] = []
    gh_workflows = root / ".github" / "workflows"
    if gh_workflows.is_dir() and gh_workflows.resolve().is_relative_to(root):
        ci_workflows = sorted(
            f.name for f in islice(gh_workflows.iterdir(), MAX_DIRECTORY_ENTRIES) if f.is_file() and f.suffix in (".yml", ".yaml")
        )[:6]

    return {
        "manifests": manifests,
        "packageManager": package_manager,
        "npmScripts": scripts,
        "makeTargets": make_targets,
        "migrations": migrations,
        "ciWorkflows": ci_workflows,
    }


def _detect_rules(root: Path) -> list[str]:
    found: list[str] = []
    for rel in ("AGENTS.md", "GEMINI.md", "CLAUDE.md", ".agents", ".agent", "CONTRIBUTING.md"):
        p = root / rel
        if p.exists():
            found.append(rel + ("/" if p.is_dir() else ""))
    return found


def collect_snapshot(root: Path, deadline: float | None = None) -> dict[str, Any]:
    deadline = monotonic() + 3 if deadline is None else deadline
    resolved = root.resolve()
    git = _detect_git(resolved, deadline)
    stack = _detect_stack(resolved)
    rules = _detect_rules(resolved)
    if git.get("isRepo"):
        log = _run_git(resolved, ["log", "-n", "5", "--format=%h %s", "--no-show-signature"], deadline)
        git["recentCommits"] = (log.stdout.decode("utf-8", "replace").splitlines()[:5]
                                if log and log.returncode == 0 else [])
    return {"workspace": str(resolved), "git": git, "stack": stack, "projectRules": rules}


def _label(value: str, max_chars: int = 100, keep_tail: bool = False) -> str:
    # JSON escaping keeps repository-controlled labels on a single line.
    upper = min(len(value), max_chars)
    if upper == len(value):
        encoded = json.dumps(value, ensure_ascii=True)
        if len(encoded) <= max_chars:
            return encoded
    # Truncate whole characters before encoding so we never split an escape.
    for size in range(upper, 0, -1):
        shortened = "..." + value[-size:] if keep_tail else value[:size] + "..."
        encoded = json.dumps(shortened, ensure_ascii=True)
        if len(encoded) <= max_chars:
            return encoded
    return '"..."'


def format_markdown(data: dict[str, Any], max_chars: int = 1500) -> str:
    lines: list[str] = [f"[Repo Snapshot] {_label(data['workspace'], keep_tail=True)}"]
    git = data.get("git", {})
    commits = git.get("recentCommits") or []
    if git.get("isRepo"):
        state = (
            f"dirty (staged:{git['staged']} unstaged:{git['unstaged']} untracked:{git['untracked']})"
            if git.get("dirty")
            else "clean"
        )
        lines.append(f"- Git: branch {_label(git['branch'], max_chars=70)} ({state})")
    elif git.get("isRepo") is False:
        lines.append("- Git: not a git repository")
    else:
        lines.append("- Git: status unknown (unavailable or timed out)")

    stack = data.get("stack", {})
    if stack.get("manifests"):
        lines.append("- Manifests: " + ", ".join(stack["manifests"]))
    if stack.get("npmScripts"):
        pm = stack.get("packageManager") or "npm"
        lines.append(f"- {pm} scripts: " + ", ".join(map(_label, stack["npmScripts"])))
    if stack.get("makeTargets"):
        lines.append("- Make targets: " + ", ".join(stack["makeTargets"]))
    if stack.get("migrations"):
        lines.append("- Migrations: " + ", ".join(stack["migrations"]))
    if stack.get("ciWorkflows"):
        lines.append("- CI workflows: " + ", ".join(map(_label, stack["ciWorkflows"])))

    rules = data.get("projectRules") or []
    if rules:
        lines.append("- Project rules/docs: " + ", ".join(rules))
    if commits:
        lines.append("- Recent commits: " + " | ".join(map(_label, commits[:3])))

    out = "\n".join(lines)
    if len(out) > max_chars:
        out = out[: max_chars - 3].rstrip() + "..."
    return out


def main(argv: list[str]) -> int:
    as_json = "--json" in argv
    positional = [a for a in argv if not a.startswith("-")]
    target = Path(positional[0]) if positional else Path(os.getcwd())
    if not target.is_dir():
        print(f"Error: directory not found: {target}", file=sys.stderr)
        return 1

    data = collect_snapshot(target)
    if as_json:
        print(json.dumps(data, indent=2))
    else:
        print(format_markdown(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))