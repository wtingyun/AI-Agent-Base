# FastAPI 后端应用的入口文件
# 负责创建应用实例、配置跨域中间件、并注册路由。
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.core.config import settings
from app.core.db import init_db, init_indexes

app = FastAPI(title="AI Agent Base", version="0.1.0")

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

app.include_router(health_router)

init_db()
init_indexes()


@app.get("/")
def root():
    return {"service": "ai-agent-base", "env": settings.app_env}
