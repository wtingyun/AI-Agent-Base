# 文件清洗

import re
from collections import Counter


def normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def drop_repeated_lines(text: str, min_occurrences: int = 3) -> str:
    """粗暴去页眉页脚：出现次数多的短行大概率是页眉/页脚。"""
    lines = text.split("\n")
    short = [ln.strip() for ln in lines if 0 < len(ln.strip()) <= 60]
    counts = Counter(short)
    noise = {ln for ln, c in counts.items() if c >= min_occurrences}
    return "\n".join(ln for ln in lines if ln.strip() not in noise)