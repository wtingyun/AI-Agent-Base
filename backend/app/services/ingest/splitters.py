import re
from collections.abc import Callable
from dataclasses import dataclass, field

# ---------- 统一数据结构 ----------

@dataclass
class ChunkDraft:
    seq: int
    text: str
    parent_seq: int | None = None
    meta: dict = field(default_factory=dict)


# ---------- 底层滑窗 ----------

_SENTENCE_END = re.compile(r"[。！？；;!\?\n]")


def _char_windows(text: str, size: int, overlap: int) -> list[str]:
    """固定长度滑窗 + 重叠，切点向后吸附到句子/换行边界。

    - size:    每块目标字符数
    - overlap: 相邻块重叠字符数，必须 < size
    - 吸附上限：最多再吞 size 的 20%，避免为了找边界吞下超长段落
    """
    if size <= 0:
        raise ValueError("chunk_size 必须为正数")
    if overlap < 0:
        raise ValueError("overlap 不能为负数")
    if overlap >= size:
        raise ValueError(f"overlap({overlap}) 必须小于 chunk_size({size})")

    n = len(text)
    out: list[str] = []
    start = 0
    while start < n:
        end = min(start + size, n)
        if end < n:
            limit = min(n, end + int(size * 0.2))
            m = _SENTENCE_END.search(text, end, limit)
            if m:
                end = m.end()
        piece = text[start:end].strip()
        if piece:
            out.append(piece)
        if end >= n:
            break
        # 关键：保证严格前进，防止 overlap 过大或吸附导致死循环
        start = max(start + 1, end - overlap)
    return out


# ---------- 三种策略 ----------

def split_fixed(text: str, chunk_size: int = 800, overlap: int = 120) -> list[ChunkDraft]:
    """策略一：固定长度 + 重叠。基线，简单但可能切断语义。"""
    pieces = _char_windows(text, chunk_size, overlap)
    return [
        ChunkDraft(seq=i, text=p, meta={"strategy": "fixed", "chunk_size": chunk_size, "overlap": overlap})
        for i, p in enumerate(pieces)
    ]


def split_semantic(text: str, min_section: int = 200, max_section: int = 1200) -> list[ChunkDraft]:
    """策略二：按 Markdown 标题 / 空行切段落，过小段落向后合并，过大段落再滑窗。

    Markdown 标题是硬边界；标题内较短的段落可以合并，但不会跨标题合并。
    """
    drafts: list[ChunkDraft] = []
    seq = 0
    heading_sections = re.split(r"(?m)(?=^#{1,3} +)", text)
    for heading_section in heading_sections:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", heading_section) if part.strip()]
        merged: list[str] = []
        buf = ""
        for paragraph in paragraphs:
            buf = f"{buf}\n\n{paragraph}".strip() if buf else paragraph
            if len(buf) >= min_section:
                merged.append(buf)
                buf = ""
        if buf:
            merged.append(buf)

        for sec in merged:
            if len(sec) <= max_section:
                drafts.append(ChunkDraft(seq=seq, text=sec, meta={"strategy": "semantic"}))
                seq += 1
            else:
                for piece in _char_windows(sec, max_section, overlap=150):
                    drafts.append(
                        ChunkDraft(seq=seq, text=piece, meta={"strategy": "semantic", "split_long": True})
                    )
                    seq += 1
    return drafts


def split_parent_child(text: str, parent_min: int = 300, child_size: int = 400, child_overlap: int = 60) -> list[ChunkDraft]:
    """策略三：父子文档。parent 保留完整章节供生成用，child 负责被检索命中。"""
    sections = [s.strip() for s in re.split(r"\n(?=#{1,3} )", text) if s.strip()]
    if not sections:
        sections = [text]

    drafts: list[ChunkDraft] = []
    seq = 0
    for sec in sections:
        parent_seq = seq
        drafts.append(
            ChunkDraft(seq=seq, text=sec, parent_seq=None,
                       meta={"strategy": "parent_child", "role": "parent", "len": len(sec)})
        )
        seq += 1
        if len(sec) > child_size:
            for piece in _char_windows(sec, child_size, child_overlap):
                drafts.append(
                    ChunkDraft(seq=seq, text=piece, parent_seq=parent_seq,
                               meta={"strategy": "parent_child", "role": "child"})
                )
                seq += 1
    return drafts


# ---------- 工厂 ----------

STRATEGIES: dict[str, Callable[..., list[ChunkDraft]]] = {
    "fixed": split_fixed,
    "semantic": split_semantic,
    "parent_child": split_parent_child,
}


def split_by_strategy(text: str, strategy: str, **kwargs) -> list[ChunkDraft]:
    fn = STRATEGIES.get(strategy)
    if not fn:
        raise ValueError(f"未知切块策略: {strategy}，可选: {list(STRATEGIES)}")
    return fn(text, **kwargs)