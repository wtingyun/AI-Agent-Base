# 串起全流程，更新状态机

import time
import traceback

from app.services.ingest.clean import drop_repeated_lines, normalize
from app.services.ingest.embedder import count_tokens, embed_batch
from app.services.ingest.parsers import get_parser
from app.services.ingest.repository import (
    get_document,
    mark_superseded,
    path_for,
    save_chunks,
    update_status,
)
from app.services.ingest.splitters import split_by_strategy

STAGES = ["parsing", "chunking", "embedding"]

def process_document(document_id: int) -> None:
    doc = get_document(document_id)
    if not doc:
        return
    log = dict(doc.process_log)
    current_stage = "parsing"
    try:
        # 1) 解析
        current_stage = "parsing"
        update_status(document_id, "parsing")
        t0 = time.perf_counter()
        parser = get_parser(doc.mime)
        raw_text = parser.parse(path_for(doc))
        text = drop_repeated_lines(normalize(raw_text))
        log["parsing_ms"] = int((time.perf_counter() - t0) * 1000)
        log["raw_chars"] = len(raw_text)

        # 2) 切块
        current_stage = "chunking"
        update_status(document_id, "chunking")
        t0 = time.perf_counter()
        drafts = split_by_strategy(text, doc.strategy)
        tokens = [count_tokens(d.text) for d in drafts]
        log["chunking_ms"] = int((time.perf_counter() - t0) * 1000)
        log["chunk_count"] = len(drafts)

        # 3) 向量化 + 入库
        current_stage = "embedding"
        update_status(document_id, "embedding")
        t0 = time.perf_counter()
        embeddings = embed_batch([d.text for d in drafts])
        log["embedding_ms"] = int((time.perf_counter() - t0) * 1000)
        saved = save_chunks(document_id, drafts, embeddings, tokens)

        if doc.version > 1:
            mark_superseded(doc.filename, doc.version)

        update_status(document_id, "ready",
                      chunk_count=saved, token_count=sum(tokens), process_log=log)
    except Exception as exc:
        log["failed_at"] = current_stage
        log["traceback"] = traceback.format_exc()[-1000:]
        update_status(document_id, "failed", error=str(exc), process_log=log)