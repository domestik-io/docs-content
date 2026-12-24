"""Tests du contrôle des menus (unittest, bibliothèque standard)."""
import tempfile
import unittest
from pathlib import Path

from menus import check_menus, menu_pages

MENU = """export const ciMenu = {
  label: 'CI',
  slug: 'ci',
  items: [
    { label: 'Accueil', slug: 'index' },
    { label: 'Guide', slug: 'guide' },
    // un commentaire { slug: 'fantome' }
    {
      label: 'Référence',
      slug: 'reference',
      items: [
        { label: 'Présentation', slug: 'index' },
        { label: 'Build', slug: "build" },
      ],
    },
  ],
}
"""

PAGES = ("fr/ci/index.mdx", "fr/ci/guide.mdx", "fr/ci/reference/index.mdx", "fr/ci/reference/build.mdx")


def repo(case: unittest.TestCase, menu: str = MENU, pages: tuple[str, ...] = PAGES) -> Path:
    d = tempfile.TemporaryDirectory()
    case.addCleanup(d.cleanup)
    root = Path(d.name)
    for rel in ("fr/index.mdx", "fr/ci/changelog/2026-12-17-sujet.mdx", *pages):
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("x")
    (root / "fr/ci/menu.ts").write_text(menu, encoding="utf-8")
    return root


class MenusTest(unittest.TestCase):
    def test_flattens_nested_groups_without_locale_or_index_rewrite(self):
        self.assertEqual(menu_pages(MENU, "ci"), list(PAGES))

    def test_accepts_covered_domain(self):
        self.assertEqual(check_menus(repo(self)), [])

    def test_rejects_page_in_no_menu(self):
        errors = check_menus(repo(self, pages=(*PAGES, "fr/ci/orpheline.mdx")))
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("fr/ci/orpheline.mdx", errors[0])

    def test_rejects_entry_without_page(self):
        errors = check_menus(repo(self, pages=PAGES[:3]))
        self.assertTrue(any("fr/ci/reference/build.mdx" in e and "n'existe pas" in e for e in errors), errors)

    def test_rejects_page_cited_twice(self):
        menu = MENU.replace("{ label: 'Guide', slug: 'guide' },", "{ label: 'Guide', slug: 'guide' }, { label: 'Encore', slug: 'guide' },")
        errors = check_menus(repo(self, menu=menu))
        self.assertTrue(any("fr/ci/guide.mdx" in e and "plusieurs fois" in e for e in errors), errors)

    def test_rejects_domain_without_menu(self):
        root = repo(self)
        (root / "fr/autre").mkdir()
        (root / "fr/autre/a.mdx").write_text("x")
        errors = check_menus(root)
        self.assertTrue(any("fr/autre/menu.ts" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
