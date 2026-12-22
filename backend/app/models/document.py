from typing import Optional
from sqlalchemy import JSON, Column
from sqlmodel import Field

from app.models.base import TimestampMixin

# 按文件内容去重：file_hash 保存文件字节的 SHA-256，并设置 unique=True。同一份内容即使换了文件名，也能识别为重复文件；index=True 也便于按哈希快速查询
class Document(TimestampMixin, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    file_hash: str = Field(index=True, unique=True)      # sha256(文件字节)
    filename: str
    mime: str # 类型
    size_bytes: int
    version: int = 1
    status: str = Field(default="pending", index=True)
    error: Optional[str] = None # error 可以保存失败信息
    chunk_count: int = 0
    token_count: int = 0
    strategy: str = "parent_child" # strategy 记录采用的切分策略
    process_log: dict = Field(default_factory=dict, sa_column=Column(JSON))
    stored_path: str = Field(default="")   # 相对 upload_dir 的路径，便于换机器迁移