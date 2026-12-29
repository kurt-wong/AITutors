# -*- coding: utf-8 -*-
"""Add the remaining large scanned books using size-bounded OCR chunks."""
from __future__ import annotations
import os, subprocess, sys
from pathlib import Path
ROOT = Path(r"D:\Project\AITutors")
SRC = ROOT / "Knowledge Intelligence" / "tests" / "教辅书"
SCRIPT = ROOT / "Infrastructure" / "scripts" / "ocr_split_book.py"
LOG = ROOT / "Knowledge Intelligence" / "runs" / "_ocr_gap" / "jojo_split_books.log"
BOOKS = [
    ("物理", "2026《试题调研•高考超重点2》物理-动量和能量难点拆解16讲.pdf", "2026试题调研 高考超重点2 物理 动量和能量难点拆解16讲"),
    ("生物", "2026《试题调研•高考超重点2》生物-遗传与基因工程高分技法.pdf", "2026试题调研 高考超重点2 生物 遗传与基因工程高分技法"),
    ("物理", "2025解题觉醒北大学长跳跳物理（大招解析册）.pdf", "2025解题觉醒北大学长跳跳物理（大招解析册）"),
]
LOG.parent.mkdir(parents=True, exist_ok=True)
def main():
    env = os.environ.copy()
    env["QCORE_DATABASE_URL"] = os.environ.get("QCORE_DATABASE_URL") or subprocess.check_output(
        ["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('QCORE_DATABASE_URL','User')"], text=True).strip()
    env["OCR_API_TOKEN"] = os.environ.get("OCR_API_TOKEN") or subprocess.check_output(
        ["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')"], text=True).strip()
    env["PYTHONIOENCODING"] = "utf-8"
    for i, (subject, filename, title) in enumerate(BOOKS, 1):
        pdf = SRC / filename
        if not pdf.exists(): print({"missing": filename}, flush=True); continue
        with LOG.open("a", encoding="utf-8") as log: log.write(f"[{i}/{len(BOOKS)}] START {subject} {title}\n")
        r = subprocess.run([sys.executable, str(SCRIPT), subject, str(pdf), title], env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = ((r.stdout or "")[-1200:] + (r.stderr or "")[-600:]).replace("\n", " | ")
        with LOG.open("a", encoding="utf-8") as log: log.write(f"[{i}/{len(BOOKS)}] rc={r.returncode} :: {out}\n")
        print({"i": i, "subject": subject, "title": title, "rc": r.returncode, "tail": out[-300:]}, flush=True)
    return 0
if __name__ == "__main__": raise SystemExit(main())
