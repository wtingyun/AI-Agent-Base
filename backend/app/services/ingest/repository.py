# Document/Chunk 的数据库操作
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.config import settings
from app.core.db import engine
from app.models.document import Document

# ---------- 工具 ----------

def sha256_text(text: str) -> str:
    """对文本内容做 sha256, 用于 chunk 级去重与变更检测。

    先做轻量归一化（折叠空白），避免仅仅因为换行/空格差异
    就把同一段文字判定为“新内容”。
    """
    normalized = " ".join(text.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def path_for(doc: Document) -> Path:
    """Resolve the uploaded file from its path relative to the upload directory."""
    path = Path(settings.upload_dir) / doc.stored_path
    if not path.is_file():
        raise FileNotFoundError(f"找不到文档文件: document_id={doc.id}")
    return path

def find_by_hash(file_hash: str) -> Document | None:
    with Session(engine) as session:
        return session.query(Document).filter(Document.file_hash == file_hash).first()


def get_document(document_id: int) -> Document | None:
    with Session(engine) as session:
        return session.get(Document, document_id)


# *号是个分隔符，作用是：强制它后面的所有参数，必须以“关键字”形式传入（即参数名=值），不能按位置传。
# 学术名叫“仅限关键字参数”
def create_document(
    *,
    file_hash: str,
    filename: str,
    mime: str,
    size_bytes: int,
    strategy: str = "parent_child",
    stored_path: str,
) -> tuple[Document, bool]:
    with Session(engine) as session:
        latest = session.exec(
            select(Document)
            .where(Document.filename == filename)
            .order_by(Document.version.desc())
            .limit(1)
        ).first()
        version = latest.version + 1 if latest else 1
        doc = Document(
            file_hash=file_hash,
            filename=filename,
            mime=mime,
            size_bytes=size_bytes,
            version=version,
            status="pending",
            strategy=strategy,
            stored_path=stored_path,
        )
        try:
            session.add(doc)
            session.commit()
            session.refresh(doc)
            return doc, True
        except IntegrityError:
            session.rollback()
            existing = session.exec(select(Document).where(Document.file_hash == file_hash)).first()
            if existing is None:
                raise
            return existing, False

def mark_superseded(filename: str, current_version: int) -> int:
    """把同名文档中版本号低于 current_version 的记录标记为 superseded。"""
    with Session(engine) as session:
        rows = (
            session.query(Document)
            .filter(Document.filename == filename, Document.version < current_version)
            .all()
        )
        for r in rows:
            r.status = "superseded"
            r.updated_at = datetime.now(UTC)
            session.add(r)
        session.commit()
        return len(rows)

def save_chunks(document_id: int, drafts: list[Any], embeddings: list[list[float]],
                token_counts: list[int]) -> int:
    rows = [
        {
            "document_id": document_id, "seq": d.seq, "text": d.text,
            "text_hash": sha256_text(d.text), "token_count": tc,
            "parent_seq": d.parent_seq, "meta": json.dumps(d.meta or {}),
            "embedding": emb,
        }
        for d, emb, tc in zip(drafts, embeddings, token_counts, strict=False)
    ]
    with Session(engine) as session:
        delete_chunks_of(document_id, session=session)
        if rows:
            session.execute(
                text("""
                INSERT INTO chunk (document_id, seq, text, text_hash, token_count,
                                   parent_seq, meta, embedding, created_at, updated_at)
                VALUES (:document_id, :seq, :text, :text_hash, :token_count,
                        :parent_seq, :meta, :embedding, NOW(), NOW())
                ON CONFLICT (document_id, seq) DO UPDATE
                SET text = EXCLUDED.text, embedding = EXCLUDED.embedding,
                    token_count = EXCLUDED.token_count, updated_at = NOW()
                """),
                rows,
            )
        session.commit()
    return len(rows)

def update_status(document_id: int, status: str, error: str | None = None, **fields) -> None:
    with Session(engine) as session:
        doc = session.get(Document, document_id)
        if not doc:
            return
        doc.status = status
        if error:
            doc.error = error[:500]
        for k, v in fields.items():
            setattr(doc, k, v)
        doc.updated_at = datetime.now(UTC)
        session.add(doc)
        session.commit()

def delete_chunks_of(document_id: int, *, session: Session | None = None) -> int:
    """Delete a document's chunks, reusing a caller transaction when supplied."""
    if session is None:
        with Session(engine) as own_session:
            deleted = delete_chunks_of(document_id, session=own_session)
            own_session.commit()
            return deleted

    result = session.execute(
        text("DELETE FROM chunk WHERE document_id = :document_id"),
        {"document_id": document_id},
    )
    return result.rowcount or 0
