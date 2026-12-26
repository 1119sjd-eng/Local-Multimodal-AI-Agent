"""Offline tests. No model or personal files required."""
import tempfile
import unittest
from argparse import ArgumentTypeError
from pathlib import Path
from unittest.mock import patch

import numpy as np
import engine
import main


class LibraryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        with patch.object(engine, "HOME", self.root):
            self.db = engine.database()
        self.addCleanup(self.db.close)
        self.pdf = self.root / "论文.pdf"
        self.pdf.write_bytes(b"sample")

    def test_topics(self):
        self.assertEqual(main.parse_topics("NLP， CV,NLP"), ["NLP", "CV"])
        for s in ("", "../x", "CV,,RL", "..", "NUL", r"C:\work"):
            with self.assertRaises(ArgumentTypeError):
                main.parse_topics(s)

    @patch("engine.classify", return_value="CV")
    def test_move(self, classify):
        folder = self.root / "CV"
        folder.mkdir()
        existing = folder / self.pdf.name
        existing.write_bytes(b"keep")
        args = self.db, self.pdf, self.root, ["CV"]
        _, planned = main.organize(*args, True)
        self.assertFalse(planned.exists())
        _, dest = main.organize(*args, False)
        self.assertEqual(dest, planned)
        self.assertEqual(existing.read_bytes(), b"keep")
        self.assertEqual(dest.read_bytes(), b"sample")
        self.assertFalse(self.pdf.exists())
        self.assertEqual(main.organize(self.db, dest, self.root, ["CV"], False)[1], dest)

    @patch("engine.classify", return_value="NLP")
    @patch("engine.pages", return_value=[(1, "a"), (2, "b")])
    @patch("engine.embed")
    def test_index_search_and_move(self, embed, pages, classify):
        a, b = np.eye(2, dtype="<f4")
        embed.side_effect = lambda texts: iter([a, b] if len(texts) == 2 else [b])
        self.assertTrue(engine.index(self.db, self.pdf, "paper"))
        self.assertFalse(engine.index(self.db, self.pdf, "paper"))
        _, dest = main.organize(self.db, self.pdf, self.root, ["NLP"], False)
        self.assertEqual(engine.search(self.db, "paper", "q", 5),
                         [(str(dest), (1., 2, "b"))])
        dest.write_bytes(b"changed file")
        self.assertFalse(engine.search(self.db, "paper", "q", 5))

    @patch("engine.classify", return_value="CV")
    def test_single_already_classified(self, classify):
        folder = self.root / "CV"
        folder.mkdir()
        path = self.pdf.rename(folder / self.pdf.name)
        status, result = main.organize(self.db, path, folder, ["CV"], False, single=True)
        self.assertEqual(result, path)
        self.assertFalse((folder / "CV").exists())

    def test_recursive_scan(self):
        folder = self.root / "sub"
        folder.mkdir()
        (folder / "x.PDF").touch()
        (folder / "y.png").touch()
        self.assertEqual(len(main.collect(self.root, "paper", False)), 2)
        self.assertEqual(main.collect(self.root, "image", False), [folder / "y.png"])


if __name__ == "__main__":
    unittest.main()
