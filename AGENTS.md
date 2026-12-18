# Écrire une page de documentation

Ces règles valent pour toutes les pages de ce dépôt (`fr/`, `en/`, `macros/`, `templates/`).

## Types de page

Chaque type a un modèle dans `templates/` : copiez-le, puis remplacez le texte.

- Concept (`templates/concept.mdx`) : explique comment une chose fonctionne et pourquoi (ex. `fr/ci/index.mdx`).
- Quickstart (`templates/quickstart.mdx`) : mène à un premier résultat en quelques minutes, sans détour.
- How-to (`templates/how-to.mdx`) : une tâche précise, en étapes numérotées (ex. `fr/ci/surcharger.mdx`).
- Référence (`templates/reference.mdx`) : description exhaustive d'un objet, sans pédagogie. Les pages de `fr/ci/reference/` sont générées.
- Dépannage (`templates/troubleshooting.mdx`) : symptôme, cause, solution, exemple minimal (ex. `fr/ci/troubleshooting.mdx`).
- FAQ (`templates/faq.mdx`) : questions courtes, réponse en quelques lignes avec un lien.
- Tutoriel (`templates/tutorial.mdx`) : on construit quelque chose de bout en bout, avec un objectif, des étapes et un récapitulatif.

Le dossier `templates/` n'est pas publié, parce que le site ne charge que `fr/**` : ne déplacez rien de `templates/` sous `fr/`. Ses fichiers passent les mêmes contrôles que les pages.

## Organisation

- `fr/` et `en/` : les pages, un dossier par domaine (`fr/ci/`). Le français est la langue de référence.
- Les noms de fichier des pages et des macros sont en minuscules, chiffres et tirets, avec l'extension `.mdx` (`mon-guide.mdx`, pas `v1.2.mdx` ni `Mon_Guide.md`) : le site en tire l'adresse de la page, et un autre nom la déformerait.
- `fr/<domaine>/changelog/` : une page par publication notable, nommée `AAAA-MM-JJ-sujet.mdx`, rédigée pour un lecteur qui n'est pas développeur.
- `macros/` : blocs réutilisables, un fichier par macro.
- `templates/` : modèles de page.

## Frontmatter

Chaque page `.mdx` commence par ce bloc. Le `title` tient lieu de titre : pas de H1 dans le corps, qui commence aux titres `##`.

```text
---
title: Titre de la page
description: Une phrase.
tags: ci gitflow gitlab
dates:
  posted: 2026-12-16
  validation: 2026-12-16
---
```

- `dates.posted` : la date de première publication.
- `dates.validation` : la date de la dernière relecture contre le produit. Elle est supérieure ou égale à `posted`.
- Mettez `dates.validation` à jour chaque fois que vous relisez ou corrigez la page.
- `make check` affiche un avertissement de fraîcheur pour toute page validée il y a plus de 6 mois. L'avertissement ne bloque rien : relisez la page et mettez la date à jour.

- Mettez la valeur entre guillemets dès qu'elle contient « : » (avec l'espace avant, comme l'impose la typographie française), un `#` précédé d'une espace, ou qu'elle commence par un caractère réservé (`` ` ``, `[`, `{`, `*`, `&`, `!`, `|`, `>`, `%`, `@`), et toujours pour un `title`, une `description` ou des `tags` qui ne sont que des chiffres, `true`, `false` ou une date. Sinon le build du site échoue. Exemple : `title: "Comprendre : la CI"`.

Une macro a un frontmatter plus court : `macro: <id>` (le nom du fichier sans extension) et `description`.

## Menus

- Chaque domaine a un menu : `fr/<domaine>/menu.ts`. Chaque page de `fr/<domaine>/` y figure une seule fois, sauf `fr/index.mdx` et le changelog du domaine (`fr/<domaine>/changelog/`).
- `menu.ts` est un objet littéral simple (`label`, `slug`, `items`), sans `import`. Le `slug` d'une entrée est le chemin de la page sans la langue ni l'extension : `index` pour la page d'index du dossier, `reference/build` sous le groupe `reference` s'écrit `slug: 'build'` dans ses `items`.
- Un nouveau domaine se déclare aussi dans `src/sidebar/menus.ts` du dépôt docs-site : ouvrez une PR liée.
- `make check` (contrôle `menus`) vérifie que chaque page est dans un menu et que chaque entrée a sa page. Le site refuse de se construire sinon.

## Ton

- Clair et direct, phrases courtes, une idée par phrase.
- Vouvoiement.
- Les noms techniques (jobs, variables, entrées, branches, conditions, messages) restent en anglais, tels quels, en `code`.

## Macros

- Une macro est un fichier `macros/<id>.mdx`. Une page l'appelle par `<Macro id="<id>" />`, sans import.
- C'est la seule balise permise dans une page : `<Macro id="attention-secrets" />` sur sa propre ligne. Aucune autre balise, aucun composant, aucun `import` ni `export`, aucune expression `{…}` en dehors des commentaires MDX et du code.
- Une macro n'en appelle pas une autre.
- Une macro jamais appelée donne un avertissement : supprimez-la ou utilisez-la.

## Règles

- Aucun secret : seulement des valeurs factices évidentes (`glpat-xxxxxxxxxxxxxxxxxxxx`, `base64:REMPLACEZ-MOI`, `example.com`).
- Ne documentez que ce qui fonctionne réellement aujourd'hui. Ce qui n'est pas couvert par un test se présente comme information, avec une note, pas comme une procédure garantie.
- Citez en commentaire MDX la spec e2e qui couvre chaque procédure, sans espace après `/*` ni avant `*/`, sans astérisque ni chevrons dans le texte : `{/*e2e : lot ci-gitlab-gitflow, spec « 7.13-4 … » (domestik-operator test/e2e/ci_scenario_test.go)*/}`. Jamais de commentaire HTML.
- Markdown standard, plus l'appel de macro. Les encadrés sont des blockquotes (`> **Note** …`, `> **Attention** …`). Les schémas sont des blocs ```` ```mermaid ````.
- Liens relatifs vers le fichier, avec l'extension : `gitflow.mdx#ancre`, `reference/build.mdx`.
- Les pages de `fr/ci/reference/` sont générées par `make sync-ci-docs` : ne les modifiez pas.

## Avant de committer

Lancez `make check`. Le seul prérequis est Docker : les contrôles (markdownlint, frontmatter, macros, fraîcheur, liens, tests des outils) tournent dans le conteneur `tools`, comme dans la CI.

Ouvrez ensuite une pull request, jamais un commit direct sur `main`, et regardez la page dans le site (docs-site) quand son rendu change.
