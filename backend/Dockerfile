# syntax=docker/dockerfile:1

# API image of L'Orchidée.
#   target "dev":  development dependencies, code mounted as a volume (docker-compose.dev.yml)
#   target "prod": runtime dependencies only, code baked in, non-root user, Gunicorn

FROM ghcr.io/astral-sh/uv:0.13.7 AS uv

FROM python:3.12.16-slim-trixie AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    PATH="/opt/venv/bin:$PATH"
WORKDIR /app


FROM base AS dev
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project
# The container runs with the host user id (see docker-compose.dev.yml), which has no
# home directory in this image.
ENV HOME=/tmp
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]


FROM base AS builder
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev


FROM base AS prod
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home --home-dir /nonexistent \
       --shell /usr/sbin/nologin app
COPY --from=builder /opt/venv /opt/venv
# Code stays owned by root: the app user can read it but not modify it.
COPY . .
ENV DJANGO_SETTINGS_MODULE=config.settings.prod
# collectstatic only needs settings to load: build-time placeholders, never reused at runtime.
RUN DJANGO_SECRET_KEY=collectstatic-build-only \
    DJANGO_FIELD_ENCRYPTION_KEY=collectstatic-build-only-encryption \
    DJANGO_FIELD_HMAC_KEY=collectstatic-build-only-hmac \
    DJANGO_ALLOWED_HOSTS=localhost \
    DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost \
    POSTGRES_DB=build POSTGRES_USER=build POSTGRES_PASSWORD=build \
    python manage.py collectstatic --noinput
USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
