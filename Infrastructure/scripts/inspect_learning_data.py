# -*- coding: utf-8 -*-
"""Read-only inventory of DeepTutor learning-data stores."""
from __future__ import annotations

import sqlite3
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors\DeepTutor\data")


def inspect(path: Path) -> None:
    print(f"\n== {path} ({path.stat().st_size} bytes) ==")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    cur = con.cursor()
    tables = [r[0] for r in cur.execute(
        "select name from sqlite_master where type='table' order by name")]
    print("tables:", tables)
    for t in tables:
        try:
            n = cur.execute(f'select count(*) from "{t}"').fetchone()[0]
        except Exception as exc:
            print(f"  {t}: count error {exc}")
            continue
        cols = [r[1] for r in cur.execute(f'pragma table_info("{t}")')]
        print(f"  {t}: {n} rows; cols={cols[:12]}")
    con.close()


for name in ("user/chat_history.db", "user/usage.sqlite3",
             "user/workspace/learning/mastery/mastery.sqlite3",
             "user/workspace/library/library.db"):
    p = ROOT / name
    if p.is_file():
        inspect(p)
