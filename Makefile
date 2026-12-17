# Contrôles de docs-content : les mêmes en local et dans la CI.
# Prérequis : Docker seulement. Chaque contrôle tourne dans le conteneur `tools`.
# Ajouter un contrôle : une cible <nom>-in-container, une cible <nom>, et l'ajouter à CHECKS.

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := check

CHECKS := lint-md frontmatter links test-tools
RUN := docker compose run --rm tools make

.PHONY: check $(CHECKS) $(addsuffix -in-container,$(CHECKS))

check: $(CHECKS) ## Tous les contrôles, dans le conteneur

lint-md: ## markdownlint sur les *.md et *.mdx
	$(RUN) lint-md-in-container

frontmatter: ## Frontmatter des pages
	$(RUN) frontmatter-in-container

links: ## Liens relatifs et ancres (lychee hors ligne)
	$(RUN) links-in-container

test-tools: ## Tests unitaires des outils Python
	$(RUN) test-tools-in-container

# Cibles exécutées dans le conteneur.
lint-md-in-container:
	markdownlint-cli2

frontmatter-in-container:
	python3 tools/check-frontmatter.py .

links-in-container:
	lychee --offline --include-fragments --no-progress '**/*.md' '**/*.mdx'

test-tools-in-container:
	python3 -m unittest discover -s tools
