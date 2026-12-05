# 资料资产盘点报告

- Materials：49（DB `learning_materials.material`）
- Units：7234；Eligible：2647
- Chunks：10047
- 本地 PDF 目录：106 个；其中已映射 DB 材料 34 个；未映射 73 个
- 已记录 file_hash：49/49

| 学科 | 材料 | Units | Eligible | Trusted | Chunks |
|---|---|---|---|---|---|
| 化学 | 5 | 1913 | 1243 | 1243 | 2697 |
| 历史 | 2 | 516 | 129 | 129 | 713 |
| 地理 | 2 | 450 | 93 | 93 | 593 |
| 政治 | 2 | 680 | 135 | 135 | 843 |
| 数学 | 3 | 943 | 409 | 409 | 1473 |
| 物理 | 4 | 530 | 96 | 96 | 691 |
| 生物 | 3 | 705 | 112 | 112 | 851 |
| 英语 | 17 | 680 | 46 | 46 | 1029 |
| 语文 | 11 | 817 | 384 | 384 | 1157 |

## 未映射的本地 PDF

`unimported_materials.json` 共 73 条。经文件名核对，为 `tests/教辅书` 下的测试/重复/整套刷题 PDF
（大量 `(1)` 重复副本），不属于当前 25 份正式 Library 材料，也未纳入本轮导入；不是“漏导”的正式资料。

## 完整性

- MinIO `aitutors-learning-materials` 对象 50 个，与 DB file_hash 匹配 49/50；
- QCore DELTA 0：True；
- Preprocessing dirty 8 项保留。
