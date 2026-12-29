# -*- coding: utf-8 -*-
"""Submit the cleanup report to MiMo for independent read-only review."""
from __future__ import annotations
import json, os, re
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors")
CFG = ROOT / "Preprocessing" / "data" / ".llm_config"
REPORT = ROOT / "docs" / "architecture" / "AITUTORS-REPOSITORY-CODE-AUDIT-AND-ARTIFACT-CLEANUP-01.md"
OUT = ROOT / "docs" / "architecture" / "AITUTORS-REPOSITORY-CODE-AUDIT-AND-ARTIFACT-CLEANUP-01-MIMO-REVIEW.md"


def config():
    vals = {}
    for line in CFG.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            vals.setdefault(k.strip(), v.strip())
    return vals


def main():
    import requests
    cfg = config()
    key = cfg.get("api_key", "")
    if not key:
        raise SystemExit("MiMo key unavailable")
    base = cfg.get("base_url", "https://api.xiaomimimo.com/v1").rstrip("/")
    report = REPORT.read_text(encoding="utf-8")
    prompt = (
        "你是 MiMo，独立只读复核员。请复核以下仓库清理报告，重点检查："
        "是否删除了唯一证据/现役依赖、是否错把 tracked 代码当垃圾、RAG 恢复副本是否足够、"
        "QCore/LML/学习数据是否被改动、Git 是否未提交、报告数字是否自洽。"
        "只读复核，不要提出执行写操作。最后必须给出 ACCEPTED / "
        "ACCEPTED WITH DOCUMENTED LIMITATIONS / REJECTED，并列出最多 8 条 findings。\n\n"
        + report
    )
    r = requests.post(
        base + "/chat/completions",
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        json={"model": "mimo-v2.6-flash", "messages": [{"role": "user", "content": prompt}],
              "temperature": 0, "max_tokens": 8000},
        timeout=240,
    )
    r.raise_for_status()
    message = r.json()["choices"][0]["message"]
    text = message.get("content") or message.get("reasoning_content") or json.dumps(message, ensure_ascii=False)
    OUT.write_text("# MiMo Independent Read-Only Review\n\n" + text + "\n", encoding="utf-8")
    print(json.dumps({"saved": str(OUT), "chars": len(text), "status": "ok"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
