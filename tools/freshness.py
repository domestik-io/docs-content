"""Fraîcheur des pages : `dates.validation` de plus de six mois (bibliothèque standard uniquement)."""
import calendar
import datetime
from pathlib import Path

from frontmatter import FrontmatterError, page_files, read_frontmatter

FRESHNESS_MONTHS = 6
CONTENT_DIRS = ("fr", "en")


def add_months(d: datetime.date, months: int) -> datetime.date:
    """Date `months` mois plus tard ; le jour est ramené à la fin du mois si besoin (31 août + 6 = 28 février)."""
    index = d.year * 12 + d.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    return datetime.date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


def stale_pages(root: Path, today: datetime.date) -> list[tuple[Path, datetime.date]]:
    """Pages de fr/ et en/ dont la validation est strictement antérieure à `today` moins six mois."""
    root = Path(root)
    stale = []
    for path in page_files(root):
        if path.relative_to(root).parts[0] not in CONTENT_DIRS:
            continue
        try:
            validation = datetime.date.fromisoformat(read_frontmatter(path)["dates"]["validation"])
        except (FrontmatterError, KeyError, TypeError, ValueError):
            continue  # frontmatter invalide : signalé par le contrôle de frontmatter
        if today > add_months(validation, FRESHNESS_MONTHS):
            stale.append((path, validation))
    return stale
