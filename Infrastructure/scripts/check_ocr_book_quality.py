import os, re, psycopg2
u = os.environ["QCORE_DATABASE_URL"]
m = re.match(r"(postgresql(?:\+psycopg2)?://)([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
d = f"{m.group(1)}{m.group(2)}:{m.group(3)}@{m.group(4)}:{m.group(5)}/qcore_dev_test".replace("postgresql+psycopg2://", "postgresql://")
c = psycopg2.connect(d); cur = c.cursor()
for title in ["高中生物通关宝典：高中生物实验专题", "高中化学通关宝典：高中化学方程式总结"]:
    cur.execute("""select u.quality_status, u.eligible, count(*) from learning_materials.material m join learning_materials.material_unit u on u.material_id=m.material_id where m.title=%s group by 1,2 order by 3 desc""", (title,))
    print(title, cur.fetchall())
