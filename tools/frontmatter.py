"""Lecture et validation du frontmatter des pages (bibliothèque standard uniquement)."""
import datetime
import re
from pathlib import Path

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PAGE_DIRS = ("fr", "en", "macros", "templates")
EXCLUDED = ("AGENTS.md", "README.md")
# Astro slugifie le nom du fichier (`v1.2` devient `v12`) alors que les liens ne font que le passer en minuscules.
SLUG_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.mdx$")
# Un scalaire YAML non quoté qui commence par l'un de ces caractères n'est pas du texte.
YAML_INDICATORS = "[{&*!|>%@`"
# Valeurs que YAML lit comme un nombre, un booléen, null ou une date.
YAML_NON_STRING = re.compile(
    r"^(?:true|false|yes|no|on|off|y|n|null|~"
    r"|[-+]?(?:\d[\d_]*)(?:\.\d*)?(?:[eE][-+]?\d+)?|0x[0-9a-fA-F]+|0o[0-7]+|[-+]?\.(?:inf|nan)"
    r"|\d{4}-\d{2}-\d{2}.*)$",
    re.IGNORECASE,
)
TEXT_FIELDS = ("title", "description", "tags")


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


def _yaml_problem(raw: str) -> str | None:
    """Pourquoi Astro lirait mal cette valeur (YAML), ou None. `raw` est la valeur telle qu'écrite."""
    if not raw or raw[0] in "\"'":
        if raw and (len(raw) < 2 or raw[-1] != raw[0]):
            return "a un guillemet ouvrant sans guillemet fermant : fermez-le"
        return None
    if raw[0] in YAML_INDICATORS or raw.startswith(("- ", "? ")):
        return f"commence par {raw[0]!r}, un caractère réservé de YAML : mettez la valeur entre guillemets"
    if ": " in raw or raw.endswith(":"):
        return "contient ':' suivi d'une espace (YAML y voit une clé) : mettez la valeur entre guillemets"
    if " #" in raw:
        return "contient ' #' (YAML y voit un commentaire) : mettez la valeur entre guillemets"
    return None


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
        indent, key, raw = len(m.group(1)), m.group(2), m.group(3).strip()
        problem = _yaml_problem(raw)
        if problem:
            raise FrontmatterError(path, f"ligne {i + 1} : la valeur de '{key}' {problem}")
        if indent == 0 and key in TEXT_FIELDS and YAML_NON_STRING.match(raw):
            raise FrontmatterError(
                path, f"ligne {i + 1} : YAML lirait la valeur de '{key}' ({raw}) comme un nombre, un booléen ou une date : mettez-la entre guillemets"
            )
        val = _unquote(raw)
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


def _check_name(path: Path) -> list[str]:
    if SLUG_NAME.match(Path(path).name):
        return []
    return [f"{path}: nom de fichier invalide : utilisez des minuscules, des chiffres et des tirets, avec l'extension .mdx (ex. mon-guide.mdx)"]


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


def check_page(path: Path, root: Path) -> list[str]:
    """Liste des erreurs de nom et de frontmatter de la page (vide si valide). `root` : racine du dépôt."""
    errs = _check_name(path)
    try:
        fm = read_frontmatter(path)
    except FrontmatterError as e:
        return [*errs, str(e)]
    if Path(path).parent == Path(root) / "macros":
        return [*errs, *_check_macro(path, fm)]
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
