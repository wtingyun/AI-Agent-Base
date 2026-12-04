from typing import Optional
from sqlmodel import Field

from app.models.base import TimestampMixin

class RunRecord(TimestampMixin, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    run_id: str = Field(index=True, unique=True)
    graph_name: str
    status: str = Field(default="pending")  # pending/running/success/failed
    input_summary: Optional[str] = None
    output_summary: Optional[str] = None
    total_tokens: int = 0
    latency_ms: int = 0
    error: Optional[str] = None