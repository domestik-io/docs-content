"""Tests du contrôle de frontmatter (unittest, bibliothèque standard)."""
import tempfile
import unittest
from pathlib import Path

from frontmatter import check_page, page_files, read_frontmatter, FrontmatterError


def page(body: str) -> Path:
    d = Path(tempfile.mkdtemp())
    p = d / "page.mdx"
    p.write_text(body, encoding="utf-8")
    return p


VALID = """---
title: Titre
description: Une description.
tags: a b
dates:
  posted: 2026-12-17
  validation: 2026-12-17
---

Corps.
"""


class FrontmatterTest(unittest.TestCase):
    def test_accepts_unquoted_and_quoted_dates(self):
        quoted = VALID.replace("posted: 2026-12-17", 'posted: "2026-12-17"').replace(
            "validation: 2026-12-17", "validation: '2026-12-18'"
        )
        self.assertEqual(check_page(page(VALID)), [])
        self.assertEqual(check_page(page(quoted)), [])

    def test_accepts_tags_with_extra_spaces(self):
        spaced = VALID.replace("tags: a b", "tags:   a    b   ")
        p = page(spaced)
        self.assertEqual(check_page(p), [])
        self.assertEqual(read_frontmatter(p)["tags"], "a    b")

    def test_rejects_missing_title(self):
        errs = check_page(page(VALID.replace("title: Titre\n", "")))
        self.assertTrue(any("title" in e for e in errs))

    def test_rejects_invalid_calendar_date(self):
        errs = check_page(page(VALID.replace("posted: 2026-12-17", "posted: 2026-02-30")))
        self.assertTrue(any("dates.posted" in e for e in errs))

    def test_rejects_validation_before_posted(self):
        p = page(VALID.replace("validation: 2026-12-17", "validation: 2026-12-01"))
        errs = check_page(p)
        self.assertTrue(any(str(p) in e and "dates.validation" in e for e in errs), errs)

    def test_rejects_unclosed_frontmatter(self):
        p = page("---\ntitle: T\n")
        with self.assertRaises(FrontmatterError):
            read_frontmatter(p)
        self.assertTrue(any(str(p) in e for e in check_page(p)))

    def test_page_files_scope(self):
        root = Path(tempfile.mkdtemp())
        for rel in ("fr/a.mdx", "en/b.md", "macros/c.md", "templates/d.mdx",
                    "fr/AGENTS.md", "fr/README.md", "other/e.md"):
            f = root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("x")
        got = [str(p.relative_to(root)) for p in page_files(root)]
        self.assertEqual(sorted(got), ["en/b.md", "fr/a.mdx", "macros/c.md", "templates/d.mdx"])


if __name__ == "__main__":
    unittest.main()
