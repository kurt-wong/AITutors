# AITUTORS-JOJO-ON-DEMAND-VISUAL-ANSWER-EVIDENCE-01 — 架构与边界

日期：2026-12-15
状态：集成完成；MIMO 独立复核 PENDING。

## 目标

在既有 DeepTutor 学生试卷学习记录链中，最小化增加“按需视觉读图”能力，用可追溯的 crop/答题纸证据恢复学生作答，减少因 OCR 缺失或污染导致的错误判分。不新建视觉平台、不建第二个数据库、不重建 Preprocessing、不对 49 套题目页全量重 OCR。

## 复用链

```
Preprocessing 原始 JPG / 既有 OCR Markdown + OCR 原始 JSONL
        │
        ├── 既有 manifest / source geometry ── visual_evidence.crop → 现有 DeepSeek provider（crop-only）
        │
        └── 既有 answer_sheet OCR 页面 ── answer_sheet.parse_answer_sheet_markdown
                                                       │
                                                       ▼
                                      StudentPaperStore / LearningStore
                                      visual_context 证据（不新增表/列）
                                                       │
                                                       ▼
                                     现有 grading_worker / student-paper-judge
                                                       │
                                                       ▼
                              既有 notebook / practice review 同步
```

## 责任边界

- **视觉模块**只回答“图上学生写了什么/空白/无法辨认/红笔是什么”。不判分、不写官方答案、不建 attempt/error。
- **答题纸解析**只解析已有答题纸 OCR 页面；不重新 OCR 题目页；把独立答题纸题号映射回 manifest 时使用印刷题号 + 唯一性守卫。
- **现有 Judge** 是唯一判分入口；`answer_key` 优先，缺失官方答案时使用现有 LLM solution fallback。
- **修正**：未判分记录的官方答案来源可通过 `official_answer_history` 撤回并留痕；既有 graded verdict 的本轮未动。

## 触发、幂等与置信度

- 已有可靠作答、以及 `correct/incorrect/partial` 且 result 已定的记录不进入本轮视觉写入链路。
- 入口：missing 或 needs_review，且 result 为空。
- `VISION_ACCEPT_CONFIDENCE=0.9`；低置信度仅 candidate/needs_review，不自动判分。
- 幂等键：request / model / prompt / source / crop；重复运行不重复写。
- 不新增异步视觉队列；辅助/批量入口是离线 CLI（`student_paper visual-evidence`），主请求链不被视觉调用阻塞。

## 数据外发

- DeepSeek：只发 `question_context` + crop JPEG；`full_page_sent=false`；prompt 不含姓名/学号。
- PaddleOCR-VL-1.6（现有 AIStudio 接口）：定向 OCR 23 个答题纸页面，发的是整页图像（原图 + 红笔抑制图）；这一点与视觉 crop-only 不同，已在报告中披露。若授权范围变化，应改用局部 crop 或回滚该部分。
- 未调用 web/其他 Provider；未写 QCore 正式数据、未改 LML、未改 Preprocessing。

## 验证

- 36 次读图：31 条覆盖候选 + 4 条既有判分官方答案审计 + 1 条误入映射参考；覆盖候选 has_answer 31/31，内容完整正确 27/31，模型对发送 crop 读对 30/31。
- 答题纸 53 条 missing：49 条写入，4 条未写入（2 条长答案未解析、1 条跨两题号、1 条红笔污染撤回）。
- 160 项回归测试通过；详见 `docs/reports/jojo_on_demand_visual_answer_evidence_01/REPORT.md`。
