"""Full catalog of Knowledge Intelligence/tests/教辅书 (PDF + DOCX, 9 subjects).

Read-only: hashes files, reads PDF text layer, matches DB materials by hash/title.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.parse
from pathlib import Path

import psycopg2
import pymupdf
from docx import Document

ROOT = Path(r"D:\Project\AITutors")
SRC = ROOT / "Knowledge Intelligence" / "tests" / "教辅书"
OUT = ROOT / "Knowledge Intelligence" / "Retrieval" / "subject_coverage_quality_01" / "inventory"
SUBJECTS = ["数学", "物理", "化学", "生物", "英语", "语文", "政治", "历史", "地理"]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


KEYWORDS = {
    "语文": ["语文", "文言", "古诗", "诗歌", "作文", "阅读", "语用", "病句", "必修", "选择性必修",
             "默写", "散文", "小说", "信息类文本", "论述", "实用类", "修辞", "字音", "字形", "成语",
             "拼音", "错别字", "标点", "文学常识", "书法", "句子衔接", "仿写", "综合练习",
             "语言文字", "文学类文本", "古代文化"],
    "英语": ["英语", "语法", "词汇", "短语", "时态", "从句", "语态", "定语", "写作模板", "冠词", "褚"],
    "数学": ["数学", "函数", "几何", "概率", "数列", "导数", "向量", "不等式"],
    "物理": ["物理", "力学", "电磁", "光学", "热学"],
    "化学": ["化学", "元素", "反应", "有机", "实验"],
    "生物": ["生物", "细胞", "遗传", "生态"],
    "政治": ["政治", "哲学", "经济", "法治", "文化"],
    "历史": ["历史", "史"],
    "地理": ["地理", "地图", "气候", "洋流", "地学"],
}


def guess_subject(name: str) -> str:
    if re.match(r"第\d+节", name):
        return "语文"  # 语文语用分节练习/答案
    for s in SUBJECTS:
        if s in name:
            return s
    for s, kws in KEYWORDS.items():
        if any(k in name for k in kws):
            return s
    return "UNKNOWN"


def series(name: str) -> str:
    for key in ("通关宝典", "试题调研", "必刷题", "知识清单", "褚老师", "必背", "文言",
                "五三", "教材", "真题", "一轮", "二轮"):
        if key in name:
            return key
    return "其他"


def db_rows() -> dict:
    u = os.environ["QCORE_DATABASE_URL"]
    m = re.match(r"postgresql(?:\+psycopg2)?://([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    c = psycopg2.connect(host=m.group(3), port=int(m.group(4)), user=m.group(1),
                         password=urllib.parse.unquote(m.group(2)), dbname="qcore_dev_test")
    cur = c.cursor()
    cur.execute("""
        select m.material_id,m.title,m.subject,m.page_count,m.file_hash,
          (select count(*) from learning_materials.material_unit u where u.material_id=m.material_id),
          (select count(*) from learning_materials.material_unit u where u.material_id=m.material_id and u.eligible),
          (select count(*) from learning_materials.material_unit u where u.material_id=m.material_id and u.quality_status in ('accepted','ocr_auto_accepted','ocr_human_verified')),
          (select string_agg(distinct o.run_id || ':' || coalesce(o.engine,''), ', ') from learning_materials.material_ocr_run o where o.material_id=m.material_id)
        from learning_materials.material m""")
    by_hash, by_title = {}, {}
    for r in cur.fetchall():
        row = {"material_id": r[0], "title": r[1], "subject": r[2], "page_count": r[3],
               "units": r[5], "eligible": r[6], "trusted": r[7], "ocr_runs": r[8]}
        by_hash[r[4]] = row
        by_title[re.sub(r"\s+", "", r[1] or "")] = row
    cur.close(); c.close()
    return {"hash": by_hash, "title": by_title}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    db = db_rows()
    docx_map = {}
    mp = OUT / "docx_source_map.json"
    if mp.exists():
        for r in json.loads(mp.read_text(encoding="utf-8")):
            docx_map[str(Path(r["source_docx"]).resolve())] = r["title"]
    files = sorted([p for p in SRC.iterdir() if p.suffix.lower() in (".pdf", ".docx")])
    rows = []
    for p in files:
        ext = p.suffix.lower()
        rec = {"name": p.name, "path": str(p), "ext": ext, "bytes": p.stat().st_size,
               "subject": guess_subject(p.name), "series": series(p.name)}
        if ext == ".pdf":
            try:
                d = pymupdf.open(p)
                rec["pages"] = d.page_count
                chars = sum(len(d[i].get_text() or "") for i in range(min(3, d.page_count)))
                rec["text_layer_chars_3p"] = chars
                rec["text_layer"] = "TEXT" if chars > 40 else "SCANNED"
                rec["page_text_sample"] = (d[0].get_text() or "")[:60]
                d.close()
            except Exception as exc:  # noqa: BLE001
                rec["pages"] = None; rec["text_layer"] = "ERROR"; rec["error"] = str(exc)[:120]
        else:
            try:
                doc = Document(p)
                paras = [x.text for x in doc.paragraphs if x.text.strip()]
                rec["paragraphs"] = len(paras)
                rec["chars"] = sum(len(x) for x in paras)
                rec["tables"] = len(doc.tables)
                rec["text_layer"] = "DOCX_TEXT"
            except Exception as exc:  # noqa: BLE001
                rec["text_layer"] = "ERROR"; rec["error"] = str(exc)[:120]
        try:
            rec["sha256"] = sha256(p)
        except Exception:
            rec["sha256"] = None
        hit = db["hash"].get(rec["sha256"]) if rec["sha256"] else None
        match_kind = "HASH"
        if hit is None:
            key = re.sub(r"\s+", "", p.stem)
            hit = db["title"].get(key)
            match_kind = "TITLE" if hit else None
        if hit is None:
            title = docx_map.get(str(p.resolve()))
            if title and title in db["title"]:
                hit = db["title"][title]
                match_kind = "DOCX_VIA_PDF"
        if hit:
            rec.update({"db_material_id": hit["material_id"], "db_title": hit["title"],
                        "db_units": hit["units"], "db_eligible": hit["eligible"],
                        "db_trusted": hit["trusted"], "db_ocr": hit["ocr_runs"],
                        "match": match_kind, "imported": True})
            if not rec.get("subject") or rec["subject"] == "UNKNOWN":
                rec["subject"] = hit["subject"]
        else:
            rec["imported"] = False; rec["match"] = None
        rows.append(rec)
    (OUT / "full_auxiliary_catalog.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    by_subj: dict[str, dict] = {}
    for r in rows:
        s = by_subj.setdefault(r["subject"], {"files": 0, "imported": 0, "eligible": 0,
                                              "scanned": 0, "docx": 0, "pdf": 0})
        s["files"] += 1
        s["imported"] += 1 if r.get("imported") else 0
        s["eligible"] += r.get("db_eligible") or 0
        s["scanned"] += 1 if r.get("text_layer") == "SCANNED" else 0
        s["docx" if r["ext"] == ".docx" else "pdf"] += 1
    (OUT / "full_auxiliary_summary.json").write_text(
        json.dumps(by_subj, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"files": len(rows),
                      "pdf": sum(1 for r in rows if r["ext"] == ".pdf"),
                      "docx": sum(1 for r in rows if r["ext"] == ".docx"),
                      "imported": sum(1 for r in rows if r.get("imported")),
                      "scanned": sum(1 for r in rows if r.get("text_layer") == "SCANNED"),
                      "by_subject": by_subj}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
