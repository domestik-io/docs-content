#!/usr/bin/env python3
"""Vérifie le frontmatter des pages (fr/, en/, macros/, templates/).

Pages, champs obligatoires : title, description, tags (non vides), dates.posted et dates.validation
(YYYY-MM-DD, dates calendaires valides, validation >= posted).
Noms de fichier : minuscules, chiffres et tirets, extension .mdx. Valeurs YAML : quotées dès qu'elles contiennent ": ", " #",
commencent par un caractère réservé ou seraient lues comme un nombre ou un booléen.
Macros (macros/) : macro (égal au nom du fichier) et description, rien d'autre d'obligatoire.
Usage : tools/check-frontmatter.py [racine]   (défaut : .)
"""
import sys
from pathlib import Path

from frontmatter import check_page, page_files


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    files = page_files(root)
    errs = [e for p in files for e in check_page(p, root)]
    for e in errs:
        print(e, file=sys.stderr)
    if errs:
        sys.exit(1)
    print(f"frontmatter : {len(files)} page(s) OK")


if __name__ == "__main__":
    main()
