# database_integrity_report — CAPABILITY REMEDIATION

- 日期：2026-12-08
- 库：`qcore_six_subject_accept_01`

## 1. 当前生产

| 指标 | 值 |
|---|---:|
| Questions | 227,354 |
| Revisions | 242,752 |
| Published | 227,339 |
| Unpublished | 15 |

- DOCX-only 恢复：+1,273 Questions / +1,273 Revisions / +1,273 Published（706 + 567）。
- Option gapped-D：+963 Questions / +963 Revisions / +963 Published。
- 15 unpublished 全部 `table_content_loss`。

## 2. 四态（231,336）

PRODUCED 117,678；DUPLICATE_OR_ALREADY_RESOLVED 112,019；SYSTEM_REMEDIATION_REQUIRED 1,639；SOURCE_DEFECT_CONFIRMED 0；合计 231,336。

## 3. 更正

- 1,612 个所谓 OCR_SOURCE_DEFECT 实际为 1,597 .docx + 15 .doc，0 PDF；OCR 探测批已隔离，无生产。
- 正确路径为 DOCX-only 正式输入契约；1,273 已生产，其余保留 SYSTEM。

## 4. 剩余 SYSTEM（1,639）

DOCX_CONTENT_GATE 1,305；NOT_PRODUCED 193；DOC_CONVERSION_UNAVAILABLE 79；CONTENT_LIMITATION 39；OCR_GATE_OR_LEGACY_LABEL 15；RETRYABLE 6；NEW_QUESTION 2。

## 5. 一致性

| 检查 | 结果 |
|---|---:|
| 重复身份组 | 0 |
| state 孤儿 | 0 |
| 无 Revision 的 Question | 0 |
| 无 Instance 的 Question | 0 |
| closure identity key | 231,336 distinct |
| 原始 SHA 抽样 | 100/100 |

## 5. 约束

未 commit/push；原始文件只读；Token/LLM key 未泄露；未重跑 507/438/164/3,005/472。
