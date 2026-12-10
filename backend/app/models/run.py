
from sqlmodel import Field

from app.models.base import TimestampMixin


class RunRecord(TimestampMixin, table=True):
    id: int | None = Field(default=None, primary_key=True)
    run_id: str = Field(index=True, unique=True)
    graph_name: str
    status: str = Field(default="pending")  # pending/running/success/failed
    input_summary: str | None = None
    output_summary: str | None = None
    total_tokens: int = 0
    latency_ms: int = 0
    error: str | None = None