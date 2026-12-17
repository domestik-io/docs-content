#!/usr/bin/env python3
"""Avertit (::warning file=…) pour chaque page dont dates.validation a plus de six mois. Sort toujours avec 0.

Usage : tools/check-freshness.py [--today AAAA-MM-JJ] [racine]   (défaut : aujourd'hui, .)
"""
import argparse
import datetime
from pathlib import Path

from freshness import stale_pages


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--today", type=datetime.date.fromisoformat, default=None, metavar="AAAA-MM-JJ")
    args = parser.parse_args()
    today = args.today or datetime.date.today()
    root = Path(args.root)
    stale = stale_pages(root, today)
    for path, validation in stale:
        rel = path.relative_to(root).as_posix()
        print(f"::warning file={rel}::dates.validation ({validation}) a plus de 6 mois : relire la page et mettre la date à jour")
    print(f"freshness : {len(stale)} page(s) à relire")


if __name__ == "__main__":
    main()
