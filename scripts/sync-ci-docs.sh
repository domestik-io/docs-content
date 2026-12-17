#!/usr/bin/env bash
# Synchronise la référence des composants CI (fr/ci/reference/) depuis domestik-io/domestik-ci.
#
# Usage : scripts/sync-ci-docs.sh [--dest <dossier>] <tag>
#   <tag>     tag de domestik-ci à copier (ex. v1.2.0)
#   --dest    dossier de destination (défaut : content/fr/ci/reference ; sert à check-ci-docs)
# Variable : DOMESTIK_CI_REPO surcharge l'URL du dépôt (test avec un clone local).
#
# Copie docs/components/*.md (hors _template.md) et docs/guide-surcharge.md à plat dans la
# destination, en .mdx : frontmatter déterministe (titre = H1, retiré du corps ; dates = date du
# commit du tag), bandeau « généré » en commentaire MDX, liens réécrits (entre pages : relatifs
# vers les .mdx ; hors pages : URL GitHub au tag), commentaires HTML convertis en commentaires MDX.
# Écrit aussi index.mdx et .ci-tag. Le dossier est vidé avant.
set -euo pipefail

CANONICAL_REPO="https://github.com/domestik-io/domestik-ci"
REPO_URL="${DOMESTIK_CI_REPO:-${CANONICAL_REPO}.git}"

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$root/fr/ci/reference"

usage() { echo "usage : $0 [--dest <dossier>] <tag>" >&2; exit 2; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dest) [ $# -ge 2 ] || usage; dest="$2"; shift 2 ;;
    -*) usage ;;
    *) break ;;
  esac
done
[ $# -eq 1 ] || usage
tag="$1"

work="$(mktemp -d)"
trap 'rm -r "$work"' EXIT

git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$tag" "$REPO_URL" "$work/src"
tag_date="$(git -C "$work/src" log -1 --format=%cs)"

[ -f "$work/src/docs/guide-surcharge.md" ] || { echo "sync-ci-docs : docs/guide-surcharge.md absent au tag $tag" >&2; exit 1; }

# Pages sources (chemin relatif au dépôt), ordre stable : composants puis guide de surcharge.
pages=()
for f in "$work"/src/docs/components/*.md; do
  [ -e "$f" ] || continue
  [ "$(basename "$f")" = "_template.md" ] && continue
  pages+=("docs/components/$(basename "$f")")
done
[ "${#pages[@]}" -gt 0 ] || { echo "sync-ci-docs : aucun composant documenté au tag $tag" >&2; exit 1; }
pages+=("docs/guide-surcharge.md")

# Échappement d'une chaîne pour un scalaire YAML entre guillemets doubles.
yaml_quote() { local v="${1//\\/\\\\}"; printf '"%s"' "${v//\"/\\\"}"; }

# Frontmatter : titre, description, tags, dates.
frontmatter() {
  printf -- '---\ntitle: %s\ndescription: %s\ntags: %s\ndates:\n  posted: %s\n  validation: %s\n---\n' \
    "$(yaml_quote "$1")" "$(yaml_quote "$2")" "$3" "$tag_date" "$tag_date"
}

# Bandeau « généré » (commentaire MDX, juste après le frontmatter).
banner() {
  printf '{/* Généré par make sync-ci-docs depuis domestik-io/domestik-ci %s (%s). Ne pas modifier : relancer la synchronisation. */}\n\n' "$tag" "$1"
}

# Réécriture d'une page : liens relatifs, commentaires HTML, H1 retiré (hors blocs de code).
# Cible dans l'ensemble copié -> lien relatif à plat ; sinon -> URL GitHub au tag.
rewrite_links() {
  SRC_FILE="$1" TAG="$tag" BASE="$CANONICAL_REPO" perl -e '
    use strict; use warnings;
    my ($src, $tag, $base) = @ENV{qw(SRC_FILE TAG BASE)};
    (my $dir = $src) =~ s{/[^/]*$}{};
    sub normalize {
      my @out;
      for my $p (split m{/}, shift) {
        next if $p eq "" || $p eq ".";
        if ($p eq "..") { pop @out; } else { push @out, $p; }
      }
      return join "/", @out;
    }
    my $fence = 0; my $h1_done = 0; my $skip_blank = 0;
    while (my $line = <STDIN>) {
      if ($line =~ /^\s*(```|~~~)/) { $fence = !$fence; print $line; next; }
      if (!$fence) {
        if ($skip_blank) { $skip_blank = 0; next if $line =~ /^\s*$/; }
        if (!$h1_done && $line =~ /^# /) { $h1_done = 1; $skip_blank = 1; next; }
        $line =~ s{<!--}{\{/*}g; $line =~ s{-->}{*/\}}g;
        $line =~ s{\]\(([^)\s]+)\)}{
          my $t = $1; my $res;
          if ($t =~ m{^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|#|/)}) { $res = $t; }
          else {
            my ($path, $frag) = split /(?=#)/, $t, 2;
            $frag //= "";
            my $is_dir = $path =~ m{/$};
            my $abs = normalize("$dir/$path");
            if ($abs eq "docs/guide-surcharge.md") { $res = "guide-surcharge.mdx$frag"; }
            elsif ($abs =~ m{^docs/components/([^/]+\.md)$} && $1 ne "_template.md") { (my $m = $1) =~ s/\.md$/.mdx/; $res = "$m$frag"; }
            elsif ($abs eq "docs/components" && $is_dir) { $res = "index.mdx$frag"; }
            else { $res = $base . ($is_dir ? "/tree/" : "/blob/") . "$tag/$abs$frag"; }
          }
          "]($res)";
        }ge;
      }
      print $line;
    }
  '
}

out="$work/out"
mkdir -p "$out"
index=""
for src in "${pages[@]}"; do
  base="$(basename "$src" .md)"
  name="$base.mdx"
  title="$(grep -m1 '^# ' "$work/src/$src" | sed 's/^# //')"
  [ -n "$title" ] || { echo "sync-ci-docs : pas de titre H1 dans $src" >&2; exit 1; }
  if [ "$base" = "guide-surcharge" ]; then
    desc="Guide de surcharge des composants du catalogue domestik-ci $tag."
  else
    desc="Référence du composant \`$base\` du catalogue domestik-ci $tag."
  fi
  {
    frontmatter "$title" "$desc" "ci reference $base"
    banner "$src"
    rewrite_links "$src" < "$work/src/$src"
  } > "$out/$name"
  index+="- [$title]($name)"$'\n'
done

{
  frontmatter "Référence des composants CI" "Référence des composants du catalogue domestik-ci $tag." "ci reference"
  banner "index.mdx"
  printf 'Pages copiées de [domestik-io/domestik-ci](%s) au tag [%s](%s/releases/tag/%s).\n\n' "$CANONICAL_REPO" "$tag" "$CANONICAL_REPO" "$tag"
  printf '%s' "$index"
} > "$out/index.mdx"
printf '%s\n' "$tag" > "$out/.ci-tag"

# Dossier vidé avant recopie : une page retirée du catalogue disparaît.
mkdir -p "$dest"
find "$dest" -mindepth 1 -delete
cp -R "$out"/. "$dest"/
echo "sync-ci-docs : ${#pages[@]} page(s) de domestik-ci $tag -> $dest"
