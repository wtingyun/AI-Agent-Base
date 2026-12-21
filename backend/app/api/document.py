import hashlib
from pathlib import Path
from typing import List

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile

from app.core.config import settings
from app.services.ingest.repository import create_document, find_by_hash
from app.services.ingest.pipeline import process_document

router = APIRouter(prefix="/documents", tags=["documents"])
UPLOAD_DIR = Path(settings.upload_dir)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/upload")
async def upload_documents(
    files: List[UploadFile] = File(...),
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
            results.append({"filename": f.filename, "document_id": existing.id,
                            "status": existing.status, "dedup": True})
            continue

        path = UPLOAD_DIR / f"{file_hash[:16]}_{f.filename}"
        path.write_bytes(raw)

        doc = create_document(
            file_hash=file_hash, filename=f.filename, mime=f.content_type or "application/octet-stream",
            size_bytes=len(raw), strategy=strategy,
        )
        background.add_task(process_document, doc.id)
        results.append({"filename": f.filename, "document_id": doc.id,
                        "status": "pending", "dedup": False})
    return {"items": results}