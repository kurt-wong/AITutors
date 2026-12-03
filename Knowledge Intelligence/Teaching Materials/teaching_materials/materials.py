"""Deterministic teaching-material unit construction from OCR lines."""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from pathlib import Path

MATERIAL_TYPES = ("explanation", "example", "solution", "summary", "image", "table", "method")
_CJK = r"\u4e00-\u9fff"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def clean_ocr_text(text: str) -> str:
    text = (text or "").strip()
    text = re.sub(rf"(?<=[{_CJK}])\s+(?=[{_CJK}])", "", text)
    text = re.sub(rf"(?<=[）】〗])\s+(?=[{_CJK}])", "", text)
    text = re.sub(r"\s+(?=[，。；：、！？）】〗])", "", text)
    text = re.sub(r"(?<=[（【〖])\s+", "", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def inspect_line(line: dict, page_width: int, page_height: int) -> dict:
    text = clean_ocr_text(line.get("text") or "")
    bbox = [float(x) for x in line.get("bbox") or [0, 0, 0, 0]]
    x0, y0, x1, y1 = bbox
    width = max(0.0, x1 - x0)
    height = max(0.0, y1 - y0)
    return {
        "text": text,
        "bbox": bbox,
        "width": width,
        "height": height,
        "is_sidebar": x0 > page_width * 0.82 and width < page_width * 0.28,
        "is_header": y0 < page_height * 0.10,
        "is_footer": y0 > page_height * 0.92,
    }


def should_skip(meta: dict) -> bool:
    text = meta["text"]
    if not text:
        return True
    if meta["is_sidebar"]:
        return True
    if re.search(r"微信|学霸教辅|B\s*站|印象笔记|扫码|关注|bz", text):
        return True
    if meta["is_header"] and ("第一章" in text or "物质及其变化" in text):
        return True
    if meta["is_footer"] and len(text) <= 8:
        return True
    if re.fullmatch(r"[\d\W_]+", text):
        return True
    return False


def _heading(text: str) -> tuple[str, str] | None:
    if re.match(r"^第[一二三四五六七八九十]+[章节]", text):
        return "explanation", "section"
    if re.match(r"^\s*[0-9]+\s*[·.．、]", text):
        return "explanation", "concept"
    if text.startswith("知识点"):
        return "explanation", "knowledge"
    if re.match(r"^(应试拓展注意|疑难突破提高|全章高难问题解决|高频考点|规律总结|方法总结)", text):
        return "summary", "summary"
    if re.match(r"^[《【〖]?\s*例(题)?\s*[0-9（(：:．.、]", text):
        return "example", "example"
    if re.match(r"^[《【〖]?\s*(解析|详解)", text):
        return "solution", "solution"
    if re.match(r"^[《【〖]?\s*(答案|参考答案)", text):
        return "solution", "answer"
    if re.match(r"^(几种分散系的比较|比较表)", text):
        return "table", "table"
    if re.match(r"^(实验|制备和提纯)", text):
        return "method", "experiment"
    return None


def _bbox_union(lines: list[dict]) -> list[float]:
    boxes = [line["bbox"] for line in lines if line.get("bbox")]
    return [
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes),
    ]


def load_pages(ocr_payload: list[dict], source: dict) -> list[dict]:
    pages = []
    for page in sorted(ocr_payload, key=lambda row: row["page"]):
        pdf_page = int(page["page"])
        if not (source["pdf_page_start"] <= pdf_page <= source["pdf_page_end"]):
            continue
        width, height = int(page["width"]), int(page["height"])
        lines = []
        for index, raw in enumerate(page.get("lines") or []):
            meta = inspect_line(raw, width, height)
            if should_skip(meta):
                continue
            lines.append(
                {
                    "line_id": f"p{pdf_page:02d}-l{index:03d}",
                    "page": pdf_page,
                    "text": meta["text"],
                    "bbox": meta["bbox"],
                    "source_document_id": source["source_document_id"],
                }
            )
        pages.append(
            {
                "pdf_page": pdf_page,
                "printed_page": source["printed_page_start"] + pdf_page - source["pdf_page_start"],
                "width": width,
                "height": height,
                "text": "\n".join(line["text"] for line in lines),
                "lines": lines,
                "source_document_id": source["source_document_id"],
            }
        )
    return pages


def build_units(pages: list[dict], source: dict) -> list[dict]:
    units: list[dict] = []
    current: dict | None = None

    def start_unit(page: dict, line: dict, material_type: str, title: str) -> dict:
        unit = {
            "unit_id": f"tmu-{source['source_document_id'][-8:]}-p{page['pdf_page']:02d}-u{len(units) + 1:03d}",
            "source_document_id": source["source_document_id"],
            "subject": source["subject"],
            "material_type": material_type,
            "title": title,
            "pdf_page_start": page["pdf_page"],
            "pdf_page_end": page["pdf_page"],
            "printed_page_start": page["printed_page"],
            "printed_page_end": page["printed_page"],
            "text": "",
            "line_refs": [],
            "bbox": line["bbox"],
            "text_origin": "ocr:windows_media_ocr",
            "derived": True,
        }
        units.append(unit)
        return unit

    for page in pages:
        for line in page["lines"]:
            heading = _heading(line["text"])
            if heading:
                material_type, title = heading
                current = start_unit(page, line, material_type, line["text"][:80])
            elif current is None:
                current = start_unit(page, line, "explanation", "章节导语")
            assert current is not None
            if line["line_id"] not in {ref["line_id"] for ref in current["line_refs"]}:
                current["line_refs"].append(
                    {"line_id": line["line_id"], "page": page["pdf_page"], "bbox": line["bbox"]}
                )
                current["text"] = (current["text"] + "\n" + line["text"]).strip()
                current["pdf_page_end"] = page["pdf_page"]
                current["printed_page_end"] = page["printed_page"]
                current["bbox"] = _bbox_union(
                    [
                        {"bbox": ref["bbox"]}
                        for ref in current["line_refs"]
                    ]
                )

    # The comparison table lives on page 10. Do not promote an arbitrary unit
    # that merely mentions the table on another page.
    for unit in units:
        if unit["pdf_page_start"] == 10 and "几种分散系的比较" in unit["text"][:120]:
            unit["material_type"] = "table"
            unit["title"] = "几种分散系的比较"

    # Pull the page-7 classification diagram into an explicit image unit.
    diagram_lines = [
        line
        for page in pages
        if page["pdf_page"] == 7
        for line in page["lines"]
        if 15 <= int(line["line_id"].split("-l")[1]) <= 26
    ]
    if diagram_lines:
        image_unit = {
            "unit_id": f"tmu-{source['source_document_id'][-8:]}-p07-img",
            "source_document_id": source["source_document_id"],
            "subject": source["subject"],
            "material_type": "image",
            "title": "氧化物分类树状图",
            "pdf_page_start": 7,
            "pdf_page_end": 7,
            "printed_page_start": source["printed_page_start"],
            "printed_page_end": source["printed_page_start"],
            "text": "\n".join(line["text"] for line in diagram_lines),
            "line_refs": [
                {"line_id": line["line_id"], "page": 7, "bbox": line["bbox"]} for line in diagram_lines
            ],
            "bbox": _bbox_union(diagram_lines),
            "text_origin": "ocr:windows_media_ocr",
            "derived": True,
        }
        diagram_ids = {line["line_id"] for line in diagram_lines}
        for unit in units:
            before = len(unit["line_refs"])
            unit["line_refs"] = [ref for ref in unit["line_refs"] if ref["line_id"] not in diagram_ids]
            if len(unit["line_refs"]) != before:
                kept = {ref["line_id"] for ref in unit["line_refs"]}
                texts = [
                    line["text"]
                    for page in pages
                    for line in page["lines"]
                    if line["line_id"] in kept
                ]
                unit["text"] = "\n".join(texts)
                if unit["line_refs"]:
                    unit["bbox"] = _bbox_union([{"bbox": ref["bbox"]} for ref in unit["line_refs"]])
        units = [unit for unit in units if unit["line_refs"]]
        units.append(image_unit)

    # Link solution units to the nearest preceding example.
    last_example = None
    for unit in units:
        if unit["material_type"] == "example":
            last_example = unit
        elif unit["material_type"] == "solution" and last_example is not None:
            unit["example_unit_id"] = last_example["unit_id"]
            last_example.setdefault("solution_unit_ids", []).append(unit["unit_id"])

    units.sort(key=lambda row: (row["pdf_page_start"], row["unit_id"]))
    return units


def page_lines(unit: dict, pages: list[dict]) -> list[dict]:
    refs = {ref["line_id"] for ref in unit["line_refs"]}
    return [
        line
        for page in pages
        for line in page["lines"]
        if line["line_id"] in refs
    ]


def unit_hash(unit: dict) -> str:
    return sha256_text(
        unit["source_document_id"]
        + unit["unit_id"]
        + unit["material_type"]
        + unit["text"]
    )


def find_candidates(unit_text: str, nodes: dict[str, dict], subject: str, limit: int = 6) -> list[dict]:
    compact = clean_ocr_text(unit_text)
    scored = []
    for node_id, node in nodes.items():
        if node.get("subject") != subject:
            continue
        names = [node.get("canonical_name") or ""] + list(node.get("aliases") or [])
        score = 0
        for name in names:
            key = clean_ocr_text(name)
            if len(key) >= 2 and key in compact:
                score += len(key)
        if score:
            scored.append((score, node_id, node))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [
        {
            "node_id": node_id,
            "canonical_name": node.get("canonical_name"),
            "node_type": node.get("node_type"),
            "definition": (node.get("definition") or "")[:300],
            "scope": (node.get("scope") or "")[:200],
            "score": score,
        }
        for score, node_id, node in scored[:limit]
    ]
