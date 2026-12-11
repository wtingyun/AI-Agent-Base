FROM python:3.13.12-slim

WORKDIR /app

# 用官方镜像拷贝 uv，比 pip install 更快更稳
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
    UV_HTTP_TIMEOUT=120

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# 先只拷依赖文件，最大化利用缓存
COPY pyproject.toml uv.lock ./

# 构建期就把依赖装好（--no-install-project 先只装第三方依赖）
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# 再拷源码
COPY . .

# 把 venv 的 bin 加入 PATH，这样能直接用 uvicorn
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

# 直接启动 uvicorn，不再用 uv run，避免运行时重新同步依赖
# CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
CMD ["sh", "-c", "uv run uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

