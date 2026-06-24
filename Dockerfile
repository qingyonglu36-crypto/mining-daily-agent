# ============================================================
# 矿权日报 Agent — Dockerfile
# ============================================================

FROM docker.m.daocloud.io/library/python:3.12-slim AS base

WORKDIR /app

# 系统依赖 (使用阿里云 Debian 镜像加速)
RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && apt-get install -y --no-install-recommends \
    libcairo2 curl \
    && rm -rf /var/lib/apt/lists/*

# Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 项目代码
COPY pyproject.toml .
COPY src/ src/

# 确保 src 可被 python -m 找到
ENV PYTHONPATH=/app

# --- MCP Server ---
FROM base AS mcp-server
# 运行时由 docker-compose 注入: MCP_SERVER_NAME / MCP_PORT
CMD ["sh", "-c", "python -m src.${MCP_SERVER_NAME}.server"]

# --- Agent CLI ---
FROM base AS agent
COPY .env* .
CMD ["python", "-m", "src.agent.main"]

# --- Agent API ---
FROM base AS agent-api
COPY .env* .
EXPOSE 8080
CMD ["python", "-m", "uvicorn", "src.agent.api:app", "--host", "0.0.0.0", "--port", "8080"]
