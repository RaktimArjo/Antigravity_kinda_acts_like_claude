import json
import os
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/autonomous-engineer/scripts"


class PluginTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.repo = self.folder / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        (self.repo / "tracked.js").write_text("const x = 1;\n")
        self.git("add", ".")
        self.git("commit", "-qm", "baseline")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "commit.gpgsign=false", "-c",
                                        "core.hooksPath=/dev/null", *args], cwd=self.repo, text=True).strip()

    def scan(self, *args, target=None, env=None):
        proc = subprocess.run(["python3", str(SCRIPTS / "diff_hygiene.py"),
                               str(target or self.repo), "--json", *args],
                              text=True, capture_output=True, timeout=12, env=env)
        return proc.returncode, json.loads(proc.stdout)

    def hook(self, payload, env=None):
        result = subprocess.run(["python3", str(ROOT / "hooks/session-start.py")],
                                input=payload, text=True, capture_output=True,
                                timeout=5, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_working_tree_keeps_staged_content_even_when_reverted(self):
        f = self.repo / "tracked.js"
        f.write_text("console.log(1);\n")
        self.git("add", "tracked.js")
        f.write_text("const x = 1;\n")
        (self.repo / "dir").mkdir()
        (self.repo / "dir/new file.js").write_text("console.log(2);\n")
        (self.repo / "another.js").write_text("let y;\n")
        self.git("add", "another.js")
        (self.repo / "another.js").write_text("let y;\nconsole.log(3);\n")
        code, data = self.scan("--worktree")
        self.assertEqual(code, 0)
        self.assertEqual(data["status"], "complete")
        self.assertEqual({(f["file"], f["line"], tuple(f["scopes"])) for f in data["findings"]},
                         {("tracked.js", 1, ("staged",)), ("dir/new file.js", 1, ("untracked",)),
                          ("another.js", 2, ("unstaged",))})

    def test_patch_hunks_ignore_git_inter_hunk_context_configuration(self):
        f = self.repo / "tracked.js"
        f.write_text("let a;\n\nlet b;\n")
        self.git("add", ".")
        self.git("commit", "-qm", "blank context baseline")
        self.git("config", "diff.interHunkContext", "4")
        self.git("config", "diff.suppressBlankEmpty", "true")
        f.write_text("console.log(1);\n\nconsole.log(2);\n")
        code, data = self.scan()
        self.assertEqual(code, 0)
        self.assertEqual([finding["line"] for finding in data["findings"]], [1, 3])

    def test_staged_scope_keeps_quoted_paths_and_redacts_matches(self):
        name = 'dir/tab\tquoted ü.js'
        (self.repo / "dir").mkdir()
        value = "sk-" + "x" * 24
        (self.repo / name).write_text(f"const token = '{value}';\n+++ console.log(1);\n", encoding="utf-8")
        (self.repo / ".env.example").write_text("placeholder\n")
        self.git("add", ".")
        (self.repo / "tracked.js").write_text("console.log(2);\n")
        code, data = self.scan("--staged", "--strict")
        self.assertEqual(code, 1)
        self.assertEqual(data["scopesChecked"], ["staged"])
        self.assertEqual([(x["file"], x["line"]) for x in data["findings"]], [(name, 1), (name, 2)])
        self.assertNotIn(value, json.dumps(data))

    def test_scanner_reports_failed_git_diff_as_partial_when_other_scopes_pass(self):
        bindir = self.folder / "failing-bin"
        bindir.mkdir()
        git = bindir / "git"
        git.write_text(f"#!{sys.executable}\nimport os, shutil, sys\n"
                       "if 'diff' in sys.argv and '--cached' in sys.argv: sys.exit(3)\n"
                       "real = shutil.which('git', path=os.environ['REAL_PATH'])\n"
                       "os.execv(real, [real, *sys.argv[1:]])\n")
        git.chmod(0o700)
        env = {**os.environ, "REAL_PATH": os.environ["PATH"],
               "PATH": str(bindir) + os.pathsep + os.environ["PATH"]}
        code, data = self.scan("--worktree", env=env)
        self.assertEqual(code, 2)
        self.assertEqual(data["status"], "partial")
        self.assertEqual(data["scopesChecked"], ["unstaged", "untracked"])
        self.assertEqual(data["errors"][0]["scope"], "staged")

    def test_branch_scope_excludes_local_changes(self):
        base = self.git("rev-parse", "HEAD")
        (self.repo / "committed.js").write_text("console.log(1);\n")
        (self.repo / ".env.private").write_text("placeholder\n")
        self.git("add", ".")
        self.git("commit", "-qm", "branch")
        (self.repo / ".env.local").write_text("placeholder\n")
        code, data = self.scan("--base", base)
        self.assertEqual(code, 0)
        self.assertEqual({f["file"] for f in data["findings"]}, {"committed.js", ".env.private"})

    def test_invalid_base_is_not_clean(self):
        code, data = self.scan("--base", "no-such-ref")
        self.assertEqual(code, 2)
        self.assertEqual(data["status"], "error")

    def test_non_repo_is_not_clean(self):
        code, data = self.scan(target=self.folder)
        self.assertEqual(code, 2)
        self.assertEqual(data["status"], "error")

    def test_unsafe_untracked_reads_are_disclosed(self):
        (self.repo / "linked.js").symlink_to(self.repo / "tracked.js")
        (self.repo / "blob").write_bytes(b"\0binary")
        (self.repo / "large").write_bytes(b"x" * (1024 * 1024 + 1))
        code, data = self.scan("--worktree")
        self.assertEqual(code, 2)
        self.assertEqual(data["status"], "partial")
        self.assertEqual({item["file"] for item in data["skipped"]}, {"linked.js", "blob", "large"})

    def test_missing_git_returns_a_structured_error(self):
        bindir = self.folder / "empty-bin"
        bindir.mkdir()
        (bindir / "python3").symlink_to(sys.executable)
        code, data = self.scan(env={**os.environ, "PATH": str(bindir)})
        self.assertEqual(code, 2)
        self.assertIn("FileNotFoundError", data["errors"][0]["message"])

    def test_hook_reports_unknown_when_git_status_times_out(self):
        bindir = self.folder / "slow-bin"
        bindir.mkdir()
        git = bindir / "git"
        git.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(10)\n")
        git.chmod(0o700)
        (self.repo / "package.json").write_text("{}")
        response = self.hook(json.dumps({"cwd": str(self.repo)}),
                             env={**os.environ, "PATH": str(bindir) + os.pathsep + os.environ["PATH"]})
        summary = response["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("unknown", summary)
        self.assertNotIn("clean", summary)

    def test_hook_rejects_wrong_payload_shapes(self):
        for payload in ("[]", "{", '{"workspacePaths":[123]}'):
            with self.subTest(payload=payload):
                self.assertEqual(self.hook(payload), {})

    def test_hook_summarizes_distinct_valid_roots(self):
        other = self.folder / "other"
        other.mkdir()
        (other / "package.json").write_text("{}")
        payload = json.dumps({"workspacePaths": [str(self.folder / "absent"),
                                                 str(self.repo), str(self.repo), str(other)]})
        response = self.hook(payload)
        summary = response["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertEqual(summary.count("[Repo Snapshot]"), 2)
        self.assertIn(str(other), summary)
        self.assertIn("package.json", summary)

    def test_long_unicode_roots_keep_status_and_manifest_context(self):
        parent = self.folder / ("界" * 75)
        parent.mkdir()
        roots = [parent / ("界" * 75 + str(i)) for i in range(4)]
        for root in roots:
            root.mkdir()
            (root / "package.json").write_text("{}")
        response = self.hook(json.dumps({"workspacePaths": [str(root) for root in roots]}))
        summary = response["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertEqual(summary.count("not a git repository"), 4)
        self.assertEqual(summary.count("package.json"), 4)
        self.assertLessEqual(len(summary), 1400)

    def test_hook_uses_cwd_if_no_valid_workspace_root(self):
        response = self.hook(json.dumps({"workspacePaths": [None], "cwd": str(self.repo)}))
        self.assertIn("injectSteps", response)


if __name__ == "__main__":
    unittest.main()
