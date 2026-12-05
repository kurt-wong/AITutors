"""Convert classical-Chinese .docx sources to a text PDF, then ingest via the
existing pdf_text path (no OCR, no trust relaxation).  Source docx is untouched.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

SRC = Path(r"D:\Project\AITutors\Knowledge Intelligence\tests\教辅书")
OUT_PDF = Path(r"D:\Project\AITutors\Knowledge Intelligence\runs\_docx_convert")
OUT_MAP = Path(r"D:\Project\AITutors\Knowledge Intelligence\Retrieval\subject_coverage_quality_01\inventory\docx_source_map.json")
CHARS_PER_LINE = 42
LINES_PER_PAGE = 46

pdfmetrics.registerFont(TTFont("SimSun", r"C:\Windows\Fonts\simsun.ttc", subfontIndex=0))

FILES = [
    ("必背18个文言虚词+小故事练习(2).docx", "必背18个文言虚词（含小故事练习）"),
    ("必背120个文言实词（1-40）.docx", "必背120个文言实词（1-40）"),
    ("必背120个文言实词（41-80）.docx", "必背120个文言实词（41-80）"),
    ("必背120个文言实词（81-120）.docx", "必背120个文言实词（81-120）"),
    ("120个文言实词小故事.docx", "120个文言实词小故事"),
    ("文言翻译.docx", "文言翻译方法"),
    ("文言断句.docx", "文言断句方法"),
    ("2024年暑假初高衔接：文言文语法知识（词类活用、特殊句式）.docx", "文言语法：词类活用与特殊句式"),
    ("文言句式.docx", "文言句式"),
]


def iter_blocks(doc):
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag.endswith("}p"):
            yield Paragraph(child, doc)
        elif child.tag.endswith("}tbl"):
            yield Table(child, doc)


def blocks_of(path: Path) -> list[str]:
    doc = Document(path)
    lines: list[str] = []
    for b in iter_blocks(doc):
        if isinstance(b, Paragraph):
            t = b.text.replace("\x00", "").strip()
            if t:
                lines.append(t)
        else:
            for row in b.rows:
                cells = []
                for c in row.cells:
                    t = c.text.replace("\x00", "").strip().replace("\n", " ")
                    if t and (not cells or cells[-1] != t):
                        cells.append(t)
                if cells:
                    lines.append(" | ".join(cells))
    return lines


def render_pdf(lines: list[str], out: Path) -> int:
    c = canvas.Canvas(str(out), pagesize=A4)
    w, h = A4
    x, y = 45, h - 50
    page = 0
    for line in lines:
        chunks = [line[i:i + CHARS_PER_LINE] for i in range(0, len(line), CHARS_PER_LINE)] or [""]
        for ch in chunks:
            if y < 45:
                c.showPage(); page += 1; y = h - 50
                c.setFont("SimSun", 10)
            c.setFont("SimSun", 10)
            c.drawString(x, y, ch)
            y -= 15
        y -= 4
    c.save()
    return page + 1


def convert(name: str, title: str) -> dict:
    src = SRC / name
    stem = src.stem.replace("（", "_").replace("）", "").replace("+", "_")
    out = OUT_PDF / (hashlib.sha1(name.encode()).hexdigest()[:10] + ".pdf")
    lines = blocks_of(src)
    pages = render_pdf(lines, out)
    return {"source_docx": str(src), "docx_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
            "title": title, "pdf": str(out), "pages": pages,
            "paragraphs_lines": len(lines),
            "text_chars": sum(len(x) for x in lines)}


def main() -> int:
    OUT_PDF.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:]
    out = []
    for name, title in FILES:
        if only and name not in only:
            continue
        rec = convert(name, title)
        out.append(rec)
        print(json.dumps({"title": title, "pages": rec["pages"], "chars": rec["text_chars"]},
                         ensure_ascii=True))
    if not only:
        OUT_MAP.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
