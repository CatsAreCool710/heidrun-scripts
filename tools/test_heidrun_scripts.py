"""Tests for heidrun_scripts.py: what lint accepts and refuses, and what build writes.

    python -m unittest discover -s tools -p "test_*.py"
"""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import heidrun_scripts as hs  # noqa: E402

GOOD = """; @name hello
; @version 1.0.0
; @summary Say hello
; @description Says hello.
; @category fun
; @author Someone
; @license MIT
; @commands hello
;
alias hello { echo -a hello }
"""


class LintTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def problems(self, text, name="hello"):
        path = self.dir / f"{name}.hex"
        path.write_bytes(text.encode("utf-8"))
        return hs.lint_file(path)

    def test_a_good_script_passes(self):
        self.assertEqual(([], []), self.problems(GOOD))

    def test_each_required_key_is_needed(self):
        for key in hs.REQUIRED:
            text = "\n".join(l for l in GOOD.splitlines() if not l.startswith(f"; @{key} "))
            errors, _ = self.problems(text)
            self.assertIn(f"has no @{key}", errors)

    def test_the_name_matches_the_file(self):
        errors, _ = self.problems(GOOD, name="other")
        self.assertTrue(any("doesn't match its file name" in e for e in errors))

    def test_only_open_licences(self):
        errors, _ = self.problems(GOOD.replace("MIT", "Proprietary"))
        self.assertTrue(any("isn't one of the open-source licences" in e for e in errors))

    def test_versions_are_three_numbers(self):
        errors, _ = self.problems(GOOD.replace("1.0.0", "1.0"))
        self.assertTrue(any("isn't major.minor.patch" in e for e in errors))

    def test_using_the_internet_must_be_said(self):
        text = GOOD.replace("alias hello { echo -a hello }", "alias hello { http.get https://example.org DONE }")
        errors, _ = self.problems(text)
        self.assertIn("uses http without saying so: add it to @uses", errors)
        errors, _ = self.problems(text.replace("; @commands hello", "; @commands hello\n; @uses http"))
        self.assertEqual([], errors)

    def test_a_comment_mentioning_it_doesnt_count(self):
        text = GOOD.replace("alias hello { echo -a hello }", "; http.get would be nice\nalias hello { echo -a hello }")
        self.assertEqual([], self.problems(text)[0])

    def test_a_semicolon_after_text_isnt_a_comment(self):
        text = GOOD.replace("alias hello { echo -a hello }", "alias hello { echo -a one; http.get https://example.org DONE }")
        self.assertIn("uses http without saying so: add it to @uses", self.problems(text)[0])
        text = GOOD.replace("alias hello { echo -a hello }", "alias hello { echo -a hello }   ; http.get later")
        self.assertEqual([], self.problems(text)[0])

    def test_notify_and_raw_are_statements(self):
        errors, _ = self.problems(GOOD.replace("echo -a hello", "notify hello"))
        self.assertIn("uses notify without saying so: add it to @uses", errors)
        errors, _ = self.problems(GOOD.replace("echo -a hello", "raw PRIVMSG x :y"))
        self.assertIn("uses raw without saying so: add it to @uses", errors)

    def test_commands_it_names_exist(self):
        errors, _ = self.problems(GOOD.replace("; @commands hello", "; @commands hello bye"))
        self.assertIn("@commands names bye, but it has no alias bye", errors)

    def test_unknown_keys_and_line_endings(self):
        errors, _ = self.problems(GOOD.replace("; @commands", "; @colour blue\n; @commands"))
        self.assertIn("has @colour, which isn't a metadata key", errors)
        errors, _ = self.problems(GOOD.replace("\n", "\r\n"))
        self.assertIn("has Windows line endings; use LF", errors)

    def test_a_category_is_needed_and_from_the_list(self):
        errors, _ = self.problems(GOOD.replace("; @category fun\n", ""))
        self.assertTrue(any(e.startswith("has no @category") for e in errors), errors)
        errors, _ = self.problems(GOOD.replace("@category fun", "@category silly"))
        self.assertTrue(any(e.startswith("@category silly isn't one of") for e in errors), errors)
        errors, _ = self.problems(GOOD.replace("@category fun", "@category fun games"))
        self.assertEqual([], errors)

    def test_game_is_a_category_now(self):
        errors, _ = self.problems(GOOD.replace("; @commands", "; @game\n; @commands"))
        self.assertIn("has @game; say @category games instead", errors)

    def test_too_big(self):
        errors, _ = self.problems(GOOD + ";" * hs.MAX_BYTES)
        self.assertTrue(any("the most is" in e for e in errors))


class BuildTest(unittest.TestCase):
    def test_the_index_has_each_script_and_its_checksum(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as out:
            root = pathlib.Path(root)
            (root / "scripts").mkdir()
            (root / "scripts" / "hello.hex").write_text(GOOD, encoding="utf-8", newline="\n")
            saved = hs.ROOT, hs.SCRIPTS, hs.REMOVED
            hs.ROOT, hs.SCRIPTS, hs.REMOVED = root, root / "scripts", root / "removed.json"
            try:
                hs.build(out)
            finally:
                hs.ROOT, hs.SCRIPTS, hs.REMOVED = saved
            index = json.loads((pathlib.Path(out) / "index.json").read_text(encoding="utf-8"))
            self.assertEqual(1, index["format"])
            e = index["scripts"][0]
            self.assertEqual(("hello", "1.0.0", ["Someone"], "MIT", ["hello"]),
                             (e["name"], e["version"], e["authors"], e["license"], e["commands"]))
            import hashlib
            self.assertEqual(hashlib.sha256(GOOD.encode()).hexdigest(), e["sha256"])
            self.assertEqual(["fun"], e["categories"])
            self.assertNotIn("game", e)
            self.assertTrue((pathlib.Path(out) / "scripts" / "hello.hex").exists())
            self.assertTrue((pathlib.Path(out) / "hello" / "index.html").exists())


if __name__ == "__main__":
    unittest.main()
