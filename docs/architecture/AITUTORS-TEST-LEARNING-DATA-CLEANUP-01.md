# TEST LEARNING DATA CLEANUP — 2026-12-09

- 任务：删除 DeepTutor 全部测试学习数据；保留题库、教辅、试卷/工作表、知识库等固化内容。
- 用户裁决：删除全部测试学习数据（不保留最近一次）；以下固化数据全部保留。

## 1. 保留边界

| 数据 | 处理 |
|---|---|
| QCore 题库（PostgreSQL `qcore_six_subject_accept_01`） | 保留，未写入、未删除 |
| QCore Questions / Revisions | 228,506 / 246,164（删除前后一致） |
| Learning Material Library（PG/MinIO） | 保留，未触碰 |
| `DeepTutor/data/paper_sheets` | 保留 |
| `DeepTutor/data/worksheets` | 保留 |
| `DeepTutor/data/knowledge_bases` | 保留 |
| `DeepTutor/data/user/workspace/library` | 保留 |
| `data/user/workspace/reading/_catalog.sqlite3` | 保留（资料目录，不是进度） |
| 账户/设置/模型配置 | 保留 |

## 2. 删除内容

| 存储 | 表/对象 | 删除前 |
|---|---|---:|
| `chat_history.db` | sessions | 216 |
| | turns | 252 |
| | messages | 498 |
| | turn_events | 534,409 |
| | turn_submissions | 254 |
| | qc_learning_evidence | 10 |
| | qc_quiz_attempts | 10 |
| | qc_repetition_state | 6 |
| | practice_review_events_qc | 2 |
| | practice_review_state_qc | 1 |
| | 其余 assessment/notebook/practice/reading 表 | 0 |
| `usage.sqlite3` | llm_calls | 1,064 |
| `mastery.sqlite3` | mastery_events | 14 |
| | mastery_path_sessions / mastery_paths / topic_meta | 1 / 1 / 1 |
| | 其余 mastery/reading 表 | 0 |
| `data/answer_photos` + `data/photo_unknown` | 测试上传图片 | 3 文件 |
| `notebooks_index.json` | 测试 notebook 索引 | 清空为 `{"notebooks":[]}` |

> `mastery_schema_migrations` 保留 1 行，避免应用把现有表当新库重跑迁移。

## 3. 备份

删除前完整备份：

```text
ARCHIVE/root-cleanup-2026-12-09/learning-data-backup/
  chat_history.db
  usage.sqlite3
  mastery.sqlite3
  answer_photos/
  photo_unknown/
  notebooks_index.json
```

备份约 333 MB，包含被删测试会话/证据；确认无需回滚后可自行删除。

## 4. 删除后验证

| 验证 | 结果 |
|---|---|
| `chat_history.db` sessions/messages/turns/turn_events | 全部 0 |
| `usage.sqlite3` llm_calls | 0 |
| `mastery.sqlite3` 学习事件/路径 | 0；schema migration 1 |
| `answer_photos` / `photo_unknown` | 0 文件 |
| `notebooks_index.json` | 空数组 |
| QCore Questions / Revisions | 228,506 / 246,164（未变） |
| `paper_sheets` + `worksheets` + `knowledge_bases` | 9 文件保留 |
| `GET /api/sessions` | `{"sessions":[]}` |
| LAN `http://192.168.0.88:8668/chat` | 200 |
| API `/api/auth/status` | 200 |

DeepTutor 已重新启动；会话列表为空，学习进度/错题/证据已清空。

## 5. 说明

- 本次只清 DeepTutor 的**测试学习数据**，不触碰 QCore 生产题库、教辅资料库和试卷库。
- 测试上传照片已删除；原始教辅 PDF/试卷仍在固化存储中。
- 没有删除账户、模型配置、知识库或任何已发布题目。
