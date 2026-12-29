import os, re, sys
from pathlib import Path
ROOT = Path(r"D:\Project\AITutors")
sys.path.insert(0, str(ROOT / "Knowledge Intelligence" / "Retrieval"))
u = os.environ["QCORE_DATABASE_URL"]
m = re.match(r"(postgresql(?:\+psycopg2)?://)([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
os.environ["LEARNING_MATERIAL_DB_URL"] = f"{m.group(1)}{m.group(2)}:{m.group(3)}@{m.group(4)}:{m.group(5)}/qcore_dev_test".replace("postgresql+psycopg2://", "postgresql://")
import psycopg2
con = psycopg2.connect(os.environ["LEARNING_MATERIAL_DB_URL"]); cur = con.cursor()
cur.execute("select subject, count(*) from learning_materials.material group by subject order by 1")
print("counts", cur.fetchall())
cur.execute("select material_id, title, subject, page_count, processing_status from learning_materials.material where subject in ('化学','物理','生物') order by subject, title")
for r in cur.fetchall(): print(r)
