"""Contrôle des menus : chaque page d'un domaine est citée une fois dans `fr/<domaine>/menu.ts` (bibliothèque standard uniquement).

Reprend les règles de docs-site (src/sidebar/check-coverage.ts) : un `slug` ne porte ni langue ni `index` final
(`index` seul désigne la page d'index du dossier), et la page d'accueil `fr/index.mdx` et le changelog du domaine sont exemptés.
"""
import re
from pathlib import Path

SLUG = re.compile(r"""\bslug\s*:\s*(?:"([^"]*)"|'([^']*)')""")
# Une entrée de menu est un objet `{ label: …, slug: …` ; les accolades ouvrent et ferment les groupes.
TOKEN = re.compile(r"""\{|\}|\bslug\s*:\s*(?:"[^"]*"|'[^']*')|\bitems\s*:\s*\[""")


def _flatten(node: dict, folders: list[str], domain: str, out: list[str]) -> None:
    for child in node["children"]:
        if child["is_group"]:
            _flatten(child, [*folders, child["slug"] or ""], domain, out)
        elif child["slug"]:
            out.append("/".join(["fr", domain, *folders, f"{child['slug']}.mdx"]))


def menu_pages(text: str, domain: str) -> list[str]:
    """Les pages (relatives à la racine, avec .mdx) citées par le menu, dans l'ordre, doublons compris.

    Un objet qui contient `items: [` est un groupe : son slug est un dossier, ses enfants sont relatifs à ce dossier.
    L'objet racine (`label`, `slug`, `items`) est le domaine lui-même, il n'ajoute pas de dossier.
    """
    text = re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.DOTALL)
    start = text.find("{")
    if start < 0:
        return []
    root: dict = {"slug": None, "is_group": True, "children": []}
    stack: list[dict] = []
    for tok in TOKEN.finditer(text, start):
        t = tok.group(0)
        if t == "{":
            node = {"slug": None, "is_group": False, "children": []}
            (stack[-1] if stack else root)["children"].append(node)
            stack.append(node)
        elif t.startswith("slug"):
            found = SLUG.match(t)
            stack[-1]["slug"] = found.group(1) if found.group(1) is not None else found.group(2)
        elif t.startswith("items"):
            stack[-1]["is_group"] = True
        else:
            stack.pop()
            if not stack:
                break
    out: list[str] = []
    for top in root["children"]:
        _flatten(top, [], domain, out)
    return out


def check_menus(root: Path) -> list[str]:
    """Erreurs de couverture : page absente de tout menu, citée plusieurs fois, ou entrée sans page."""
    root = Path(root)
    fr = root / "fr"
    if not fr.is_dir():
        return []
    errors = []
    for domain_dir in sorted(p for p in fr.iterdir() if p.is_dir()):
        domain = domain_dir.name
        menu = domain_dir / "menu.ts"
        if not menu.is_file():
            errors.append(f"fr/{domain}/menu.ts: menu manquant (chaque domaine en a un)")
            continue
        pages = {
            p.relative_to(root).as_posix()
            for p in domain_dir.rglob("*.mdx")
            if "changelog" not in p.relative_to(domain_dir).parts[:1]
        }
        cited = menu_pages(menu.read_text(encoding="utf-8"), domain)
        for page in sorted(pages - set(cited)):
            errors.append(f"{page}: la page n'est dans aucun menu (fr/{domain}/menu.ts)")
        for page in sorted(set(cited) - pages):
            errors.append(f"fr/{domain}/menu.ts: l'entrée pointe vers {page}, qui n'existe pas")
        for page in sorted({p for p in cited if cited.count(p) > 1}):
            errors.append(f"fr/{domain}/menu.ts: {page} est citée plusieurs fois")
    return errors
