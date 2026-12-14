#!/usr/bin/env python3
"""kit/scripts/_lib.py: the kit's shared subprocess, gh and PR-read plumbing. Stdlib unittest; run: python3 tests/lib_test.py"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "kit" / "scripts"))
import _lib  # noqa: E402

SHA = "a" * 40
PR = {"state": "open", "merged": False, "draft": False, "body": "b",
      "base": {"ref": "main"}, "head": {"ref": "t", "sha": SHA, "repo": {"full_name": "o/r"}}}


class Gh(unittest.TestCase):
    """A fake `gh` on PATH that prints $FAKE_GH."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        g = Path(self.tmp.name) / "gh"
        g.write_text('#!/bin/sh\nprintf "%s" "$FAKE_GH"\n')
        g.chmod(0o755)
        self.old = dict(os.environ)
        os.environ["PATH"] = self.tmp.name + os.pathsep + os.environ["PATH"]

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.old)
        self.tmp.cleanup()

    def facts(self, pr):
        os.environ["FAKE_GH"] = json.dumps(pr)
        return _lib.pr_facts("o/r", 7)

    def test_should_read_the_facts_when_the_reply_is_whole(self):
        f = self.facts(PR)
        self.assertEqual((f["sha"], f["base"], f["ref"], f["repo"]), (SHA, "main", "t", "o/r"))

    def test_should_refuse_a_39_hex_sha(self):
        with self.assertRaisesRegex(_lib.Fail, "head sha"):
            self.facts(dict(PR, head=dict(PR["head"], sha="a" * 39)))

    def test_should_refuse_a_missing_field(self):
        with self.assertRaisesRegex(_lib.Fail, "unexpected gh output"):
            self.facts({k: v for k, v in PR.items() if k != "base"})

    def test_should_refuse_a_body_that_is_not_a_string(self):
        for body in (5, {"x": 1}, True):
            with self.assertRaisesRegex(_lib.Fail, "unexpected gh output"):
                self.facts(dict(PR, body=body))

    def test_should_read_a_null_body_as_empty(self):
        self.assertEqual(self.facts(dict(PR, body=None))["body"], "")

    def test_should_refuse_an_empty_ref_state_or_base(self):
        for pr in (dict(PR, head=dict(PR["head"], ref="")), dict(PR, state=""), dict(PR, base={"ref": ""})):
            with self.assertRaisesRegex(_lib.Fail, "unexpected gh output"):
                self.facts(pr)

    def test_should_refuse_a_reply_that_is_not_json(self):
        os.environ["FAKE_GH"] = "not json"
        with self.assertRaisesRegex(_lib.Fail, "unexpected gh output"):
            _lib.gh_json("repos/o/r")


class Run(unittest.TestCase):
    def test_should_raise_fail_with_the_last_stderr_line_when_the_command_fails(self):
        cmd = [sys.executable, "-c", "import sys; sys.stderr.write('first\\nlast line\\n'); sys.exit(3)"]
        with self.assertRaisesRegex(_lib.Fail, "(?s)exited 3: .*last line"):
            _lib.run(cmd)

    def test_should_return_the_code_and_stripped_stdout_when_the_code_is_allowed(self):
        self.assertEqual(_lib.run([sys.executable, "-c", "print(' x ')"]), (0, "x"))
        self.assertEqual(_lib.run([sys.executable, "-c", "raise SystemExit(1)"], ok=(0, 1)), (1, ""))

    def test_should_raise_fail_when_the_command_is_missing(self):
        with self.assertRaisesRegex(_lib.Fail, "failed"):
            _lib.run(["no-such-command-xyz"])

    def test_should_pass_stdin_and_env_to_the_command(self):
        cmd = [sys.executable, "-c", "import os,sys; print(sys.stdin.read() + os.environ['LIBV'])"]
        self.assertEqual(_lib.run(cmd, stdin="in-", env={"LIBV": "v"}), (0, "in-v"))

    def test_should_match_owner_slash_name_only(self):
        self.assertTrue(_lib.REPO.fullmatch("natsaros7/specter"))
        self.assertFalse(_lib.REPO.fullmatch("no-slash"))


if __name__ == "__main__":
    unittest.main()
