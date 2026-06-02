FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY wfirma_mcp/ ./wfirma_mcp/

RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"
ENV WFIRMA_TRANSPORT=http
ENV WFIRMA_HTTP_PORT=8000

EXPOSE 8000

CMD ["wfirma-mcp"]
