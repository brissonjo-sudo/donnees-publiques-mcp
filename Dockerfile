# Base identique à droit-francais-skill, figée par condensat.
FROM python:3.15-alpine@sha256:20a82dbc2783112ddb91d1534603f802d222a3e63e593cd002eb2ac534e70211

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MCP_HOST=0.0.0.0 \
    MCP_LOG_LEVEL=WARNING \
    PORT=8000

WORKDIR /app
RUN apk upgrade --no-cache
RUN addgroup -S app && adduser -S -G app app

COPY requirements-mcp.txt constraints-mcp.txt ./
RUN python -m pip install --no-cache-dir --requirement requirements-mcp.txt --constraint constraints-mcp.txt \
    && python -m pip uninstall --yes pip

COPY mcp_server/ ./mcp_server/

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/health', timeout=3).read()"]
CMD ["python", "mcp_server/server.py", "--transport", "streamable-http"]
