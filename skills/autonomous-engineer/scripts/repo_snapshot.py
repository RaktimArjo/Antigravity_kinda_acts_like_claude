#!/usr/bin/env python3
"""Zero-dependency repository preflight snapshot for Autonomous Engineer.

Inspects Git state, detected tech stack / runnable scripts, local agent rules,
and CI/migration folders in one fast call (<200ms typical). Safe for both CLI
use and import from hooks/session-start.py.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def _run_git(root: Path, args: list[str], timeout: float = 1.5) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.rstrip("\r\n")
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _detect_git(root: Path) -> dict[str, Any]:
    inside = _run_git(root, ["rev-parse", "--is-inside-work-tree"])
    if inside != "true":
        return {"isRepo": False}

    branch = _run_git(root, ["rev-parse", "--abbrev-ref", "HEAD"]) or "unknown"
    status_raw = _run_git(root, ["status", "--porcelain=v1"]) or ""
    staged = unstaged = untracked = 0
    for line in status_raw.splitlines():
        if not line:
            continue
        if line.startswith("??"):
            untracked += 1
        else:
            if line[0] != " ":
                staged += 1
            if len(line) > 1 and line[1] != " ":
                unstaged += 1

    log_raw = _run_git(root, ["log", "-n", "5", "--oneline"]) or ""
    recent_commits = [line for line in log_raw.splitlines() if line][:5]

    return {
        "isRepo": True,
        "branch": branch,
        "dirty": (staged + unstaged + untracked) > 0,
        "staged": staged,
        "unstaged": unstaged,
        "untracked": untracked,
        "recentCommits": recent_commits,
    }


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
            pkg = json.loads(pkg_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(pkg.get("scripts"), dict):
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
            for line in makefile.read_text(encoding="utf-8", errors="replace").splitlines():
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
        if p.is_dir():
            count = sum(1 for item in p.iterdir() if not item.name.startswith("."))
            migrations.append(f"{mig_dir} ({count})")

    ci_workflows: list[str] = []
    gh_workflows = root / ".github" / "workflows"
    if gh_workflows.is_dir():
        ci_workflows = sorted(
            f.name for f in gh_workflows.iterdir() if f.is_file() and f.suffix in (".yml", ".yaml")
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


def collect_snapshot(root: Path) -> dict[str, Any]:
    resolved = root.resolve()
    return {
        "workspace": str(resolved),
        "git": _detect_git(resolved),
        "stack": _detect_stack(resolved),
        "projectRules": _detect_rules(resolved),
    }


def format_markdown(data: dict[str, Any], max_chars: int = 1500) -> str:
    lines: list[str] = [f"[Repo Snapshot] {data['workspace']}"]

    git = data.get("git", {})
    if git.get("isRepo"):
        state = (
            f"dirty (staged:{git['staged']} unstaged:{git['unstaged']} untracked:{git['untracked']})"
            if git.get("dirty")
            else "clean"
        )
        lines.append(f"- Git: branch `{git['branch']}` ({state})")
        commits = git.get("recentCommits") or []
        if commits:
            lines.append("- Recent commits: " + " | ".join(commits[:3]))
    else:
        lines.append("- Git: not a git repository")

    stack = data.get("stack", {})
    if stack.get("manifests"):
        lines.append("- Manifests: " + ", ".join(stack["manifests"]))
    if stack.get("npmScripts"):
        pm = stack.get("packageManager") or "npm"
        lines.append(f"- {pm} scripts: " + ", ".join(stack["npmScripts"]))
    if stack.get("makeTargets"):
        lines.append("- Make targets: " + ", ".join(stack["makeTargets"]))
    if stack.get("migrations"):
        lines.append("- Migrations: " + ", ".join(stack["migrations"]))
    if stack.get("ciWorkflows"):
        lines.append("- CI workflows: " + ", ".join(stack["ciWorkflows"]))

    rules = data.get("projectRules") or []
    if rules:
        lines.append("- Project rules/docs: " + ", ".join(rules))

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
