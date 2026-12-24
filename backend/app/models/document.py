from sqlalchemy import JSON, Column
from sqlmodel import Field

from app.models.base import TimestampMixin


class Document(TimestampMixin, table=True):
    id: int | None = Field(default=None, primary_key=True)
    file_hash: str = Field(index=True, unique=True)  # sha256(文件字节)
    filename: str
    mime: str  # 类型
    size_bytes: int
    version: int = 1
    status: str = Field(default="pending", index=True)
    error: str | None = None  # error 可以保存失败信息
    chunk_count: int = 0
    token_count: int = 0
    strategy: str = "parent_child"  # strategy 记录采用的切分策略
    process_log: dict = Field(default_factory=dict, sa_column=Column(JSON))
    stored_path: str = Field(default="")  # 相对 upload_dir 的路径，便于换机器迁移
