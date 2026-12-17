"""Tests du contrôle de frontmatter (unittest, bibliothèque standard)."""
import tempfile
import unittest
from pathlib import Path

from frontmatter import check_page, page_files, read_frontmatter, FrontmatterError


def tmpdir(case: unittest.TestCase) -> Path:
    d = tempfile.TemporaryDirectory()
    case.addCleanup(d.cleanup)
    return Path(d.name)


def page(case: unittest.TestCase, body: str) -> Path:
    p = tmpdir(case) / "page.mdx"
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
        self.assertEqual(check_page(page(self, VALID)), [])
        self.assertEqual(check_page(page(self, quoted)), [])

    def test_accepts_tags_with_extra_spaces(self):
        spaced = VALID.replace("tags: a b", "tags:   a    b   ")
        p = page(self, spaced)
        self.assertEqual(check_page(p), [])
        self.assertEqual(read_frontmatter(p)["tags"], "a    b")

    def test_rejects_missing_title(self):
        p = page(self, VALID.replace("title: Titre\n", ""))
        errs = check_page(p)
        self.assertTrue(any(str(p) in e and "title" in e for e in errs), errs)

    def test_accepts_quoted_title_with_colon_and_backticks(self):
        body = VALID.replace("title: Titre", 'title: "Comprendre : la `CI`"').replace(
            "description: Une description.", "description: Utilise `make check` : simple."
        )
        p = page(self, body)
        self.assertEqual(check_page(p), [])
        self.assertEqual(read_frontmatter(p)["title"], "Comprendre : la `CI`")

    def test_rejects_invalid_calendar_date(self):
        errs = check_page(page(self, VALID.replace("posted: 2026-12-17", "posted: 2026-02-30")))
        self.assertTrue(any("dates.posted" in e for e in errs))

    def test_rejects_validation_before_posted(self):
        p = page(self, VALID.replace("validation: 2026-12-17", "validation: 2026-12-01"))
        errs = check_page(p)
        self.assertTrue(any(str(p) in e and "dates.validation" in e for e in errs), errs)

    def test_rejects_unclosed_frontmatter(self):
        p = page(self, "---\ntitle: T\n")
        with self.assertRaises(FrontmatterError):
            read_frontmatter(p)
        self.assertTrue(any(str(p) in e for e in check_page(p)))

    def test_accepts_macro_frontmatter(self):
        f = tmpdir(self) / "macros" / "ma-macro.mdx"
        f.parent.mkdir()
        f.write_text("---\nmacro: ma-macro\ndescription: Une macro.\n---\n\nTexte.\n", encoding="utf-8")
        self.assertEqual(check_page(f), [])

    def test_rejects_macro_with_wrong_id_or_missing_description(self):
        f = tmpdir(self) / "macros" / "ma-macro.mdx"
        f.parent.mkdir()
        f.write_text("---\nmacro: autre\n---\n\nTexte.\n", encoding="utf-8")
        errs = check_page(f)
        self.assertTrue(any("autre" in e for e in errs), errs)
        self.assertTrue(any("description" in e for e in errs), errs)

    def test_page_files_scope(self):
        root = tmpdir(self)
        for rel in ("fr/a.mdx", "en/b.md", "macros/c.md", "templates/d.mdx",
                    "fr/AGENTS.md", "fr/README.md", "other/e.md"):
            f = root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("x")
        got = [str(p.relative_to(root)) for p in page_files(root)]
        self.assertEqual(sorted(got), ["en/b.md", "fr/a.mdx", "macros/c.md", "templates/d.mdx"])


if __name__ == "__main__":
    unittest.main()
