# syntax=docker/dockerfile:1
# Single-container production image for the Reflex client: the exported static
# frontend + the Reflex backend, unified on ONE port by Caddy. Deployed beside
# mymind-api + SurrealDB on the Coolify/Hetzner box; API_BASE points at the api
# over the private network. TLS is terminated by Coolify's edge proxy.

# ---- build stage: runtime deps + export the static frontend -----------------
FROM python:3.12-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_COMPILE_BYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

# Runtime deps only (no dev/test/Playwright); cached on the lockfile.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# App source, then export the static frontend to /srv.
COPY . .
# API_URL is the PUBLIC origin the compiled frontend uses for its own websocket
# (a Reflex framework setting — distinct from API_BASE, our api-client target).
# Coolify passes the real domain at build time; the default suits a local run.
ARG API_URL=http://localhost:8080
ENV API_URL=${API_URL}
# rm first: /srv pre-exists in Debian, and `mv` into an existing dir would nest
# the site at /srv/client instead of /srv.
RUN reflex export --frontend-only --no-zip \
    && rm -rf /srv \
    && mv .web/build/client /srv \
    && rm -rf .web

# ---- runtime stage: slim backend + Caddy on one port ------------------------
FROM python:3.12-slim AS runtime
COPY --from=caddy:2 /usr/bin/caddy /usr/bin/caddy

WORKDIR /app
# chown /app itself: WORKDIR made it root-owned, and the backend recreates
# `.web/` inside it at startup.
RUN adduser --disabled-password --home /app --gecos "" reflex && chown reflex /app
COPY --chown=reflex --from=build /app /app
COPY --chown=reflex --from=build /srv /srv
COPY --chown=reflex Caddyfile /etc/caddy/Caddyfile

USER reflex
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    API_BASE=http://api:3001

# Reflex does not forward SIGTERM to the backend cleanly yet.
STOPSIGNAL SIGKILL
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/').read()" || exit 1

# Caddy serves /srv and proxies backend routes to :8000; the Reflex backend runs
# the stateful websocket/event server there.
CMD caddy start --config /etc/caddy/Caddyfile --adapter caddyfile \
    && exec reflex run --env prod --backend-only --backend-port 8000
