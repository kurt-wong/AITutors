# -*- coding: utf-8 -*-
"""Clear DeepTutor test learning data while preserving fixed content stores.

Preserved: QCore PostgreSQL, Learning Material Library, paper_sheets,
worksheets, knowledge_bases, library.db.
Cleared: chat sessions/turns/messages, learning evidence/attempts/errors,
mastery events, usage calls, test upload photos.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

DATA = Path(r"D:\Project\AITutors\DeepTutor\data")
CHAT = DATA / "user" / "chat_history.db"
USAGE = DATA / "user" / "usage.sqlite3"
MASTERY = DATA / "user" / "workspace" / "learning" / "mastery" / "mastery.sqlite3"

KEEP_TABLES = {"sqlite_sequence"}


def clear_db(path: Path) -> dict[str, int]:
    con = sqlite3.connect(str(path))
    con.execute("PRAGMA foreign_keys=OFF")
    cur = con.cursor()
    tables = [r[0] for r in cur.execute(
        "select name from sqlite_master where type='table' order by name")]
    counts = {}
    with con:
        for t in tables:
            if t in KEEP_TABLES:
                continue
            n = cur.execute(f'select count(*) from "{t}"').fetchone()[0]
            counts[t] = n
            cur.execute(f'delete from "{t}"')
        if "sqlite_sequence" in tables:
            cur.execute("delete from sqlite_sequence where name not in ('sqlite_sequence')")
    con.commit()
    con.execute("VACUUM")
    con.close()
    return counts


def main() -> None:
    print("chat", clear_db(CHAT))
    print("usage", clear_db(USAGE))
    print("mastery", clear_db(MASTERY))

    removed = 0
    for d in (DATA / "answer_photos", DATA / "photo_unknown"):
        if d.is_dir():
            for p in d.rglob("*"):
                if p.is_file():
                    p.unlink()
                    removed += 1
    print("removed_test_photos", removed)

    idx = DATA / "user" / "workspace" / "notebook" / "notebooks_index.json"
    if idx.is_file():
        idx.write_text('{\n  "notebooks": []\n}\n', encoding="utf-8")
        print("notebook_index_cleared")


if __name__ == "__main__":
    main()
