import hashlib
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile

from app.core.config import settings
from app.models.document import Document
from app.services.ingest.parsers import resolve_upload_mime
from app.services.ingest.pipeline import process_document
from app.services.ingest.repository import (
    create_document,
    find_by_hash,
)
from app.services.ingest.repository import (
    get_document as find_document_by_id,
)

router = APIRouter(prefix="/documents", tags=["documents"])
# UPLOAD_DIR = Path(settings.upload_dir) # 从配置中取得上传目录，并转成 Path 对象。
# UPLOAD_DIR.mkdir(parents=True, exist_ok=True) # 如果目录不存在，就创建它；parents=True 表示父目录也一起创建，exist_ok=True 表示目录已存在时不报错。


def get_doc_or_404(document_id: int) -> Document:
    doc = find_document_by_id(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在")
    return doc


@router.post("/upload")
async def upload_documents(
    files: list[UploadFile] = File(...),
    strategy: str = Query("parent_child"),
    background: BackgroundTasks = None,
):
    results = []
    for f in files:
        raw = await f.read()
        if not raw:
            raise HTTPException(400, f"{f.filename} 是空文件")

        file_hash = hashlib.sha256(raw).hexdigest()
        existing = find_by_hash(file_hash)
        if existing:
            results.append(
                {
                    "filename": f.filename,
                    "document_id": existing.id,
                    "status": existing.status,
                    "dedup": True,
                }
            )
            continue

        safe_name = Path(f.filename or "unnamed").name
        # rel_key = f"{file_hash[:16]}_{safe_name}"
        path = settings.upload_dir / "raw" / f"{file_hash[:16]}_{safe_name}"
        path.parent.mkdir(parents=True, exist_ok=True)  # 兜底，正常已由 lifespan 建好
        path.write_bytes(raw)

        doc, created = create_document(
            file_hash=file_hash,
            filename=f.filename,
            mime=resolve_upload_mime(f.filename, f.content_type),
            size_bytes=len(raw),
            strategy=strategy,
            stored_path=str(path.relative_to(settings.upload_dir)),
        )
        if not created:
            results.append(
                {
                    "filename": f.filename,
                    "document_id": doc.id,
                    "status": doc.status,
                    "dedup": True,
                }
            )
            continue

        # doc.stored_path = rel_key
        background.add_task(process_document, doc.id)
        results.append(
            {"filename": f.filename, "document_id": doc.id, "status": "pending", "dedup": False}
        )
    return {"items": results}


@router.get("/{document_id}")
def get_document(document_id: int):
    doc = get_doc_or_404(document_id)
    return {
        "id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "version": doc.version,
        "chunk_count": doc.chunk_count,
        "token_count": doc.token_count,
        "error": doc.error,
        "process_log": doc.process_log,
    }


@router.post("/{document_id}/reprocess")
def reprocess(document_id: int, background: BackgroundTasks):
    doc = get_doc_or_404(document_id)
    background.add_task(process_document, doc.id)
    return {"id": doc.id, "status": "pending"}
