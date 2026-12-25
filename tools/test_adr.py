#!/usr/bin/env python3
"""Tests for sker-adr's new_adr.py and check_adr.py, each in a git repository of its own in a
temporary folder. Usage: python3 tools/test_adr.py"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "packages/sker-project/.apm/skills/sker-adr/scripts"
FIRST, SECOND, THIRD = "2026-01-01T12:00:00Z", "2026-01-02T12:00:00Z", "2026-01-03T12:00:00Z"


class Records(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q", "-b", "main")
        (self.root / "docs/adr").mkdir(parents=True)

    def git(self, *args):
        who = ["-c", "user.name=test", "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false"]
        return subprocess.run(["git", *who, *args], cwd=self.root, check=True, capture_output=True, text=True).stdout

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "change")

    def run_script(self, name, *args):
        done = subprocess.run([sys.executable, str(SCRIPTS / name), *args], cwd=self.root, capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def new(self, title, *args):
        """Makes a record and gives its ID."""
        code, out = self.run_script("new_adr.py", *args, title)
        self.assertEqual(code, 0, out)
        return out[4:12]

    def path(self, record_id):
        return next((self.root / "docs/adr").rglob(record_id + "-*.md"))

    def assert_ok(self, *args):
        code, out = self.run_script("check_adr.py", *args)
        self.assertEqual(code, 0, out)
        return out

    def assert_problem(self, words, *args):
        code, out = self.run_script("check_adr.py", *args)
        self.assertEqual(code, 1, out)
        self.assertIn(words, out)

    def test_a_new_record_is_one_new_file(self):
        self.new("One | two", "--at", FIRST)
        self.assertEqual(self.git("status", "--porcelain", "-uall").count("\n"), 1)
        self.assertIn("1 records, 0 of them superseded", self.assert_ok())

    def test_replacing_moves_the_old_record_unchanged(self):
        a, b = self.new("A", "--at", FIRST), self.new("B", "--at", FIRST)
        before = self.path(a).read_text()
        c = self.new("C", "--at", SECOND, "--supersedes", "ADR-" + a, "--supersedes", b)
        self.assertEqual(self.path(a).parent.name, "superseded")
        self.assertEqual(self.path(a).read_text(), before)
        self.assertIn(f"\n\n**Supersedes.** ADR-{a}, ADR-{b}\n\n**Context.**", self.path(c).read_text())
        self.assertIn("3 records, 2 of them superseded", self.assert_ok())
        d = self.new("D", "--at", THIRD, "--supersedes", c)
        self.assert_ok()
        listed = self.run_script("check_adr.py", "--list")[1]
        self.assertIn(f"Active (1)\n  ADR-{d}  2026-01-03  D\nSuperseded (3)", listed)
        self.assertIn(f"ADR-{c}  2026-01-02  C  -> ADR-{d}", listed)

    def test_nothing_changes_when_a_record_cannot_be_replaced(self):
        a = self.new("A", "--at", SECOND)
        for args, words in (
            (["--supersedes", a, "--supersedes", "00000000", "B"], "is not in docs/adr"),
            (["--at", FIRST, "--supersedes", a, "B"], "is newer"),
        ):
            code, out = self.run_script("new_adr.py", *args)
            self.assertEqual(code, 1)
            self.assertIn(words, out)
            self.assertEqual([p.name for p in (self.root / "docs/adr").iterdir()], [self.path(a).name])
        self.new("B", "--at", THIRD, "--supersedes", a)
        self.assertIn("superseded already", self.run_script("new_adr.py", "--supersedes", a, "C")[1])

    def test_branches_that_each_add_a_record_merge(self):
        a = self.new("A", "--at", FIRST)
        self.commit()
        self.git("checkout", "-q", "-b", "other")
        self.new("B", "--at", SECOND)
        self.commit()
        self.git("checkout", "-q", "main")
        self.new("C", "--at", THIRD, "--supersedes", a)
        self.commit()
        self.git("merge", "-q", "--no-edit", "other")
        self.assertIn("3 records, 1 of them superseded", self.assert_ok())

    def test_branches_that_replace_the_same_record_are_found_after_the_merge(self):
        a = self.new("A", "--at", FIRST)
        self.commit()
        self.git("checkout", "-q", "-b", "other")
        self.new("B", "--at", SECOND, "--supersedes", a)
        self.commit()
        self.git("checkout", "-q", "main")
        self.new("C", "--at", THIRD, "--supersedes", a)
        self.commit()
        self.git("merge", "-q", "--no-edit", "other")
        self.assert_problem("superseded more than once")

    def test_folder_and_line_must_agree(self):
        a = self.new("A", "--at", FIRST)
        b = self.new("B", "--at", SECOND, "--supersedes", a)
        moved = self.path(a)
        moved.rename(self.root / "docs/adr" / moved.name)
        self.assert_problem("belongs into docs/adr/superseded/")
        self.path(a).rename(moved)
        good = self.path(b).read_text()
        self.path(b).write_text(good.replace(f"**Supersedes.** ADR-{a}\n\n", ""))
        self.assert_problem("no record says")
        self.path(b).write_text(good.replace("**Supersedes.** ", "**Supersedes** "))
        self.assert_problem("is not one line such as")
        self.path(b).write_text(good.replace(a, "00000000"))
        self.assert_problem("supersedes ADR-00000000, which does not exist")

    def test_links_and_citations(self):
        a = self.new("A", "--at", FIRST)
        (self.root / "README.md").write_text(f"See ([ADR-{a}](docs/adr/{a}-a.md#x)), and other's ADR-00000000.\n")
        self.assertNotIn("note:", self.assert_ok())
        self.new("B", "--at", SECOND, "--supersedes", a)
        self.assert_problem(f"but the record is at docs/adr/superseded/{a}-a.md")
        self.assert_ok("--skip", "README.md")
        (self.root / "README.md").write_text(f"See ADR-{a}.\n")
        self.assertIn(f"note: README.md:1: cites ADR-{a}, superseded by", self.assert_ok())
        (self.root / "README.md").write_text("See ADR-00000000.\n")
        self.assert_problem("README.md:1: cites ADR-00000000, which does not exist")

    def test_form_of_a_record(self):
        a = self.new("A", "--at", FIRST)
        good = self.path(a).read_text()
        for text, words in (
            (good.replace("# ADR", "ADR"), "does not start with"),
            (good.replace("**Decision.**", ""), "has no **Decision.**"),
            (good + "\nStatus: Accepted\n", "has a status"),
        ):
            self.path(a).write_text(text)
            self.assert_problem(words)
        self.path(a).write_text(good)
        (self.root / "docs/adr/notes.md").write_text("x\n")
        self.assert_problem("notes.md: not <ID>")

    def test_a_table_left_over_is_found(self):
        a = self.new("A", "--at", FIRST)
        (self.root / "docs/ADR.md").write_text(f"| ID | Decision |\n|---|---|\n| ADR-{a} | A |\n")
        self.assert_problem("has a table of records")
        # The table from former numbers to IDs stays.
        (self.root / "docs/ADR.md").write_text(f"| 1 | ADR-{a} |\n")
        self.assert_ok()

    def test_another_folder(self):
        (self.root / "governance/adr").mkdir(parents=True)
        self.new("A", "--dir", "governance/adr")
        self.assertIn("1 records", self.assert_ok("--dir", "governance/adr/"))


if __name__ == "__main__":
    unittest.main()
