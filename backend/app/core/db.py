from sqlalchemy import text
from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings

# 创建数据库引擎，使用配置文件中的数据库连接地址
engine = create_engine(settings.database_url, echo=False)

INDEX_SQL = [
    "CREATE INDEX IF NOT EXISTS chunk_embedding_hnsw ON chunk USING hnsw (embedding vector_cosine_ops);",
    "CREATE UNIQUE INDEX IF NOT EXISTS chunk_doc_seq_uniq ON chunk (document_id, seq);",
]


# 官方更推荐使用 engine.begin() 来替代 connect() + commit() 的组合38。
def init_indexes() -> None:
    if engine.dialect.name != "postgresql":
        return

    with engine.begin() as conn:
        for sql in INDEX_SQL:
            conn.execute(text(sql))


def init_db() -> None:
    from app import models  # noqa: F401  确保表被注册

    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

    SQLModel.metadata.create_all(engine)


# Session()：数据库会话类，用于执行增删改查操作
def get_session():
    with Session(engine) as session:
        yield session
