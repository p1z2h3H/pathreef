"""ZIP checks use the central directory. Files stay inside the archive."""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from pathreef import zip_paths
from test_sources import run


class TestArchive(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.archive = Path(d.name) / "example.zip"

    def test_no_extraction(self):
        names = ["README.md", "readme.md", "中文/CON.ts", "docs/", "docs/intro:setup.md"]
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name in names:
                z.writestr(name, b"A" * 100)
            z.comment = b"test comment"
        with patch.object(zipfile.ZipFile, "open", side_effect=AssertionError("no member reads")):
            self.assertEqual(zip_paths(self.archive), names)
        result = run("--zip", self.archive, "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertCountEqual(
            [item["kind"] for item in json.loads(result.stdout)],
            ["collision", "device", "invalid-character"],
        )
        self.assertEqual(list(self.archive.parent.iterdir()), [self.archive])

    def test_empty(self):
        with zipfile.ZipFile(self.archive, "w"):
            pass
        self.assertEqual(run("--zip", self.archive).returncode, 0)

    def test_duplicate_file_and_directory_conflicts(self):
        with zipfile.ZipFile(self.archive, "w") as z:
            for name in ("a/b/c", "a/b/d", "a", "folder/", "folder", "twice"):
                z.writestr(name, b"")
            with self.assertWarns(UserWarning):
                z.writestr("twice", b"second copy")
        for target in ("portable", "windows", "macos"):
            result = run("--zip", self.archive, "--target", target, "--json")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertCountEqual(
                json.loads(result.stdout),
                [
                    {"kind": "duplicate-entry", "path": "twice"},
                    {"kind": "file-directory", "path": "a"},
                    {"kind": "file-directory", "path": "folder"},
                ],
            )
        self.assertIn(b"Keep only one file", run("--zip", self.archive, "--explain").stdout)

    def test_normal_directories_and_repeated_text(self):
        with zipfile.ZipFile(self.archive, "w") as z:
            for name in ("src/", "src/a.py", "src/b.py", "empty/"):
                z.writestr(name, b"")
        self.assertEqual(run("--zip", self.archive).returncode, 0)
        self.assertEqual(run("--stdin", data=b"a\na\n").returncode, 0)

    def test_invalid(self):
        self.archive.write_bytes(b"This file is incomplete")
        result = run("--zip", self.archive)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"Traceback", result.stderr)
