"""Subject coverage browser check: nine representative student questions."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(r"D:\Project\AITutors\DeepTutor\runs\_p5_e2e")))

from cdp_eval import evaluate, navigate  # noqa: E402
from p5_chat import ask  # noqa: E402

URL = "http://127.0.0.1:3000/student/chat"
OUT = HERE / "browser_e2e_results.json"
CASES = [
    ("数学", "如何判断函数的单调性？"),
    ("物理", "牛顿第二定律的表达式和适用条件是什么？"),
    ("化学", "氧化还原反应的本质是什么？"),
    ("生物", "光合作用的光反应和暗反应是什么？"),
    ("英语", "定语从句的关系代词怎么用？"),
    ("语文", "文言虚词“之”的用法有哪些？"),
    ("政治", "我国人民代表大会制度的基本内容是什么？"),
    ("历史", "辛亥革命的历史意义是什么？"),
    ("地理", "洋流对气候有什么影响？"),
]


def body() -> str:
    return evaluate("document.body.innerText") or ""


def wait_answer(baseline: int, timeout: int = 180):
    t0, last, stable = time.time(), body(), 0
    while time.time() - t0 < timeout:
        time.sleep(3)
        now = body()
        if "Tab 补全" in now and len(now) > baseline + 80:
            return True, "tab"
        stable = stable + 1 if now == last else 0
        last = now
        if stable >= 6:
            return True, "stable"
    return False, "timeout"


def classify(text: str, subject: str) -> str:
    if "相关拓展" in text and "来源：" not in text:
        return "EXPANSION_ONLY"
    if "来源：" in text:
        return "ANSWER_SUPPORTED"
    if "AI 生成" in text or "AI Generated" in text:
        return "NO_TRUSTED_EVIDENCE"
    return "PARTIAL"


def main() -> int:
    rows = []
    for subject, q in CASES:
        navigate(URL)
        time.sleep(7)
        for _ in range(15):
            if evaluate("!!document.querySelector('textarea')") is True:
                break
            time.sleep(1)
        baseline = len(body())
        send = ask(q)
        ok, why = (False, "send_failed")
        if send == "sent":
            ok, why = wait_answer(baseline)
        time.sleep(2)
        text = body()
        page = HERE / f"page_{subject}.txt"
        page.write_text(text, encoding="utf-8")
        rec = {"subject": subject, "query": q, "send": send, "ok": ok,
               "completion": why,
               "footer": "来源：" in text, "expansion": "相关拓展" in text,
               "ai_disclosure": ("AI 生成" in text or "AI Generated" in text),
               "result": classify(text, subject),
               "page_text": str(page),
               "answer_tail": text[-600:]}
        rows.append(rec)
        print(json.dumps({"subject": subject, "ok": ok, "footer": rec["footer"],
                          "expansion": rec["expansion"], "result": rec["result"]},
                         ensure_ascii=True))
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
