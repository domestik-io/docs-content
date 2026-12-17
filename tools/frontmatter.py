"""Lecture et validation du frontmatter des pages (bibliothèque standard uniquement)."""
import datetime
import re
from pathlib import Path

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PAGE_DIRS = ("fr", "en", "macros", "templates")
EXCLUDED = ("AGENTS.md", "README.md")


class FrontmatterError(Exception):
    def __init__(self, path, message):
        super().__init__(f"{path}: {message}")
        self.path = path
        self.message = message


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def read_frontmatter(path: Path) -> dict:
    """Sous-ensemble de YAML : clés de premier niveau et un niveau imbriqué (dates:)."""
    lines = Path(path).read_text(encoding="utf-8").split("\n")
    if lines[0].strip() != "---":
        raise FrontmatterError(path, "frontmatter absent (le fichier doit commencer par ---)")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise FrontmatterError(path, "frontmatter non fermé (--- de fin manquant)") from None
    data, parent = {}, None
    for i in range(1, end):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^(\s*)([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not m:
            raise FrontmatterError(path, f"ligne {i + 1} illisible : {line!r}")
        indent, key, val = len(m.group(1)), m.group(2), _unquote(m.group(3))
        if indent == 0:
            if val == "":
                data[key], parent = {}, key
            else:
                data[key], parent = val, None
        elif parent is not None and isinstance(data[parent], dict):
            data[parent][key] = val
        else:
            raise FrontmatterError(path, f"ligne {i + 1} : indentation inattendue")
    return data


def page_files(root: Path) -> list[Path]:
    """Les .md et .mdx sous fr/, en/, macros/ et templates/, hors AGENTS.md et README.md."""
    root = Path(root)
    return sorted(
        p
        for d in PAGE_DIRS
        if (root / d).is_dir()
        for p in (root / d).rglob("*")
        if p.is_file() and p.suffix in (".md", ".mdx") and p.name not in EXCLUDED
    )


def _check_macro(path: Path, fm: dict) -> list[str]:
    """Une macro n'est pas une page : frontmatter `macro: <id>` (nom du fichier) et `description`."""
    errs = []
    for f in ("macro", "description"):
        v = fm.get(f)
        if not isinstance(v, str) or not v.strip():
            errs.append(f"{path}: champ '{f}' manquant ou vide")
    if isinstance(fm.get("macro"), str) and fm["macro"] and fm["macro"] != Path(path).stem:
        errs.append(f"{path}: 'macro' = {fm['macro']!r} ne correspond pas au nom du fichier ({Path(path).stem!r})")
    return errs


def check_page(path: Path) -> list[str]:
    """Liste des erreurs de frontmatter de la page (vide si valide)."""
    try:
        fm = read_frontmatter(path)
    except FrontmatterError as e:
        return [str(e)]
    if Path(path).parent.name == "macros":
        return _check_macro(path, fm)
    errs = []
    for f in ("title", "description", "tags"):
        v = fm.get(f)
        if not isinstance(v, str) or not v.strip():
            errs.append(f"{path}: champ '{f}' manquant ou vide")
    dates = fm.get("dates")
    if not isinstance(dates, dict):
        errs.append(f"{path}: bloc 'dates' manquant")
        return errs
    parsed = {}
    for f in ("posted", "validation"):
        v = dates.get(f, "")
        if not v:
            errs.append(f"{path}: champ 'dates.{f}' manquant ou vide")
        elif not DATE.match(v):
            errs.append(f"{path}: 'dates.{f}' = {v!r} n'est pas au format YYYY-MM-DD")
        else:
            try:
                parsed[f] = datetime.date.fromisoformat(v)
            except ValueError:
                errs.append(f"{path}: 'dates.{f}' = {v!r} n'est pas une date valide")
    if len(parsed) == 2 and parsed["validation"] < parsed["posted"]:
        errs.append(f"{path}: 'dates.validation' ({dates['validation']}) est antérieure à 'dates.posted' ({dates['posted']})")
    return errs
