# 解析器与注册表

import re
from abc import ABC, abstractmethod
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

# ---------- 工具函数 ----------

class _TextExtractor(HTMLParser):
    """只提取文本，并在块级标签处补换行，避免整篇挤成一行。"""

    _BLOCK = {"p", "br", "div", "li", "tr", "table", "h1", "h2", "h3", "h4", "h5", "h6"}
    _SKIP = {"script", "style"}

    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in self._SKIP:
            self._skip_depth += 1
        if tag in self._BLOCK:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIP:
            self._skip_depth = max(0, self._skip_depth - 1)
        if tag in self._BLOCK:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip_depth:
            self._parts.append(data)


def strip_tags(html: str) -> str:
    """HTML → 纯文本。用标准库解析，不用正则，避免正文里的 < > 被误伤。"""
    parser = _TextExtractor()
    parser.feed(html)
    text = "".join(parser._parts)
    text = unescape(text)                 # &amp; &lt; 等实体还原
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def table_to_markdown(table) -> str:
    """python-docx 的 Table → Markdown 管道表。

    注意：docx 合并单元格会让同一个 cell 对象在多行重复出现，
    这里按“原样重复”处理，不做智能合并，属于已知限制。
    """
    rows: list[list[str]] = []
    for row in table.rows:
        cells: list[str] = []
        for cell in row.cells:
            txt = " ".join(cell.text.split())      # 折叠单元格内换行与多余空白
            txt = txt.replace("|", "\\|")          # 竖线会破坏 Markdown 表格
            cells.append(txt)
        rows.append(cells)

    if not rows:
        return ""

    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]   # 补齐参差行

    lines = [
        "| " + " | ".join(rows[0]) + " |",
        "| " + " | ".join(["---"] * width) + " |",
    ]
    for r in rows[1:]:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)


# ---------- 解析器 ----------

class BaseParser(ABC):
    mime: str

    @abstractmethod
    def parse(self, path: Path) -> str:
        ...


class MarkdownParser(BaseParser):
    mime = "text/markdown"

    def parse(self, path: Path) -> str:
        import markdown

        raw = path.read_text(encoding="utf-8")
        # 开 tables 扩展，让 Markdown 表格也能被正确渲染后再转文本
        html = markdown.markdown(raw, extensions=["tables", "fenced_code"])
        return strip_tags(html)


class DocxParser(BaseParser):
    mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    def parse(self, path: Path) -> str:
        from docx import Document as DocxDocument

        doc = DocxDocument(str(path))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            md = table_to_markdown(table)
            if md:
                parts.append(md)
        return "\n\n".join(parts)


class PdfParser(BaseParser):
    mime = "application/pdf"

    def parse(self, path: Path) -> str:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise ValueError("加密 PDF 暂不支持")
        pages = []
        for i, page in enumerate(reader.pages):
            txt = page.extract_text() or ""
            if txt.strip():
                pages.append(f"<page index={i}>\n{txt.strip()}\n</page>")
        return "\n\n".join(pages)


PARSERS = {p.mime: p for p in (MarkdownParser, DocxParser, PdfParser)}

EXTENSION_MIMES = {
    ".md": MarkdownParser.mime,
    ".markdown": MarkdownParser.mime,
    ".docx": DocxParser.mime,
    ".pdf": PdfParser.mime,
}


def resolve_upload_mime(filename: str | None, content_type: str | None) -> str:
    if content_type and content_type != "application/octet-stream":
        return content_type
    extension_mime = EXTENSION_MIMES.get(Path(filename or "").suffix.lower())
    return extension_mime or content_type or "application/octet-stream"


def get_parser(mime: str) -> BaseParser:
    cls = PARSERS.get(mime)
    if not cls:
        raise ValueError(f"不支持的格式: {mime}")
    return cls()