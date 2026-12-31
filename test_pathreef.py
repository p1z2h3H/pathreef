import unittest
from unittest.mock import patch

from pathreef import scan


class TestScan(unittest.TestCase):
    def check(self, names, limit=240):
        with patch("os.walk", return_value=[(".", [".git"], names)]):
            return [x["kind"] for x in scan(".", limit)]

    def test_collision(self):
        self.assertEqual(self.check(["Foo", "foo", "é", "e\u0301"]), ["collision"] * 2)

    def test_windows(self):
        self.assertCountEqual(
            self.check(["con.txt", "ok.", "a:b", "lpt2"]),
            ["device", "trailing-space-or-dot", "invalid-character", "device"],
        )

    def test_length(self):
        self.assertEqual(self.check(["🌊", "x"], 1), ["long-path"])

    def test_clean(self):
        self.assertEqual(self.check(["console", "COM10", "笔记.md"]), [])
