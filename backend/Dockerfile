FROM python:3.13.12-slim

WORKDIR /app

# 用官方镜像拷贝 uv，比 pip install 更快更稳
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# curl 是给 HEALTHCHECK 用的；同时清掉 apt 缓存控制镜像体积
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

ENV UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
    UV_HTTP_TIMEOUT=120

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# 先只拷依赖文件，最大化利用缓存
COPY pyproject.toml uv.lock ./

# 构建期就把依赖装好（--mount 必须带 id，否则 Railway 构建引擎报错）
RUN --mount=type=cache,target=/root/.cache/uv,id=cacheKey-uv-cache \
    uv sync --frozen --no-dev --no-install-project

# 再拷源码
COPY . .

# 把 venv 的 bin 加入 PATH，这样能直接用 uvicorn
ENV PATH="/app/.venv/bin:$PATH"

# Railway 需要 PORT（它注入），本地默认 8000
ENV PORT=8000

EXPOSE 8000

# Railway 没有健康检查输入框，只能靠这里声明
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f "http://127.0.0.1:${PORT}/health" || exit 1

# 直接用 venv 里的 uvicorn，避免 uv run 在运行时再做一次同步
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]