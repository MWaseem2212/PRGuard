
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

COPY pyproject.toml uv.lock README.md ./

RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src

RUN uv sync --frozen --no-dev

RUN groupadd --system prguard \
    && useradd --system --gid prguard --create-home prguard \
    && chown -R prguard:prguard /app

USER prguard

CMD ["uv","run","--no-sync","celery","-A","prguard.workers.celery_app:celery_app","worker","--loglevel=INFO","--queues=pr_reviews","--concurrency=2"]
