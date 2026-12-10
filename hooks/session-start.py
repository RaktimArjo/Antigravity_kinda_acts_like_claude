#!/usr/bin/env python3
"""Antigravity SessionStart hook for Autonomous Engineer.

Runs once at conversation startup to inject a compact, read-only repository
snapshot (Git branch/state, recent commits, detected manifests/scripts, and
project-local rules) as a systemMessage. Always fails open with `{}` so
session startup is never blocked.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def _emit(payload: dict) -> int:
    sys.stdout.write(json.dumps(payload))
    sys.stdout.flush()
    return 0


def main() -> int:
    try:
        raw = sys.stdin.read()
        event = json.loads(raw) if raw.strip() else {}
    except Exception:
        return _emit({})

    workspace_paths = event.get("workspacePaths")
    target_str = None
    if isinstance(workspace_paths, list) and workspace_paths:
        target_str = workspace_paths[0]
    elif isinstance(event.get("cwd"), str) and event["cwd"]:
        target_str = event["cwd"]

    if not target_str:
        return _emit({})

    target = Path(target_str)
    if not target.is_dir():
        return _emit({})

    try:
        sys.dont_write_bytecode = True
        plugin_root = Path(__file__).resolve().parent.parent
        scripts_dir = plugin_root / "skills" / "autonomous-engineer" / "scripts"
        sys.path.insert(0, str(scripts_dir))
        import repo_snapshot  # type: ignore

        snapshot = repo_snapshot.collect_snapshot(target)
        # Skip injecting noise if the folder has neither a git repo nor recognized manifests/rules
        has_signal = (
            snapshot.get("git", {}).get("isRepo")
            or snapshot.get("stack", {}).get("manifests")
            or snapshot.get("projectRules")
        )
        if not has_signal:
            return _emit({})

        summary = repo_snapshot.format_markdown(snapshot, max_chars=1400)
        return _emit(
            {
                "injectSteps": [
                    {
                        "systemMessage": {
                            "systemMessage": summary,
                        }
                    }
                ]
            }
        )
    except Exception:
        return _emit({})


if __name__ == "__main__":
    raise SystemExit(main())
