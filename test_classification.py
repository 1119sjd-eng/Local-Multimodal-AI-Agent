"""Offline checks for extraction, ranking and the LLM boundary."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pymupdf

import classification as c


class ClassificationTests(unittest.TestCase):
    def example(self, body):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "unrelated-name.pdf"
            with pymupdf.open() as doc:
                page = doc.new_page()
                page.insert_text((30, 60), "Research Title", fontsize=20)
                page.insert_text((30, 95), "Anonymous Author", fontsize=10)
                page.insert_text((30, 130), body, fontsize=11)
                doc.save(path)
            return c.front_matter(path)

    def test_extract(self):
        title, text, found = self.example(
            "Abstract\nWe investigate how to represent semantic information in small corpora.\n"
            "1 Introduction\nUnrelated details.")
        self.assertTrue(found)
        self.assertEqual(title, "Research Title")
        self.assertNotIn("Author", text)
        self.assertNotIn("details", text)

    def test_fallback(self):
        _, text, found = self.example("No formal section heading.")
        self.assertFalse(found)
        self.assertIn("formal section", text)

    def test_chinese_heading(self):
        raw = "标题\n摘 要：用少量的样本估计偏好。\n关键词：偏好"
        section = raw[c.ABSTRACT.search(raw).end():]
        self.assertEqual(c.END.split(section, 1)[0], "用少量的样本估计偏好。")

    def test_order_and_cache(self):
        first, second = np.eye(2)
        embed = Mock(side_effect=[[first, second], [second], [first]])
        topics = ["A", "B"]
        self.assertEqual(c.shortlist("title", "x", topics, "test", embed), ["B", "A"])
        self.assertEqual(c.shortlist("title", "y", topics, "test", embed), topics)
        self.assertEqual(embed.call_count, 3)

    def test_model_can_override_ranking(self):
        generate = Mock(return_value='{"evidence":"token","task":"分类","topic":"B"}')
        self.assertEqual(c.decide("Title", "token", ["A", "B"], generate, "test"), "B")
        generate.return_value = '{"topic":"../outside"}'
        with self.assertRaises(ValueError):
            c.decide("Title", "token", ["A", "B"], generate, "test")


if __name__ == "__main__":
    unittest.main()
