"""Contrôle des macros : appels `<Macro id="..." />` et balises JSX (bibliothèque standard uniquement)."""
import re
from pathlib import Path

from frontmatter import page_files

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
COMMENT = re.compile(r"\{/\*.*?\*/\}", re.DOTALL)
INLINE_CODE = re.compile(r"(`+)[^`\n]*?\1")
# Balise JSX ou HTML : `<Nom ...>`, `<Nom />` ou `</Nom>`. Les autoliens (`<https://…>`) et les `<` isolés ne correspondent pas.
TAG = re.compile(r"<(/?)([A-Za-z][\w.]*)(?=[\s/>])([^>]*)>")
ID_ATTR = re.compile(r"""(?<![\w-])id=(?:"([^"]*)"|'([^']*)')""")
# Ligne d'import/export ESM et accolade d'expression MDX (hors `\{`) : interdits hors commentaires et code.
ESM_LINE = re.compile(r"^\s*(import|export)\b")
EXPRESSION = re.compile(r"(?<!\\)\{")
ATTR_NAME = re.compile(r"""([\w:.-]+)\s*=\s*(?:"[^"]*"|'[^']*')""")


def _blank(match: re.Match) -> str:
    """Remplace un texte par des espaces, en gardant les sauts de ligne (numéros de ligne stables)."""
    return re.sub(r"[^\n]", " ", match.group(0))


def strip_non_markup(text: str) -> str:
    """Retire le frontmatter, les blocs de code, les commentaires MDX et le code en ligne."""
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                lines[: i + 1] = [""] * (i + 1)
                break
    out, fence = [], None
    for line in lines:
        m = FENCE.match(line)
        if fence is None and m:
            fence = m.group(1)
            out.append("")
        elif fence is not None:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and line.strip() == m.group(1):
                fence = None
            out.append("")
        else:
            out.append(line)
    text = COMMENT.sub(_blank, "\n".join(out))
    return INLINE_CODE.sub(_blank, text)


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def check_macros(root: Path) -> tuple[list[str], list[str]]:
    """(erreurs, avertissements) du dépôt : macros appelées, balises JSX, macros inutilisées."""
    root = Path(root)
    files = page_files(root)
    macro_dir = root / "macros"
    known = {p.stem for p in macro_dir.glob("*.mdx")} if macro_dir.is_dir() else set()
    errors, warnings, used = [], [], set()
    for path in files:
        rel = _rel(path, root)
        in_macros = path.parent == macro_dir
        text = strip_non_markup(path.read_text(encoding="utf-8"))
        for number, line in enumerate(text.split("\n"), start=1):
            if ESM_LINE.match(line):
                errors.append(f"{rel}:{number}: import et export sont interdits (les macros s'appellent par <Macro id=\"…\" />)")
            elif EXPRESSION.search(line):
                errors.append(f"{rel}:{number}: expression MDX {{…}} interdite hors commentaire {{/*…*/}} et hors code (mettez-la en `code` ou échappez l'accolade avec \\{{)")
        for m in TAG.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            closing, name, attrs = m.group(1), m.group(2), m.group(3)
            if name != "Macro":
                errors.append(f"{rel}:{line}: balise <{name}> interdite (seule <Macro id=\"…\" /> est autorisée)")
            elif in_macros:
                errors.append(f"{rel}:{line}: une macro ne peut pas appeler une autre macro")
            elif closing or not attrs.rstrip().endswith("/"):
                errors.append(f"{rel}:{line}: écrire l'appel sous la forme <Macro id=\"…\" />")
            else:
                others = [n for n in ATTR_NAME.findall(attrs) if n != "id"]
                found = ID_ATTR.search(attrs)
                if others:
                    errors.append(f"{rel}:{line}: <Macro> n'accepte que l'attribut id (trouvé : {', '.join(others)})")
                    continue
                macro_id = (found.group(1) if found.group(1) is not None else found.group(2)) if found else None
                if not macro_id:
                    errors.append(f"{rel}:{line}: <Macro> sans attribut id")
                elif macro_id not in known:
                    errors.append(f"{rel}:{line}: macro inconnue {macro_id!r} (aucun fichier macros/{macro_id}.mdx)")
                else:
                    used.add(macro_id)
    for macro_id in sorted(known - used):
        warnings.append(f"macros/{macro_id}.mdx: macro jamais utilisée")
    return errors, warnings
