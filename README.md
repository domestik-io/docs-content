# Domestik documentation content

Customer documentation for Domestik, written in MDX. The site that renders it lives in [domestik-io/docs-site](https://github.com/domestik-io/docs-site).

## Checks

```sh
make check
```

The only prerequisite is Docker. Every check (markdownlint, frontmatter, macros, freshness warnings, links with lychee, unit tests of the Python tools) runs in the `tools` container defined by `Dockerfile` and `compose.yaml`. You can also run one check at a time: `make lint-md`, `make frontmatter`, `make macros`, `make freshness`, `make links` or `make test-tools`.

`fr/ci/reference/` is generated from [domestik-io/domestik-ci](https://github.com/domestik-io/domestik-ci). `make sync-ci-docs [CI_TAG=v1.3.0]` regenerates it, and `make check-ci-docs` checks it against the tag in `fr/ci/reference/.ci-tag`. Both need network access, and `check-ci-docs` is not part of `make check`.

Writing rules, page types and templates (`templates/`) are in [AGENTS.md](AGENTS.md).

## Licenses

The content is licensed under [CC BY 4.0](LICENSE). The Domestik name and logo are excluded from that license and covered by [LICENSE-BRAND](LICENSE-BRAND).
