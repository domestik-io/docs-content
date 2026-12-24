"""Tests du contrôle des macros (unittest, bibliothèque standard)."""
import tempfile
import unittest
from pathlib import Path

from macros import check_macros


def tmpdir(case: unittest.TestCase) -> Path:
    d = tempfile.TemporaryDirectory()
    case.addCleanup(d.cleanup)
    return Path(d.name)


FRONT = """---
title: Titre
description: Une description.
tags: a
dates:
  posted: 2026-12-17
  validation: 2026-12-17
---

"""


def repo(case: unittest.TestCase, pages: dict[str, str], macros: tuple[str, ...] = ("attention-secrets",)) -> Path:
    """Dépôt factice : une macro par id, des pages avec le frontmatter standard."""
    root = tmpdir(case)
    for macro_id in macros:
        f = root / "macros" / f"{macro_id}.mdx"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"---\nmacro: {macro_id}\ndescription: Une macro.\n---\n\n> **Attention** Texte.\n", encoding="utf-8")
    for rel, body in pages.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(FRONT + body, encoding="utf-8")
    return root


class MacrosTest(unittest.TestCase):
    def test_accepts_known_macro(self):
        root = repo(self, {"fr/a.mdx": 'Avant.\n\n<Macro id="attention-secrets" />\n'})
        errors, warnings = check_macros(root)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_rejects_unknown_macro_id(self):
        root = repo(self, {"fr/a.mdx": '<Macro id="inconnue" />\n'})
        errors, _ = check_macros(root)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("fr/a.mdx", errors[0])
        self.assertIn("inconnue", errors[0])

    def test_rejects_other_jsx_tag(self):
        root = repo(self, {"fr/a.mdx": "<Tabs>\nTexte\n</Tabs>\n"})
        errors, _ = check_macros(root)
        self.assertTrue(any("fr/a.mdx" in e and "Tabs" in e for e in errors), errors)

    def test_ignores_tags_inside_code_fences(self):
        body = (
            '```jsx\n<Tabs>\n<Macro id="inconnue" />\n</Tabs>\n```\n\n'
            "~~~html\n<div>x</div>\n~~~\n\n"
            "Un `<Tabs>` en ligne et `a < b`.\n\n"
            '<Macro id="attention-secrets" />\n'
        )
        root = repo(self, {"fr/a.mdx": body})
        errors, _ = check_macros(root)
        self.assertEqual(errors, [])

    def test_ignores_mdx_comments(self):
        body = '{/*e2e : lot x, spec « 1-2 » (<Tabs> test)*/}\n\n<Macro id="attention-secrets" />\n'
        root = repo(self, {"fr/a.mdx": body})
        errors, _ = check_macros(root)
        self.assertEqual(errors, [])

    def test_ignores_autolinks_and_comparisons(self):
        body = 'Voir <https://example.com> et 1 < 2.\n\n<Macro id="attention-secrets" />\n'
        root = repo(self, {"fr/a.mdx": body})
        errors, _ = check_macros(root)
        self.assertEqual(errors, [])

    def test_rejects_macro_calling_a_macro(self):
        root = repo(self, {"fr/a.mdx": '<Macro id="attention-secrets" />\n'}, macros=("attention-secrets", "outer"))
        outer = root / "macros" / "outer.mdx"
        outer.write_text(outer.read_text(encoding="utf-8") + '\n<Macro id="attention-secrets" />\n', encoding="utf-8")
        errors, _ = check_macros(root)
        self.assertTrue(any("macros/outer.mdx" in e and "macro" in e.lower() for e in errors), errors)

    def test_rejects_data_id_attribute(self):
        root = repo(self, {"fr/a.mdx": '<Macro data-id="attention-secrets" />\n'})
        errors, _ = check_macros(root)
        self.assertTrue(errors, errors)

    def test_rejects_extra_attribute(self):
        root = repo(self, {"fr/a.mdx": '<Macro id="attention-secrets" class="x" />\n'})
        errors, _ = check_macros(root)
        self.assertTrue(any("class" in e for e in errors), errors)

    def test_rejects_import_and_export_lines(self):
        for line in ('import Foo from "./foo"', 'export const a = 1'):
            with self.subTest(line=line):
                root = repo(self, {"fr/a.mdx": f'{line}\n\n<Macro id="attention-secrets" />\n'})
                errors, _ = check_macros(root)
                self.assertTrue(any("fr/a.mdx:" in e and "import" in e for e in errors), errors)

    def test_rejects_expression_outside_comment_and_code(self):
        root = repo(self, {"fr/a.mdx": 'Valeur {1 + 1} ici.\n\n<Macro id="attention-secrets" />\n'})
        errors, _ = check_macros(root)
        self.assertTrue(any("fr/a.mdx:" in e and "expression" in e for e in errors), errors)

    def test_accepts_braces_in_comment_code_and_escapes(self):
        body = (
            '{/*e2e : lot x*/}\n\nUn `${{ vars.X }}` en ligne et une accolade échappée \\{.\n\n'
            '```yaml\nimport: {a: b}\n```\n\n<Macro id="attention-secrets" />\n'
        )
        errors, _ = check_macros(repo(self, {"fr/a.mdx": body}))
        self.assertEqual(errors, [])

    def test_warns_on_unused_macro(self):
        root = repo(self, {"fr/a.mdx": "Aucune macro ici.\n"})
        errors, warnings = check_macros(root)
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 1, warnings)
        self.assertIn("macros/attention-secrets.mdx", warnings[0])


if __name__ == "__main__":
    unittest.main()
