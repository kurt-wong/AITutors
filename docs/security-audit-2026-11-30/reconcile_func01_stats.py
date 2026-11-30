# -*- coding: utf-8 -*-
"""Reproduce the two FUNC-01 verbatim-rate numbers with explicit definitions.

A (code-defect universe): v0.1_chapter, seven non-rebuilt subjects,
  contents with content_origin == source_transcription;
  numerator = body is verbatim on the *declared* page (whitespace-normalized).
B (accepted-asset universe): v0.1_usable, same seven subjects,
  all formal contents; numerator = origin_verified == verbatim_on_page.
"""
import json
import re
from pathlib import Path

KF = Path(r"D:\Project\AITutors\Preprocessing\knowledge_foundation")
SUBJECTS = {"chemistry": "化学", "history": "历史", "geography": "地理", "politics": "政治",
            "biology": "生物", "english": "英语", "chinese": "语文"}
WS = re.compile(r"[\s\u3000]+")


def nk(s):
    return WS.sub("", s or "")


def pages(subject):
    out, cur = {}, None
    text = (KF / "01_ocr" / subject / "merged.md").read_text(encoding="utf-8")
    for line in text.splitlines():
        m = re.match(r"<!-- page (\d+) -->", line.strip())
        if m:
            cur = int(m.group(1)); out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def main():
    a_total = a_verbatim = 0
    b_total = b_verbatim = 0
    per_subject = {}
    for folder, cn in SUBJECTS.items():
        ps = {k: nk(v) for k, v in pages(cn).items()}
        a_t = a_v = b_t = b_v = 0
        for line in (KF / "v0.1_chapter" / "subjects" / folder / "knowledge_contents.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            c = json.loads(line)
            if c.get("content_origin") != "source_transcription":
                continue
            a_t += 1
            page = next((r.get("page") for r in c.get("source_refs") or [] if r.get("page")), None)
            if page and nk(c.get("body")) in ps.get(page, ""):
                a_v += 1
        for line in (KF / "v0.1_usable" / "knowledge_contents" / f"{folder}.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            c = json.loads(line)
            b_t += 1
            if c.get("origin_verified") == "verbatim_on_page":
                b_v += 1
        per_subject[cn] = {"chapter_transcription": a_t, "chapter_verbatim": a_v,
                           "usable_contents": b_t, "usable_verbatim": b_v}
        a_total += a_t; a_verbatim += a_v; b_total += b_t; b_verbatim += b_v
    result = {
        "definition_A": "v0.1_chapter; origin=source_transcription; body verbatim on declared page",
        "definition_B": "v0.1_usable; all formal contents; origin_verified=verbatim_on_page",
        "A": {"total": a_total, "verbatim": a_verbatim, "rate_pct": round(100 * a_verbatim / a_total, 2)},
        "B": {"total": b_total, "verbatim": b_verbatim, "rate_pct": round(100 * b_verbatim / b_total, 2)},
        "mixed_B_numerator_over_A_denominator_pct": round(100 * b_verbatim / a_total, 2),
        "per_subject": per_subject,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    (Path(__file__).with_name("func01_stats.json")).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
