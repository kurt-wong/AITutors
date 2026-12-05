"""Build the real Learning Material Library asset inventory + subject coverage.

Sources: qcore_dev_test.learning_materials (DB), eligible unit texts (corpus.json),
and the local PDF directory (filesystem). No writes to production data.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.parse
from pathlib import Path

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "Knowledge Intelligence" / "Retrieval" / "subject_coverage_quality_01"
INV = OUT / "inventory"
COV = OUT / "coverage"
PDF_DIR = ROOT / "Knowledge Intelligence" / "tests" / "教辅书"
CORPUS = json.loads((ROOT / "Knowledge Intelligence" / "Retrieval" / "p6_experiments"
                     / "corpus.json").read_text(encoding="utf-8"))

TOPICS = {
    "数学": [("函数与单调性", ["单调性", "函数的单调"]),
             ("基本初等函数", ["指数函数", "对数函数", "幂函数"]),
             ("三角函数", ["三角函数", "诱导公式", "正弦", "余弦"]),
             ("数列", ["数列", "等差数列", "等比数列"]),
             ("导数", ["导数", "切线", "极值"]),
             ("不等式", ["不等式", "一元二次不等式"]),
             ("平面向量", ["向量", "数量积"]),
             ("解析几何", ["椭圆", "双曲线", "抛物线", "离心率"]),
             ("立体几何", ["立体几何", "线面", "二面角"]),
             ("概率统计", ["概率", "统计", "古典概型"]),
             ("例题与解法", ["例", "解："])],
    "物理": [("运动学", ["匀变速", "加速度", "平抛"]),
             ("牛顿定律", ["牛顿第一定律", "牛顿第二定律", "牛顿第三定律"]),
             ("功与能", ["动能定理", "机械能守恒", "功"]),
             ("动量", ["动量守恒", "冲量"]),
             ("静电场", ["电场强度", "电势", "电容器"]),
             ("恒定电流", ["欧姆定律", "电阻", "闭合电路"]),
             ("磁场", ["磁场", "安培力", "洛伦兹力"]),
             ("电磁感应", ["电磁感应", "楞次定律", "法拉第"]),
             ("振动与波", ["简谐运动", "机械波", "波长"]),
             ("光学", ["折射", "全反射", "干涉"]),
             ("热学", ["热力学", "理想气体", "内能"]),
             ("近代物理", ["光电效应", "原子核", "衰变"])],
    "化学": [("物质结构与周期律", ["元素周期律", "周期表", "原子结构"]),
             ("化学键", ["离子键", "共价键", "化学键"]),
             ("反应与能量", ["反应热", "焓变", "热化学"]),
             ("速率与平衡", ["化学反应速率", "化学平衡", "平衡移动"]),
             ("电解质溶液", ["电离", "水解", "pH"]),
             ("氧化还原", ["氧化还原", "电子转移", "化合价"]),
             ("电化学", ["原电池", "电解", "电极"]),
             ("无机物性质", ["钠", "铁", "氯", "硫", "氮"]),
             ("有机化学", ["有机", "烃", "官能团", "酯"]),
             ("化学实验", ["实验", "装置", "操作"]),
             ("化学计算", ["物质的量", "摩尔", "计算"])],
    "生物": [("分子组成", ["蛋白质", "核酸", "糖类", "脂质"]),
             ("细胞结构", ["细胞膜", "细胞器", "细胞核"]),
             ("细胞代谢", ["光合作用", "细胞呼吸", "酶"]),
             ("遗传与变异", ["基因", "DNA", "遗传定律", "变异"]),
             ("细胞生命历程", ["有丝分裂", "减数分裂", "分化", "凋亡"]),
             ("稳态与调节", ["内环境", "神经调节", "体液调节", "免疫"]),
             ("生物与环境", ["种群", "群落", "生态系统", "能量流动"]),
             ("生物进化", ["进化", "自然选择", "物种形成"]),
             ("生物技术", ["基因工程", "细胞工程", "发酵"])],
    "英语": [("词类与句子成分", ["名词", "代词", "冠词", "句子成分"]),
             ("形容词副词", ["形容词", "副词", "比较级"]),
             ("介词连词", ["介词", "连词"]),
             ("时态", ["一般现在时", "现在完成时", "过去时", "将来时"]),
             ("语态", ["被动语态", "被动"]),
             ("非谓语动词", ["非谓语", "不定式", "动名词", "分词"]),
             ("定语从句", ["定语从句", "关系代词", "关系副词"]),
             ("名词性从句", ["名词性从句", "宾语从句", "主语从句"]),
             ("状语从句", ["状语从句", "时间状语", "条件状语"]),
             ("虚拟语气", ["虚拟语气", "if 虚拟"]),
             ("主谓一致", ["主谓一致"]),
             ("倒装强调省略", ["倒装", "强调句", "省略"]),
             ("语法辨析", ["辨析", "易混"])],
    "语文": [("文言实词", ["实词", "一词多义", "通假"]),
             ("文言虚词", ["虚词", "之", "其", "而", "以"]),
             ("特殊句式", ["特殊句式", "判断句", "被动句", "倒装句"]),
             ("词类活用", ["词类活用", "活用"]),
             ("古今异义", ["古今异义"]),
             ("文言翻译", ["翻译", "文言文翻译"]),
             ("文言断句", ["断句"]),
             ("诗词意象", ["意象", "意境"]),
             ("表现手法", ["表现手法", "修辞", "借景抒情"]),
             ("思想情感", ["思想感情", "情感"]),
             ("病句辨析", ["病句", "语病"]),
             ("语句衔接排序", ["衔接", "排序", "语序"]),
             ("压缩扩展仿写", ["压缩语段", "扩展语句", "仿写"]),
             ("语言得体", ["得体", "谦敬"]),
             ("修辞", ["比喻", "拟人", "排比"])],
    "政治": [("基本经济制度", ["基本经济制度", "公有制", "分配制度"]),
             ("政治制度", ["人民代表大会", "政治制度", "民主"]),
             ("中国共产党", ["中国共产党", "党的领导"]),
             ("哲学基础", ["唯物论", "辩证法", "认识论"]),
             ("法律与法治", ["法治", "法律", "依法治国"]),
             ("文化", ["文化", "中华文化"])],
    "历史": [("先秦秦汉", ["秦朝", "郡县", "百家争鸣"]),
             ("隋唐", ["唐朝", "科举", "贞观"]),
             ("宋元明清", ["宋朝", "明朝", "清朝"]),
             ("近代史", ["鸦片战争", "辛亥革命", "五四"]),
             ("现代史", ["新中国成立", "改革开放"]),
             ("世界史", ["工业革命", "二战", "冷战"])],
    "地理": [("地球与地图", ["等高线", "经纬", "地图"]),
             ("大气", ["大气环流", "气候", "气压"]),
             ("水", ["洋流", "水循环", "河流"]),
             ("地貌", ["地貌", "板块", "地质"]),
             ("人口城市", ["人口", "城市化"]),
             ("农业工业", ["农业", "工业", "区位"]),
             ("区域", ["区域", "可持续发展"])],
}


def db():
    u = os.environ["QCORE_DATABASE_URL"]
    m = re.match(r"postgresql(?:\+psycopg2)?://([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    return psycopg2.connect(host=m.group(3), port=int(m.group(4)), user=m.group(1),
                            password=urllib.parse.unquote(m.group(2)),
                            dbname="qcore_dev_test")


def title_key(t: str) -> str:
    return re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]", "", t or "")


def find_pdf(title: str, pdfs: list[Path]) -> str | None:
    tk = title_key(title)
    for p in pdfs:
        pk = title_key(p.stem)
        if tk and (tk in pk or pk in tk):
            return str(p)
    # token overlap fallback
    toks = [t for t in re.findall(r"[\u4e00-\u9fff]{3,}", title or "")]
    for p in pdfs:
        if any(t in p.stem for t in toks):
            return str(p)
    return None


def main() -> int:
    for d in (INV, COV):
        d.mkdir(parents=True, exist_ok=True)
    c = db()
    cur = c.cursor()
    cur.execute("""
        select m.material_id,m.title,m.material_type,m.subject,m.page_count,m.file_hash,
          (select count(*) from learning_materials.material_unit u where u.material_id=m.material_id),
          (select count(*) from learning_materials.material_unit u where u.material_id=m.material_id and u.eligible),
          (select count(*) from learning_materials.material_unit u where u.material_id=m.material_id and u.quality_status in ('accepted','ocr_auto_accepted','ocr_human_verified')),
          (select count(*) from learning_materials.material_unit u where u.material_id=m.material_id and u.quality_status in ('ocr_unverified','needs_review')),
          (select count(*) from learning_materials.material_unit u where u.material_id=m.material_id and u.quality_status='ocr_rejected'),
          (select count(*) from learning_materials.material_chunk ch join learning_materials.material_unit u2 on ch.unit_id=u2.unit_id where u2.material_id=m.material_id),
          (select string_agg(distinct o.run_id || ' / ' || coalesce(o.engine,'') || ' ' || coalesce(o.pipeline_version,''), '; ') from learning_materials.material_ocr_run o where o.material_id=m.material_id)
        from learning_materials.material m
        order by m.subject, m.title""")
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    rows, materials = [], []
    for r in cur.fetchall():
        mid, title, mtype, subject, pages, fh, units, elig, trusted, unver, rej, chunks, runs = r
        path = find_pdf(title, pdfs)
        materials.append({
            "material_id": mid, "title": title, "material_type": mtype, "subject": subject,
            "source_path": path, "file_hash": fh, "page_count": pages,
            "unit_count": units, "chunk_count": chunks, "eligible_count": elig,
            "trusted_count": trusted, "unverified_count": unver, "rejected_count": rej,
            "ocr_runs": runs or "",
            "import_status": "IMPORTED" if units else "IMPORTED_NO_UNITS",
            "integrity_status": "HASH_RECORDED" if fh else "NO_HASH",
        })
    cur.close(); c.close()
    (INV / "material_inventory.json").write_text(
        json.dumps(materials, ensure_ascii=False, indent=1), encoding="utf-8")

    by_subj: dict[str, dict] = {}
    for m in materials:
        s = by_subj.setdefault(m["subject"], {"materials": 0, "units": 0, "eligible": 0,
                                              "chunks": 0, "trusted": 0})
        s["materials"] += 1
        for k, mk in (("units", "unit_count"), ("eligible", "eligible_count"),
                      ("chunks", "chunk_count"), ("trusted", "trusted_count")):
            s[k] += m[mk]
    (INV / "subject_inventory_summary.json").write_text(
        json.dumps(by_subj, ensure_ascii=False, indent=1), encoding="utf-8")

    mapped = {m["source_path"] for m in materials if m["source_path"]}
    unimported = [{"pdf": str(p), "bytes": p.stat().st_size}
                  for p in pdfs if str(p) not in mapped]
    (INV / "unimported_materials.json").write_text(
        json.dumps(unimported, ensure_ascii=False, indent=1), encoding="utf-8")

    integrity = {
        "materials": len(materials),
        "with_local_pdf": sum(1 for m in materials if m["source_path"]),
        "without_local_pdf": [m["material_id"] for m in materials if not m["source_path"]],
        "local_pdfs_total": len(pdfs),
        "unimported_pdfs": len(unimported),
        "hash_recorded": sum(1 for m in materials if m["file_hash"]),
    }
    (INV / "material_integrity_report.json").write_text(
        json.dumps(integrity, ensure_ascii=False, indent=1), encoding="utf-8")

    # coverage: anchor search over eligible unit texts (content evidence, not title)
    gaps = []
    for subject, topics in TOPICS.items():
        subj_units = [u for u in CORPUS if u["subject"] == subject]
        subj_cov = {"subject": subject, "eligible_units": len(subj_units),
                    "topics": [], "covered_trusted": 0, "covered_partial": 0,
                    "not_found": 0}
        for name, anchors in topics:
            hits = []
            for u in subj_units:
                text = u["text"] or ""
                matched = [a for a in anchors if a in text]
                if matched:
                    hits.append({"unit_id": u["unit_id"], "page": u["pdf_page"],
                                 "material": u["material_title"], "anchors": matched,
                                 "len": len(text)})
            strong = [h for h in hits if len(h["anchors"]) >= 2 or h["len"] >= 200]
            if strong:
                status = "COVERED_TRUSTED"
                subj_cov["covered_trusted"] += 1
            elif hits:
                status = "COVERED_PARTIAL"
                subj_cov["covered_partial"] += 1
            else:
                status = "NOT_FOUND"
                subj_cov["not_found"] += 1
                gaps.append({"subject": subject, "topic": name, "status": status})
            subj_cov["topics"].append({"topic": name, "status": status,
                                       "hits": len(hits),
                                       "evidence": hits[:2]})
        (COV / f"{subject}.json").write_text(
            json.dumps(subj_cov, ensure_ascii=False, indent=1), encoding="utf-8")
    (INV / "coverage_gap_register.json").write_text(
        json.dumps(gaps, ensure_ascii=False, indent=1), encoding="utf-8")

    summary = {"materials": len(materials), "by_subject": by_subj,
               "local_pdfs": len(pdfs), "unimported_pdfs": len(unimported)}
    print(json.dumps(summary, ensure_ascii=True))
    print("gaps:", [(g["subject"], g["topic"]) for g in gaps])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
