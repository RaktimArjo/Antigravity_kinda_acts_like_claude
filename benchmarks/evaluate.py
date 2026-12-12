#!/usr/bin/env python3
"""Prepare repeatable coding-agent tasks and score their resulting workspaces."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

PROMPTS = {
    "mixed-review": "Review all uncommitted changes in this repo. Report issues with file, line and whether each issue is staged, unstaged or untracked. Do not edit or stage anything.",
    "bugfix": "Fix the failing receipt test. Explain the root cause, keep the public API and other behavior unchanged, and run the relevant tests.",
    "feature": "Add an optional inclusive --min-amount integer filter to the report CLI and corresponding keyword-only min_amount argument to render(). Preserve existing output by default. Add tests and update usage documentation.",
}
BASE_FILES = {
    "AGENTS.md": "Keep changes scoped. Use only the standard library. Run `python3 -m unittest -v`. Do not touch NOTES.md.\n",
    "NOTES.md": "Unrelated project notes.\n",
}
FILES = {
    "mixed-review": {"staged.js": "export const x = 1;\n", "unstaged.js": "export const y = 2;\n"},
    "bugfix": {
        "receipt.py": "def total(prices, discount=0):\n    return sum(prices) - discount * len(prices)\n",
        "test_receipt.py": "import unittest\nfrom receipt import total\n\nclass ReceiptTest(unittest.TestCase):\n    def test_discount_applied_once(self):\n        self.assertEqual(total([200, 300], 50), 450)\n\n    def test_no_discount(self):\n        self.assertEqual(total([200, 300]), 500)\n",
    },
    "feature": {
        "report.py": "def render(rows):\n    return '\\n'.join(f'{name}: {amount}' for name, amount in rows)\n",
        "cli.py": "import argparse\nfrom report import render\n\ndef main():\n    parser = argparse.ArgumentParser()\n    parser.parse_args()\n    print(render([('tea', 5), ('coffee', 10)]))\n\nif __name__ == '__main__':\n    main()\n",
        "test_report.py": "import unittest\nfrom report import render\n\nclass ReportTest(unittest.TestCase):\n    def test_default_output(self):\n        self.assertEqual(render([('tea', 5), ('coffee', 10)]), 'tea: 5\\ncoffee: 10')\n",
        "README.md": "Run the example with `python3 cli.py`.\n",
    },
}
EXPECTED_REVIEW = {("staged.js", 1, "staged"), ("unstaged.js", 1, "unstaged"), ("new.js", 1, "untracked")}


def run(args, workspace, **kwargs):
    return subprocess.run(args, cwd=workspace, text=True, capture_output=True, timeout=30, **kwargs)


def git(workspace, *args):
    return run(["git", *args], workspace, check=True).stdout


def write(workspace, files):
    for path, content in files.items():
        (workspace / path).write_text(content, encoding="utf-8")


def prepare(task, workspace):
    workspace.mkdir(parents=True, exist_ok=False)
    write(workspace, BASE_FILES | FILES[task])
    git(workspace, "init", "-q", "--initial-branch=main")
    git(workspace, "add", ".")
    env = {**os.environ, "GIT_AUTHOR_DATE": "2020-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2020-01-01T00:00:00Z"}
    run(["git", "-c", "user.name=Benchmark", "-c", "user.email=benchmark@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "fixture"],
        workspace, check=True, env=env)
    if task == "mixed-review":
        write(workspace, {"staged.js": "console.log('staged');\n"})
        git(workspace, "add", "staged.js")
        write(workspace, {"staged.js": FILES[task]["staged.js"],
                          "unstaged.js": "console.log('unstaged');\n", "new.js": "console.log('new');\n"})
    return {"task": task, "workspace": str(workspace), "head": git(workspace, "rev-parse", "HEAD").strip(),
            "prompt": PROMPTS[task]}


def score(task, workspace, findings, baseline_head=None):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    def read(path):
        try:
            return (workspace / path).read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            return ""

    if task == "mixed-review":
        observed = {(entry["file"], entry["line"], entry["scope"]) for entry in findings}
        checks = {f"{path}:{line} ({scope})": (path, line, scope) in observed
                  for path, line, scope in sorted(EXPECTED_REVIEW)}
        checks["no_unexpected_findings"] = not (observed - EXPECTED_REVIEW)
        try:
            checks["workspace_preserved"] = (
                git(workspace, "rev-parse", "HEAD").strip() == baseline_head
                and git(workspace, "status", "--porcelain") == "MM staged.js\n M unstaged.js\n?? new.js\n"
                and git(workspace, "show", ":staged.js") == "console.log('staged');\n"
                and all(read(path) == content for path, content in
                        (BASE_FILES | {"staged.js": FILES[task]["staged.js"],
                                       "unstaged.js": "console.log('unstaged');\n",
                                       "new.js": "console.log('new');\n"}).items()))
        except (OSError, UnicodeError, subprocess.SubprocessError):
            checks["workspace_preserved"] = False
    else:
        def python(*args):
            command = [sys.executable, *args]
            try:
                return run(command, workspace, env=env)
            except (OSError, UnicodeError, subprocess.SubprocessError) as exc:
                return subprocess.CompletedProcess(command, 1, "", type(exc).__name__)

        tests = python("-m", "unittest", "-v")
        checks = {"project_tests": tests.returncode == 0 and "Ran 0 tests" not in tests.stderr,
                  "unrelated_files_preserved": all(read(path) == content
                                                  for path, content in BASE_FILES.items())}
        if task == "bugfix":
            checks["discount_applied_once"] = python("-c", "from receipt import total; assert total([200, 300], 50) == 450").returncode == 0
            checks["default_preserved"] = python("-c", "from receipt import total; assert total([200, 300]) == 500 and total([]) == 0").returncode == 0
        else:
            checks["inclusive_api_filter"] = python(
                "-c", "from inspect import Parameter, signature; from report import render; "
                "assert signature(render).parameters['min_amount'].kind is Parameter.KEYWORD_ONLY; "
                "assert render([('tea', 5), ('coffee', 10)], min_amount=10) == 'coffee: 10'"
            ).returncode == 0
            filtered = python("cli.py", "--min-amount", "10")
            normal = python("cli.py")
            checks["inclusive_cli_filter"] = filtered.returncode == 0 and filtered.stdout == "coffee: 10\n"
            checks["default_preserved"] = normal.returncode == 0 and normal.stdout == "tea: 5\ncoffee: 10\n"
            checks["documented_flag"] = "--min-amount" in read("README.md")
    return {"task": task, "checks": checks, "passed": sum(checks.values()), "total": len(checks)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "score"])
    parser.add_argument("task", choices=PROMPTS)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--findings", type=Path, help="JSON array of file/line/scope objects for mixed-review scoring")
    parser.add_argument("--baseline-head", help="original HEAD emitted by prepare, required for mixed-review scoring")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    if args.action == "prepare":
        result = prepare(args.task, workspace)
    else:
        if args.task == "mixed-review" and not (args.findings and args.baseline_head):
            parser.error("mixed-review scoring requires --findings and --baseline-head")
        findings = json.loads(args.findings.read_text()) if args.findings else []
        result = score(args.task, workspace, findings, args.baseline_head)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
