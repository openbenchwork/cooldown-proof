FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /usr/local/bin/

RUN pip install --no-cache-dir --quiet --upgrade pip==26.3.1

WORKDIR /work
