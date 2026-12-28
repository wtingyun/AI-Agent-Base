# Document/Chunk 的数据库操作
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.db import engine
from app.models.document import Document


def find_by_hash(file_hash: str) -> Document | None:
    with Session(engine) as session:
        return session.exec(select(Document).where(Document.file_hash == file_hash)).first()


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
    strategy: str,
    stored_path: str,
) -> tuple[Document, bool]:
    doc = Document(
        file_hash=file_hash,
        filename=filename,
        mime=mime,
        size_bytes=size_bytes,
        strategy=strategy,
        stored_path=stored_path,
    )

    with Session(engine) as session:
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
