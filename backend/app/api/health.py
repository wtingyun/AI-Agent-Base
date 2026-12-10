from fastapi import APIRouter
from sqlalchemy import text
from sqlmodel import Session

from app.core.config import settings
from app.core.db import engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    db_ok = "ok"
    try:
        with Session(engine) as session:
            session.execute(text("SELECT 1"))
    except Exception:
        db_ok = "error"
    return {"status": "ok", "db": db_ok, "env": settings.app_env}
