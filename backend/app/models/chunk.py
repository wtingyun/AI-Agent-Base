from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Column
from sqlmodel import Field

from app.models.base import TimestampMixin


# 文档分块表，一行代表某个文档切分出来的一个文本块。
class Chunk(TimestampMixin, table=True):
    id: int | None = Field(default=None, primary_key=True)  # 分块记录的数据库主键
    document_id: int = Field(
        foreign_key="document.id", index=True
    )  # 所属文档 ID，外键指向 document.id，并加索引，方便按文档查询其所有分块
    seq: int  # 分块在文档中的顺序编号
    text: str  # 分块正文
    text_hash: str = Field(
        index=True
    )  # 正文的哈希值，并加索引，可用于快速查找内容相同的块。它没有设为唯一，因此不能单独阻止重复记录。
    token_count: int = 0  # 该块的 token 数，便于控制上下文长度或估算成本。
    parent_seq: int | None = None  # 父子文档策略用
    meta: dict = Field(
        default_factory=dict, sa_column=Column(JSON)
    )  # JSON 元数据，适合存储页码、标题、来源等不同格式的附加信息。
    embedding: list[float] | None = Field(
        default=None, sa_column=Column(Vector(1536))
    )  # 向量表示，便于语义相似度检索。这里固定为 1536 维，必须与所用 embedding 模型的输出维度一致。
