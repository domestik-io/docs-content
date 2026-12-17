FROM node:26.15.1-bookworm-slim@sha256:f0998f07e1c8e9b5a537a36d4ca451c4a396716763543034a03d417f437af702

ARG TARGETARCH
ARG LYCHEE_VERSION=0.24.2
# SHA-256 des archives de la release lychee-v0.24.2 (digests publiés par GitHub).
ARG LYCHEE_SHA256_AMD64=1f4e0ef7f6554a6ed33dd7ac144fb2e1bbed98598e7af973042fc5cd43951c9a
ARG LYCHEE_SHA256_ARM64=91a7bd65685da41b90ccb9bc867a3d649a7818042dae04ff405e55a25bddee4c

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 ca-certificates git perl curl make \
 && rm -rf /var/lib/apt/lists/*

RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) arch=x86_64; sum="$LYCHEE_SHA256_AMD64" ;; \
      arm64) arch=aarch64; sum="$LYCHEE_SHA256_ARM64" ;; \
      *) echo "architecture non prise en charge : $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    file="lychee-${arch}-unknown-linux-gnu.tar.gz"; \
    curl -fsSL -o "/tmp/$file" "https://github.com/lycheeverse/lychee/releases/download/lychee-v${LYCHEE_VERSION}/$file"; \
    echo "$sum  /tmp/$file" | sha256sum -c -; \
    mkdir /tmp/lychee; tar -xzf "/tmp/$file" -C /tmp/lychee; \
    install -m 0755 "$(find /tmp/lychee -type f -name lychee)" /usr/local/bin/lychee; \
    rm -r "/tmp/$file" /tmp/lychee; \
    lychee --version

RUN npm install -g markdownlint-cli2@0.24.2

USER node
WORKDIR /work
