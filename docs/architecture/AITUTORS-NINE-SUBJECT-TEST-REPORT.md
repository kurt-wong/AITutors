# test_report — CAPABILITY REMEDIATION

- 日期：2026-12-08
- Python：`D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe`
- 状态：REPORT CORRECTION COMPLETE（仅勘误，未重跑生产）

## 1. 测试结果

```
pytest tests/strict_adapter tests/persistence/test_serialize.py -q \
  -p no:cacheprovider --ignore=tests/strict_adapter/test_english_composite.py
```

**410 passed / 61 skipped / 12 environment errors**

- 12 errors 为 `test_generic_executor.py` 的 tmp_path 权限（环境错误，0 assertion failure）。
- `test_english_composite.py` 依赖外部 run，维持排除。

## 2. 本轮代码修复验证

- `strict_adapter/rules.py`：canonical `multi_choice` / `fill_blank` 映射；`test_rules.py` 覆盖。
- `strict_adapter/mapper.py`：选项行内未引用图片资产登记 + OptionItem ImageBlock 插入；抽样 Q13 通过。
- 以上测试通过；未重跑生产批次。

## 3. 当前数据基线（与数据库/CSV 一致）

| 指标 | 值 |
|---|---:|
| Questions | 227,354 |
| Revisions | 242,752 |
| Published | 227,339 |
| Unpublished | 15 |
| PRODUCED | 117,678 |
| DUPLICATE_OR_ALREADY_RESOLVED | 112,019 |
| SYSTEM_REMEDIATION_REQUIRED | 1,639 |
| SOURCE_DEFECT_CONFIRMED | 0 |
| 四态合计 | 231,336 |

- OCR 重分类：DOCX 1,597 + DOC 15 + PDF 0 = 1,612；非 PDF OCR。
- 剩余 SYSTEM 七类合计 1,639；历史 1,178 CONTRACT_REPAIR 为 Question 级另册。
