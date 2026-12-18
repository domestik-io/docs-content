"""Tests de l'avertissement de fraîcheur (unittest, bibliothèque standard)."""
import datetime
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from freshness import stale_pages

TOOLS = Path(__file__).resolve().parent
PAGE = """---
title: Titre
description: Une description.
tags: a
dates:
  posted: 2026-12-17
  validation: {validation}
---

Corps.
"""


def repo(case: unittest.TestCase, validation: str = "2026-12-17") -> Path:
    d = tempfile.TemporaryDirectory()
    case.addCleanup(d.cleanup)
    root = Path(d.name)
    (root / "fr").mkdir()
    (root / "fr" / "a.mdx").write_text(PAGE.format(validation=validation), encoding="utf-8")
    return root


def run(root: Path, today: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(TOOLS / "check-freshness.py"), "--today", today, str(root)],
        capture_output=True, text=True, check=False,
    )


class FreshnessTest(unittest.TestCase):
    def test_warns_when_validation_older_than_six_months(self):
        root = repo(self)
        result = run(root, "2027-06-18")
        self.assertEqual(result.stdout.count("::warning file="), 1, result.stdout)
        self.assertIn("a.mdx::", result.stdout)
        self.assertEqual([p.name for p, _ in stale_pages(root, datetime.date(2027, 6, 18))], ["a.mdx"])

    def test_silent_at_exactly_six_months(self):
        root = repo(self)
        result = run(root, "2027-06-17")
        self.assertNotIn("::warning", result.stdout)
        self.assertEqual(stale_pages(root, datetime.date(2027, 6, 17)), [])

    def test_six_months_from_end_of_month_is_clamped(self):
        root = repo(self, "2026-08-31")
        self.assertEqual(stale_pages(root, datetime.date(2027, 2, 28)), [])
        self.assertEqual(len(stale_pages(root, datetime.date(2027, 3, 1))), 1)

    def test_exit_code_is_zero(self):
        root = repo(self)
        self.assertEqual(run(root, "2030-01-01").returncode, 0)

    def test_exit_code_is_zero_on_unreadable_page(self):
        root = repo(self)
        (root / "fr" / "bad.mdx").write_text("pas de frontmatter\n", encoding="utf-8")
        self.assertEqual(run(root, "2030-01-01").returncode, 0)


if __name__ == "__main__":
    unittest.main()
