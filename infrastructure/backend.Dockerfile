FROM python:3.12.13-slim-trixie AS builder
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
FROM debian:trixie-slim AS ffmpeg
COPY infrastructure/build-ffmpeg.sh /build-ffmpeg.sh
RUN sh /build-ffmpeg.sh
FROM python:3.12.13-slim-trixie AS runtime
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends libx264-164 libdav1d7 && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 10001 app
RUN python -m pip uninstall -y pip
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY --from=ffmpeg /opt/ffmpeg /opt/ffmpeg
COPY --chown=app:app . .
RUN mkdir -p /app/storage && chown app:app /app/storage
ENV PATH="/app/.venv/bin:/opt/ffmpeg/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--worker-class", "gthread", "--workers", "2", "--threads", "4", "--timeout", "60", "--limit-request-line", "4094"]
