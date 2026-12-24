from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlmodel import Session

from app.core.config import settings
from app.core.db import engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    try:
        with Session(engine) as session:
            session.execute(text("SELECT 1"))
        return {"status": "ok", "db": "ok", "env": settings.app_env}
    except Exception:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "db": "error", "env": settings.app_env}
        )
