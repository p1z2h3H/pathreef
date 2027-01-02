"""Integration tests using real Git objects, even on case-insensitive hosts."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pathreef import git_paths, inspect_paths, new_findings, parse_paths, scan

CLI = Path(__file__).with_name("pathreef.py").resolve()


def run(*args, data=b""):
    return subprocess.run(
        [sys.executable, str(CLI), *args], input=data, check=False, capture_output=True
    )


class TestNames(unittest.TestCase):
    def test_implicit_dir(self):
        self.assertEqual(
            inspect_paths(["SRC/a", "src/a", "src/b"]),
            [
                {"kind": "collision", "path": "src", "other": "SRC"},
                {"kind": "collision", "path": "src/a", "other": "SRC/a"},
            ],
        )

    def test_nested_aliases(self):
        paths = ["Data/Raw/Log", "data/raw/log", "data/raw/more", "other/raw/log"]
        hits = inspect_paths(paths)
        self.assertEqual(
            [(h["path"], h["other"]) for h in hits],
            [("data", "Data"), ("data/raw", "Data/Raw"), ("data/raw/log", "Data/Raw/Log")],
        )
        self.assertEqual(inspect_paths(paths[::-1]), hits)
        self.assertEqual(len(inspect_paths(["Data/raw.csv", "data/report.csv"])), 1)
        nfc = ["café/X", "cafe\u0301/x"]
        self.assertEqual(len(inspect_paths(nfc, target="macos")), 2)
        self.assertFalse(inspect_paths(nfc, target="windows"))

    def test_compare_alias_groups(self):
        previous = inspect_paths(["ONE", "One", "one", "CON.txt"])
        # The lexicographically first name disappeared. The remaining pair is old.
        self.assertEqual(new_findings(inspect_paths(["one", "One"]), previous), [])
        current = inspect_paths(["one", "OnE", "CON.txt", "bad?"])
        self.assertEqual(
            new_findings(current, previous),
            [
                {"kind": "invalid-character", "path": "bad?"},
                {"kind": "collision", "path": "one", "other": "OnE"},
            ],
        )
        self.assertTrue(new_findings(inspect_paths(["aux"]), previous))

    def test_base_errors(self):
        for mode in (["--stdin"], ["--demo"], ["--zip", "ignored.zip"]):
            result = run(*mode, "--base", "HEAD")
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"--base", result.stderr)

    def test_windows(self):
        self.assertFalse(inspect_paths(["café", "cafe\u0301"], target="windows"))
        self.assertEqual(inspect_paths(["conout$.txt"])[0]["kind"], "device")

    def test_mac(self):
        self.assertEqual(
            len(inspect_paths(["café", "cafe\u0301", "aux.txt", "a."], target="macos")), 1
        )

    def test_utf16(self):
        self.assertFalse(inspect_paths(["a🦉"], 6, prefix="C:\\"))
        self.assertEqual(inspect_paths(["a🦉"], 5, prefix="C:")[0]["units"], 6)
        self.assertEqual(inspect_paths(["x" * 256], 400)[0]["kind"], "long-component")

    def test_stdin(self):
        self.assertEqual(parse_paths(b"one \r\ntwo\n"), ["one ", "two"])
        result = run("--stdin", "-z", "--json", data=b"a\nb\0x\xff\0")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            [w["kind"] for w in json.loads(result.stdout)], ["invalid-character", "invalid-utf8"]
        )

    def test_unsafe(self):
        self.assertEqual(
            [i["kind"] for i in inspect_paths(["a//b", "../f", "/abc"])], ["unsafe-path"] * 3
        )

    def test_output(self):
        result = run("--stdin", "--markdown", data=b"bad:>name\n")
        self.assertIn(b"    invalid-character", result.stdout)
        self.assertIn(b"Replace", result.stdout)
        self.assertEqual(run("--limit", "0").returncode, 2)
        self.assertEqual(run("-z").returncode, 2)
        self.assertEqual(run("--demo", "--explain").returncode, 1)
        self.assertEqual(run("--stdin", data=b"clean.md\n").returncode, 0)

    def test_worktree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "normal").mkdir()
            (root / ".git").mkdir()
            if os.name != "nt":
                (root / ".git" / "CON").touch()
                (root / "normal" / "outside").symlink_to(root / ".git", target_is_directory=True)
            self.assertFalse(scan(root))


@unittest.skipUnless(shutil.which("git"), "Git is needed for object tests")
class TestGit(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.git("init", "-q")
        blob = self.git("hash-object", "-w", "--stdin", data=b"example").strip()
        tree = self.git(
            "mktree",
            "-z",
            data=b"".join(
                b"100644 blob " + blob + b"\t" + name + b"\0"
                for name in [b"Note.txt", b"note.txt", b"NUL.md", b"line\nbreak"]
            ),
        ).strip()
        self.tree = tree.decode()
        (self.root / "staged.txt").write_text("a")
        self.git("add", "staged.txt")
        (self.root / "ignored.txt").touch()

    def git(self, *args, data=b""):
        return subprocess.run(
            ["git", *args], cwd=self.root, input=data, check=True, capture_output=True
        ).stdout

    def test_tree_without_checkout(self):
        self.assertFalse((self.root / "Note.txt").exists())
        result = run(self.root, "--ref", self.tree, "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertCountEqual(
            [x["kind"] for x in json.loads(result.stdout)],
            ["collision", "device", "invalid-character"],
        )
        self.assertFalse((self.root / "Note.txt").exists())

    def test_index_full(self):
        child = self.root / "child"
        child.mkdir()
        self.assertEqual(git_paths(child, None), ["staged.txt"])
        self.assertEqual(run(self.root, "--index").returncode, 0)

    def test_bad_revision(self):
        self.assertEqual(run(self.root, "--ref", "unknown").returncode, 2)
        self.assertEqual(run(self.root, "--ref=--help").returncode, 2)
        for bad in ("missing-branch", "--help", ""):
            r = run(self.root, "--ref", self.tree, "--base=" + bad, "--json")
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, b"")
            self.assertIn(b"--base", r.stderr)

    def test_compare_git_without_checkout(self):
        result = run(self.root, "--ref", self.tree, "--base", self.tree, "--json")
        self.assertEqual((result.returncode, result.stdout.strip()), (0, b"[]"))
        base = self.git("write-tree").strip().decode()
        r = run(self.root, "--ref", self.tree, "--base", base, "--markdown")
        self.assertEqual(r.returncode, 1)
        self.assertIn(b"3 new warning(s)", r.stdout)
        self.assertFalse((self.root / "Note.txt").exists())

    def test_staged_against_unchanged_names(self):
        self.git(
            "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "base"
        )
        # Create a second index spelling even on a case-insensitive host.
        blob = self.git("rev-parse", "HEAD:staged.txt").strip().decode()
        self.git(
            "-c",
            "core.ignoreCase=false",
            "update-index",
            "--add",
            "--cacheinfo",
            "100644," + blob + ",STAGED.txt",
        )
        child = self.root / "sub"
        child.mkdir()
        r = run(child, "--index", "--base", "HEAD", "--json")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(
            json.loads(r.stdout),
            [{"kind": "collision", "path": "staged.txt", "other": "STAGED.txt"}],
        )
        r = run(child, "--base", "HEAD")
        self.assertEqual(r.returncode, 0)
        self.assertIn(b"0 new warning(s)", r.stdout)
        self.assertNotIn("STAGED.txt", os.listdir(self.root))
