# FastAPI 后端应用的入口文件
# 负责创建应用实例、配置跨域中间件、并注册路由。
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.document import router as document_router
from app.api.health import router as health_router
from app.core.config import settings
from app.core.db import init_db, init_indexes
from app.core.fs import check_writable, ensure_dirs


@asynccontextmanager
async def lifespan(app: FastAPI):
    created = ensure_dirs()
    if created:
        print(f"[startup] 已创建目录: {[str(p) for p in created]}")

    ok, msg = check_writable()
    if not ok:
        # 关键：启动就失败，而不是等到用户上传时才 500
        raise RuntimeError(f"启动失败，上传目录不可用 → {msg}")
    print(f"[startup] 上传目录就绪: {msg}")

    init_db()
    init_indexes()
    yield


app = FastAPI(title="AI Agent Base", version="0.1.0", lifespan=lifespan)

app.include_router(health_router)
app.include_router(document_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://wty-agent-web.pages.dev",
        "https://*.pages.dev",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"service": "ai-agent-base", "env": settings.app_env}
