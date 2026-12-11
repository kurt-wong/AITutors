# -*- coding: utf-8 -*-
"""Directed MiMo-V2.6-FLASH adjudication of the 58 identity conflicts."""
from __future__ import annotations

import csv, json, os, re, sys, time, urllib.request
from collections import defaultdict
from pathlib import Path

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "docs" / "reports" / "qcore_exact_question_identity_reconciliation_01"
CUR = ROOT / "docs" / "reports" / "qcore_full_historical_identity_recognition_completion_01"
sys.path.insert(0, str(ROOT / "Question Core"))
from question_core.contracts.v1 import QuestionContent, TextBlock, MathBlock, ChemicalBlock

# load MIMO connection from profile; never print key
cfg = json.loads((ROOT / "DeepTutor" / "data" / "user" / "settings" / "model_catalog.json").read_text(encoding="utf-8"))
conn = next(c for c in cfg["connections"] if "mimo" in (c.get("provider", "") + c.get("name", "")).lower())
base = (conn.get("base_url") or "https://api.xiaomimimo.com/v1").rstrip("/")
key = conn["api_key"]
model = "mimo-v2.6-flash"

conflict_rows = [r for r in csv.DictReader((OUT / "identity_conflict_resolutions.csv").open(encoding="utf-8-sig"))]
qids = [r["question_id"] for r in conflict_rows]
relations = [json.loads(l) for l in (CUR / "identity_candidate_relations.jsonl").open(encoding="utf-8") if l.strip()]
parent = {q: q for q in qids}

def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

def union(a, b):
    if a in parent and b in parent:
        ra, rb = find(a), find(b)
        if ra != rb: parent[rb] = ra

for r in relations:
    a, b = r.get("question_a_id"), r.get("question_b_id")
    if a in parent and b in parent:
        union(a, b)
components = defaultdict(list)
for q in qids: components[find(q)].append(q)

con = psycopg2.connect(os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://"))
con.set_session(readonly=True)
cur = con.cursor()
cur.execute("""
select distinct on (question_id) question_id::text, payload
from qcore_revisions where question_id = ANY(%s::uuid[])
order by question_id, revision_number desc
""", (qids,))
texts = {}
for q, payload in cur.fetchall():
    try:
        ct = QuestionContent.model_validate(payload["content"])
        parts = []
        for body in ct.bodies:
            for b in body.stem_blocks:
                if isinstance(b, TextBlock): parts.append(b.text or "")
                elif isinstance(b, MathBlock): parts.append(b.latex or "")
                elif isinstance(b, ChemicalBlock): parts.append(b.formula or "")
            for o in body.options:
                for b in o.blocks:
                    if isinstance(b, TextBlock): parts.append(f"{o.label}:{b.text or ''}")
        texts[q] = re.sub(r"\s+", " ", "".join(parts))[:2500]
    except Exception:
        texts[q] = ""
cur.close(); con.close()

raw_dir = OUT / "mimo_raw"; raw_dir.mkdir(exist_ok=True)
resolutions = []
for idx, qs in enumerate(sorted(components.values(), key=lambda x: sorted(x)[0]), 1):
    questions = [{"question_id": q, "group_id": next((r["existing_group_ids"] for r in conflict_rows if r["question_id"] == q), ""), "content": texts.get(q, "")} for q in sorted(qs)]
    prompt = (
        "You are the independent identity adjudicator. Decide whether these QCore Questions are one logical question, "
        "similar variants, distinct, unresolved, or conflicting. Do not assume equal fingerprints mean equal visual content. "
        "Return ONLY JSON: {\"decision\":\"SAME_QUESTION|SIMILAR_VARIANT|DISTINCT_QUESTION|IDENTITY_UNRESOLVED|IDENTITY_CONFLICT\","
        "\"confidence\":0..1,\"reason\":\"...\"}.\n\n"
        + json.dumps(questions, ensure_ascii=False)
    )
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": 500}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(base + "/chat/completions", data=body, headers={"Content-Type": "application/json", "Authorization": "Bearer " + key}, method="POST")
    raw = ""
    decision = {"decision": "IDENTITY_UNRESOLVED", "confidence": 0, "reason": "model call failed"}
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                raw = resp.read().decode("utf-8")
            parsed = json.loads(raw)
            content = parsed["choices"][0]["message"].get("content") or ""
            m = re.search(r"\{.*\}", content, re.S)
            decision = json.loads(m.group(0)) if m else {"decision": "IDENTITY_UNRESOLVED", "confidence": 0, "reason": content}
            break
        except Exception as exc:
            if attempt == 2:
                decision = {"decision": "IDENTITY_UNRESOLVED", "confidence": 0, "reason": f"model call failed: {type(exc).__name__}"}
            time.sleep(1 + attempt * 2)
    (raw_dir / f"component_{idx:02d}.json").write_text(raw or json.dumps(decision), encoding="utf-8")
    resolutions.append({
        "component_id": f"conflict_component_{idx:02d}",
        "question_ids": "|".join(sorted(qs)),
        "decision": decision.get("decision", "IDENTITY_UNRESOLVED"),
        "confidence": decision.get("confidence", 0),
        "reason": decision.get("reason", ""),
        "raw_response_file": f"mimo_raw/component_{idx:02d}.json",
        "review_status": "LLM_ADJUDICATED",
    })

with (OUT / "identity_conflict_resolutions_mimo.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(resolutions[0].keys()))
    w.writeheader(); w.writerows(resolutions)
print(json.dumps({"components": len(resolutions), "decisions": __import__("collections").Counter(r["decision"] for r in resolutions)}, ensure_ascii=False))
