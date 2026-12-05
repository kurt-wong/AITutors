# subject_coverage_quality_01

真实资料盘点、九科覆盖核查、120 条真实问题检索评估、定向修复与回归。

```text
inventory/   资产清单、学科汇总、未导入清单、完整性、缺口登记
coverage/    九科覆盖结论（含英文名副本）
evaluation/  120 条 gold、修复前后指标、失败分析、代表案例
remediation/ 代码变更、回归、已知限制
browser/     九科学生端真实页面验证
integrity/   QCore/MinIO/KFC/Preprocessing 快照
```

复现：`build_inventory.py` → `run_eval.py`（修复后）→ `browser/run_subject_e2e.py` → `integrity/run_integrity.py`。
