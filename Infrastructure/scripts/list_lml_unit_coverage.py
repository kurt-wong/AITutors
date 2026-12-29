import os, re, sys, psycopg2
u = os.environ["QCORE_DATABASE_URL"]
m = re.match(r"(postgresql(?:\+psycopg2)?://)([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
d = f"{m.group(1)}{m.group(2)}:{m.group(3)}@{m.group(4)}:{m.group(5)}/qcore_dev_test".replace("postgresql+psycopg2://", "postgresql://")
c = psycopg2.connect(d); cur = c.cursor()
cur.execute("""
select m.title, m.page_count, count(u.unit_id), sum(case when u.eligible then 1 else 0 end)
from learning_materials.material m
left join learning_materials.material_unit u on u.material_id=m.material_id
where m.subject in ('化学','物理','生物')
group by m.material_id, m.title, m.page_count
order by m.subject, m.title
""")
for r in cur.fetchall(): print(r)
