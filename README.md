# Domestik documentation content

Customer documentation for Domestik, written in MDX. The site that renders it lives in [domestik-io/docs-site](https://github.com/domestik-io/docs-site).

## Checks

```sh
make check
```

The only prerequisite is Docker. Every check (markdownlint, frontmatter, links with lychee, unit tests of the Python tools) runs in the `tools` container defined by `Dockerfile` and `compose.yaml`. You can also run one check at a time: `make lint-md`, `make frontmatter`, `make links` or `make test-tools`.

## Licenses

The content is licensed under [CC BY 4.0](LICENSE). The Domestik name and logo are excluded from that license and covered by [LICENSE-BRAND](LICENSE-BRAND).
