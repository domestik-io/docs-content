# Contrôles de docs-content : les mêmes en local et dans la CI.
# Prérequis : Docker seulement. Chaque contrôle tourne dans le conteneur `tools`.
# Ajouter un contrôle : une cible <nom>-in-container, une cible <nom>, et l'ajouter à CHECKS.

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := check

CHECKS := lint-md frontmatter macros menus freshness links test-tools
RUN := docker compose run --rm tools make

# Tag de domestik-ci dont fr/ci/reference/ est la copie.
CI_TAG ?= v1.2.0

.PHONY: check $(CHECKS) $(addsuffix -in-container,$(CHECKS)) sync-ci-docs check-ci-docs sync-ci-docs-in-container check-ci-docs-in-container

check: $(CHECKS) ## Tous les contrôles, dans le conteneur

lint-md: ## markdownlint sur les *.md et *.mdx
	$(RUN) lint-md-in-container

frontmatter: ## Frontmatter des pages
	$(RUN) frontmatter-in-container

macros: ## Appels <Macro id>, balises JSX interdites, macros inutilisées
	$(RUN) macros-in-container

menus: ## Chaque page est citée une fois dans le menu de son domaine
	$(RUN) menus-in-container

freshness: ## Avertit pour les pages validées il y a plus de 6 mois (n'échoue jamais)
	$(RUN) freshness-in-container

links: ## Liens relatifs et ancres (lychee hors ligne)
	$(RUN) links-in-container

test-tools: ## Tests unitaires des outils Python
	$(RUN) test-tools-in-container

sync-ci-docs: ## Régénère fr/ci/reference/ depuis domestik-ci au tag CI_TAG (défaut v1.2.0 ; réseau requis)
	docker compose run --rm tools make sync-ci-docs-in-container CI_TAG=$(CI_TAG)

check-ci-docs: ## Échoue si fr/ci/reference/ diffère d'une synchronisation fraîche au tag de .ci-tag (réseau requis, hors make check)
	$(RUN) check-ci-docs-in-container

# Cibles exécutées dans le conteneur.
lint-md-in-container:
	markdownlint-cli2

frontmatter-in-container:
	python3 tools/check-frontmatter.py .

macros-in-container:
	python3 tools/check-macros.py .

menus-in-container:
	python3 tools/check-menus.py .

freshness-in-container:
	python3 tools/check-freshness.py

links-in-container:
	lychee --offline --include-fragments --no-progress '**/*.md' '**/*.mdx'

test-tools-in-container:
	python3 -m unittest discover -s tools

sync-ci-docs-in-container:
	scripts/sync-ci-docs.sh $(CI_TAG)

check-ci-docs-in-container:
	@tag=$$(cat fr/ci/reference/.ci-tag); tmp=$$(mktemp -d); trap 'rm -r "$$tmp"' EXIT; \
	scripts/sync-ci-docs.sh --dest "$$tmp/reference" "$$tag" >/dev/null; \
	if diff -r "$$tmp/reference" fr/ci/reference; then echo "check-ci-docs : fr/ci/reference/ conforme à domestik-ci $$tag"; \
	else echo "check-ci-docs : fr/ci/reference/ ne correspond pas à domestik-ci $$tag : lancer make sync-ci-docs et committer"; exit 1; fi
