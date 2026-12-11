FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl composer php-cli php-pgsql php-fpdf python3 python3-venv libpq5 && rm -rf /var/lib/apt/lists/*
RUN --mount=type=bind,source=.poly,target=/bundle set -eu; \
    if [ -f /bundle/poly-linux ]; then \
        cp /bundle/poly-linux /usr/local/bin/poly; \
    else \
        curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 \
          https://github.com/Cesare-S/PolyFramework-Releases/releases/download/v0.1.0/poly-linux-amd64 -o /usr/local/bin/poly; \
    fi; \
    echo 'e8b423d9fa24ee5c4ed3d8bed0271b2ad9ce865a4b0b60cd1f3c9662b0a47856  /usr/local/bin/poly' | sha256sum -c -; \
    chmod 755 /usr/local/bin/poly
COPY .poly/LICENSE .poly/toon-go.txt .poly/go.txt /usr/local/share/licenses/poly/
COPY licenses/ /usr/local/share/licenses/chart.js/
RUN test "$(poly --version)" = "poly 0.1.0"
WORKDIR /app
COPY composer.json composer.lock requirements.txt ./
RUN composer install --no-dev --no-interaction --no-autoloader \
    && python3 -m venv /opt/polystock \
    && /opt/polystock/bin/pip install --no-cache-dir -r requirements.txt
ENV PATH="/opt/polystock/bin:$PATH"
COPY app app
RUN composer dump-autoload --classmap-authoritative --no-dev
COPY config config
COPY public public
COPY routes routes
COPY poly.toon .
ARG CHART_JS_SHA256=de315773454b6076b63990bfa05ce5155a37f71992c87d7bb5f9a2ea698697ef
RUN curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 \
      https://cdn.jsdelivr.net/npm/chart.js@4.4.9/dist/chart.umd.js -o public/js/chart.js \
    && echo "$CHART_JS_SHA256  public/js/chart.js" | sha256sum -c - \
    && chmod -R a+rX /app/app /app/config /app/public /app/routes
RUN install -d -o 65534 -g 65534 -m 0700 /app/storage /app/storage/sessions
USER 65534:65534
ENV POLY_CONTAINER_HTTP=1
EXPOSE 8080 8082
ENTRYPOINT ["php","config/launch.php"]
