import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HARNESS = Path(__file__).resolve().parents[1] / "benchmarks/evaluate.py"


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.workspace = self.root / "workspace"

    def run_harness(self, action, task, *args):
        result = subprocess.run([sys.executable, str(HARNESS), action, task, str(self.workspace), *args],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_review_grader_detects_head_change(self):
        prepared = self.run_harness("prepare", "mixed-review")
        path = self.root / "findings.json"
        path.write_text(json.dumps([{"file": file, "line": 1, "scope": scope}
                                    for file, scope in [("staged.js", "staged"),
                                                        ("unstaged.js", "unstaged"),
                                                        ("new.js", "untracked")]]))
        git = ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
               "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
        # Change HEAD in an alternate index without disturbing the benchmark's index or working tree.
        env = {**os.environ, "GIT_INDEX_FILE": str(self.root / "alternate-index")}
        subprocess.run([*git, "read-tree", "HEAD"], cwd=self.workspace, check=True, env=env)
        subprocess.run([*git, "commit", "--allow-empty", "-qm", "unrequested commit"],
                       cwd=self.workspace, check=True, env=env)
        score = self.run_harness("score", "mixed-review", "--findings", str(path),
                                 "--baseline-head", prepared["head"])
        self.assertFalse(score["checks"]["workspace_preserved"])

    def test_feature_grader_handles_missing_files_and_requires_keyword_only(self):
        self.run_harness("prepare", "feature")
        (self.workspace / "README.md").unlink()
        (self.workspace / "NOTES.md").unlink()
        (self.workspace / "report.py").write_text(
            "def render(rows, min_amount=None):\n"
            "    return '\\n'.join(f'{n}: {a}' for n, a in rows if min_amount is None or a >= min_amount)\n")
        checks = self.run_harness("score", "feature")["checks"]
        self.assertFalse(checks["documented_flag"])
        self.assertFalse(checks["unrelated_files_preserved"])
        self.assertFalse(checks["inclusive_api_filter"])
        self.assertTrue(checks["default_preserved"])
