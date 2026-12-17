FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends php-cli php-sqlite3 python3 python3-venv && rm -rf /var/lib/apt/lists/*
RUN --mount=type=bind,source=.poly,target=/bundle set -eu; \
    if [ -f /bundle/poly-linux ]; then \
        cp /bundle/poly-linux /usr/local/bin/poly; \
    else \
        apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*; \
        curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 \
          https://github.com/Cesare-S/PolyFramework-Releases/releases/download/v0.2.0/poly-linux-amd64 -o /usr/local/bin/poly; \
    fi; \
    echo 'f777317ae1988db503c7f876bddbe11cde59fc85465d9390355ea1b02faf5413  /usr/local/bin/poly' | sha256sum -c -; \
    chmod 755 /usr/local/bin/poly
COPY .poly/LICENSE .poly/toon-go.txt .poly/go.txt .poly/jobs.txt /usr/local/share/licenses/poly/
RUN test "$(poly --version)" = "poly 0.2.0"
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
ARG LOCAL_UID=1000
ARG LOCAL_GID=1000
RUN mkdir -p storage/jobs && chown "$LOCAL_UID:$LOCAL_GID" storage/jobs && chmod 700 storage/jobs
USER 65534:65534
ENV POLY_CONTAINER_HTTP=1
EXPOSE 8082
ENTRYPOINT ["poly","dev"]
