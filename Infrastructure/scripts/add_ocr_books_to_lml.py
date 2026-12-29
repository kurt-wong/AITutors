# -*- coding: utf-8 -*-
"""OCR-ingest the remaining curated chemistry/physics/biology books."""
from __future__ import annotations
import os, subprocess, sys
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors")
SRC = ROOT / "Knowledge Intelligence" / "tests" / "教辅书"
SCRIPT = ROOT / "Knowledge Intelligence" / "Retrieval" / "subject_coverage_quality_01" / "ocr_gap_book.py"
LOG = ROOT / "Knowledge Intelligence" / "runs" / "_ocr_gap" / "jojo_necessary_books.log"
BOOKS = [
    ("化学", "2025解题觉醒林子杰化学（名师大招册）.pdf", "2025解题觉醒林子杰化学（名师大招册）"),
    ("化学", "2026《试题调研•高考超重点2》化学-化学反应原理析图攻略.pdf", "2026试题调研 高考超重点2 化学 化学反应原理析图攻略"),
    ("化学", "2026化学试题调研第3辑《高考超重点3》.pdf", "2026化学试题调研第3辑 高考超重点3"),
    ("化学", "高中化学通关宝典：巧用化学规律解高考题.pdf", "高中化学通关宝典：巧用化学规律解高考题"),
    ("化学", "高中化学通关宝典：高中化学公式定律随身记.pdf", "高中化学通关宝典：高中化学公式定律随身记"),
    ("化学", "高中化学通关宝典：高中化学实验专题.pdf", "高中化学通关宝典：高中化学实验专题"),
    ("物理", "2025解题觉醒北大学长跳跳物理（大招解析册）.pdf", "2025解题觉醒北大学长跳跳物理（大招解析册）"),
    ("物理", "2026《试题调研•高考超重点2》物理-动量和能量难点拆解16讲.pdf", "2026试题调研 高考超重点2 物理 动量和能量难点拆解16讲"),
    ("物理", "高中物理通关宝典：巧用物理模型解高考题.pdf", "高中物理通关宝典：巧用物理模型解高考题"),
    ("物理", "高中物理通关宝典：高中物理实验专题汇总.pdf", "高中物理通关宝典：高中物理实验专题汇总"),
    ("生物", "2026《试题调研•高考超重点2》生物-遗传与基因工程高分技法.pdf", "2026试题调研 高考超重点2 生物 遗传与基因工程高分技法"),
]

LOG.parent.mkdir(parents=True, exist_ok=True)


def main():
    env = os.environ.copy()
    env["QCORE_DATABASE_URL"] = os.environ.get("QCORE_DATABASE_URL") or __import__("subprocess").check_output(
        ["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('QCORE_DATABASE_URL','User')"], text=True).strip()
    if not env.get("OCR_API_TOKEN"):
        env["OCR_API_TOKEN"] = __import__("subprocess").check_output(
            ["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')"], text=True).strip()
    env["PYTHONIOENCODING"] = "utf-8"
    for i, (subject, filename, title) in enumerate(BOOKS, 1):
        pdf = SRC / filename
        if not pdf.exists():
            print({"missing": filename}, flush=True); continue
        with LOG.open("a", encoding="utf-8") as log:
            log.write(f"[{i}/{len(BOOKS)}] START {subject} {title}\n")
        r = subprocess.run([sys.executable, str(SCRIPT), subject, str(pdf), title],
                           env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = ((r.stdout or "")[-600:] + (r.stderr or "")[-600:]).replace("\n", " | ")
        with LOG.open("a", encoding="utf-8") as log:
            log.write(f"[{i}/{len(BOOKS)}] rc={r.returncode} {subject} {title} :: {out}\n")
        print({"i": i, "subject": subject, "title": title, "rc": r.returncode,
               "tail": out[-300:]}, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
