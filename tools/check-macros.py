#!/usr/bin/env python3
"""Vérifie les macros : chaque <Macro id="…" /> existe, aucune autre balise JSX, pas de macro dans une macro.

Une macro jamais utilisée donne un avertissement, sans faire échouer le contrôle.
Usage : tools/check-macros.py [racine]   (défaut : .)
"""
import sys
from pathlib import Path

from macros import check_macros


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    errors, warnings = check_macros(root)
    for w in warnings:
        print(f"::warning file={w.split(':', 1)[0]}::{w.split(': ', 1)[1]}")
    for e in errors:
        print(e, file=sys.stderr)
    if errors:
        sys.exit(1)
    print(f"macros : OK ({len(warnings)} avertissement(s))")


if __name__ == "__main__":
    main()
