#!/usr/bin/env python3
"""Vérifie les menus : chaque page de fr/<domaine>/ est citée une fois dans fr/<domaine>/menu.ts, chaque entrée a sa page.

Exemptés : fr/index.mdx et fr/<domaine>/changelog/.
Usage : tools/check-menus.py [racine]   (défaut : .)
"""
import sys
from pathlib import Path

from menus import check_menus


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    errors = check_menus(root)
    for e in errors:
        print(e, file=sys.stderr)
    if errors:
        sys.exit(1)
    print("menus : OK")


if __name__ == "__main__":
    main()
