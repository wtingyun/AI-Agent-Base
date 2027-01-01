from fastapi import APIRouter, Query
from sqlalchemy import text
from sqlmodel import Session

from app.core.db import engine

router = APIRouter(prefix="/search", tags=["search"])

@router.get("")
def vector_search(q: str = Query(..., min_length=1), k: int = Query(5, ge=1, le=20)):
    from app.services.ingest.embedder import embed_batch

    qvec = embed_batch([q])[0]
    qvec_param = "[" + ",".join(str(value) for value in qvec) + "]"
    with Session(engine) as session:
        rows = session.execute(
            text("""
            SELECT c.id, c.document_id, c.seq, c.parent_seq, c.text,
                   1 - (c.embedding <=> CAST(:q AS vector)) AS score
            FROM chunk c
            JOIN document d ON d.id = c.document_id
            WHERE d.status = 'ready' AND c.embedding IS NOT NULL
            ORDER BY c.embedding <=> CAST(:q AS vector)
            LIMIT :k
            """),
            {"q": qvec_param, "k": k},
        ).mappings().all()
    return {"query": q, "results": [dict(r) for r in rows]}