FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends php-cli php-sqlite3 python3 python3-venv php-cli &&php-cli && rm -rf /var/lib/apt/lists/*
RUN --mount=type=bind,source=.poly,target=/bundle set -eu; \
    if [ -f /bundle/poly-linux ]; then \
        cp /bundle/poly-linux /usr/local/bin/poly; \
    else \
        apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*; \
        curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 \
          https://github.com/Cesare-S/PolyFramework-Releases/releases/download/v0.1.0/poly-linux-amd64 -o /usr/local/bin/poly; \
    fi; \
    echo 'e8b423d9fa24ee5c4ed3d8bed0271b2ad9ce865a4b0b60cd1f3c9662b0a47856  /usr/local/bin/poly' | sha256sum -c -; \
    chmod 755 /usr/local/bin/poly
COPY .poly/LICENSE .poly/toon-go.txt .poly/go.txt /usr/local/share/licenses/poly/
RUN test "$(poly --version)" = "poly 0.1.0"
WORKDIR /app
COPY requirements.txt .
RUN python3 -m venv /opt/env && /opt/env/bin/pip install -r requirements.txt
ENV PATH="/opt/env/bin:$PATH"
COPY --chown=65534:65534 app app
COPY config config
COPY --chown=65534:65534 storage storage
COPY public public
COPY routes routes
COPY poly.toon .
USER 65534:65534
ENV POLY_CONTAINER_HTTP=1
EXPOSE 8083
ENTRYPOINT ["poly","dev"]
