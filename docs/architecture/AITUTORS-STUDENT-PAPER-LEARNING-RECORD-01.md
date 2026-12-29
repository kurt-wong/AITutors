# AITUTORS-STUDENT-PAPER-LEARNING-RECORD-01 — 学生日常试卷录入 · 数学卷 pilot

> 日期：2026-12-12
> 状态：PILOT DRAFT（未落库，等 Owner 核对 draft 后才写入学习记录）
> 范围：B 路径（学生日常试卷 → 学习记录），不涉及 QCore / Admission

## 1. 目标与边界

**目标**：把 Jojo 的日常练习卷（拍照/扫描）变成她自己的学习记录证据，而不是进题库。
本轮只做数学样卷 `九月数学统练` 的 pilot。

**边界（与题面 A 路径的区别）**

| 项 | A 教师版题源 | B 学生日常试卷（本轮） |
| --- | --- | --- |
| 答案 | 教师版答案必须完整 | 不需要；红笔批改就是判分证据 |
| 去向 | Preprocessing → Manifest → Adapter → Admission → QCore | DeepTutor `LearningStore`（`mastery.sqlite3`） |
| 门槛 | Admission 可阻断 | 绝不阻断；判不清就 `needs_review`，不能丢 |
| AI 产物 | 不改写源内容 | 生成学习分析，明确标注 `official_answer=false` |

**落库位置**：`DeepTutor/data/users/u_e02297ea16394d7a96f3adf051ade093/user/workspace/learning/mastery/mastery.sqlite3`
（book `student-papers`，`source_type="student_paper"`），不写 QCore PostgreSQL。

## 2. 交付物

### 2.1 新增代码：`DeepTutor/deeptutor/services/student_paper/`

| 文件 | 职责 |
| --- | --- |
| `models.py` | Draft 数据模型（`PaperDraft`/`QuestionDraft`/`RedMark`/`Box`/`SourceRef`），每题带 `answer_source`、`grade_basis`、`needs_review` |
| `ocr.py` | 复用 `Preprocessing/ocr_service/batch_convert_pdf.py`；`load_sealed`（读已封存 OCR）、`ocr_region`（补 OCR 缺口）；token 只从进程/Windows User 环境读，不落盘不打印 |
| `layout.py` | 题号锚点：选择题表格格位（`ocr_table`）、填空横线（`rules`）、解答题带状区域（`override`） |
| `red_marks.py` | 红笔像素掩膜 → 连通域 → 膨胀粘连 → 形状提示（✓/×/其它）→ 题号映射 → 人工复核覆盖 → 叠加图 |
| `answer_sheet.py` | 选择题表格解析（含列缺失诊断）、编号作答解析、手写转录加载、分段分值声明比较 |
| `pipeline.py` | 组装 draft：题面结构 → 作答 → 红笔 → 判分 → 复核标记；冲突只接受"人工核实后声明"的，不做自动推断 |
| `store.py` | 写 `QuizAttempt` / `LearningEvidence` / `ErrorRecord` / `RepetitionState`（原生 SRS），幂等 |
| `analyze.py` | 错题学习分析（LLM，可注入；明确 `official_answer=false`） |
| `__main__.py` | `build / plan / store / analyze` 四个子命令 |

### 2.2 测试：`DeepTutor/tests/services/test_student_paper_*.py`

- `test_student_paper_red_marks.py`（11）
- `test_student_paper_answer_sheet.py`（11）
- `test_student_paper_pipeline.py`（7）
- `test_student_paper_store.py`（8）

共 **37 passed**（命令见 §6）。

### 2.3 Pilot 产物：`Question Core/runs/jojo_student_paper_01/`

| 产物 | 说明 |
| --- | --- |
| `math_paper.json` | 输入描述（题面 md、答题纸 OCR、区域补 OCR、layout/transcription/review 路径、人工核实的分值冲突） |
| `layout/math_layout.json` | 解答题锚点带（Q16/Q17/Q18） |
| `layout/math_transcription.json` | Q11–Q15 手写作答转录（带置信度、crop 证据、`needs_review`） |
| `layout/math_red_review.json` | 29 个红笔簇的人工复核结果 |
| `draft/math_draft.json` | **逐题 draft（本轮主交付）** |
| `draft/contact_sheet.png` | 29 个红笔簇的带标签缩略图（复核用） |
| `draft/overlay_p1.png` / `overlay_p2.png` | 题目锚点 + 红笔簇叠加图 |
| `draft/ocr_regions/` | `choice_row`、`fill_band` 两次补 OCR 的封存产物 |

## 3. Pilot 结果（`draft/math_draft.json`）

- 题数：18（选择 10 / 填空 5 / 解答 3）
- 判分：`correct` 13、`incorrect` 2、`partial` 1、`needs_review` 2
- 红笔簇：29；全部映射到题号，0 个未归属
- 作答来源：`ocr_table` 10、`transcription` 5、`missing` 3（解答题不要求转录作答）
- `store plan`：**6 题可落库判分、12 题以 ungraded 留痕**（见 §4.3 的纪律）

**落库前基线**（只读实测，`mastery/mastery.sqlite3`）：`mastery_paths` 3 行（全是 `topic_*` 精通之路，`quiz_attempts/learning_evidence/error_records` 均为 0），`mastery_learning_evidence` 表 0 行。也就是说 Jojo 目前**没有任何练习卷学习记录**，本轮写入是新增而不是覆盖。

逐题结论：
| 题 | 作答 | 判分 | 依据 |
| --- | --- | --- | --- |
| 1–10 | C B D B B A A A B C | correct ×10 | 选择题整段红勾（`section_check_inferred`，**未逐题确认**） |
| 11 | `[2,+∞)` | correct | 题后红勾 |
| 12 | `-2,-3` | incorrect | 题后红叉 |
| 13 | `[0,1)∪(1,+∞)` | correct | 题后红勾 |
| 14 | `1`（另有被红笔覆盖的分数，未辨认） | needs_review | 只有红笔涂抹，无判分记号 |
| 15 | `①②④`（②④ 被红圈） | needs_review | 红圈含义不确定 + 红笔"3"含义不确定 |
| 16 | —（解答题） | partial | (1) 红笔 `-2`，(2) 长红勾 |
| 17 | —（解答题） | correct | 结论处红勾 |
| 18 | —（解答题） | incorrect | 结论被红笔划掉 + 红笔"0" |

## 4. 关键发现（带证据）

### 4.1 扫描件的整页 OCR 丢了整段填空题（`OCR_SOURCE_ERROR`）

- 证据：`九月数学统练_答题纸.ocr_raw.jsonl` 第 0 页解析块 y 区间在 `2400–3490`（OCR 坐标系）完全空白，正是填空题区。
- 该 OCR 跑的是未转正的原始像素（EXIF orientation=3），bbox 在 180° 坐标系里；`load_sealed(orientation=3)` 负责换到显示坐标系，代码里有单测。
- 处置：按 AGENTS §6.9「OCR API 更新后重新 OCR / 不手改 OCR 文本」，改为**区域补 OCR**（`ocr_region`），没有把答案手写进管线冒充 OCR 结果。

### 4.2 选择题第 10 列在整页 OCR 里丢失，补 OCR 后恢复

- 整页 OCR 的表格只有 9 列（`draft/math_draft.json` 里 `choice_table.complete_number_row=false` 会被显式告警）。
- 区域补 OCR（`ocr_regions/choice_row.md`）得到 10 列 `C B D B B A A A B C`，与人工读图一致。
- 这就是"列缺失要报告、不要修补"的价值：不补 OCR 就会静默把 Q10 的答案算到别处。

### 4.3 红笔判分的纪律

- 只有**红叉 / 明确扣分 / 红勾**才产生判分；红圈、红笔订正答案、孤立得分数字一律 `annotation`。
- 自动形状识别只作提示（`auto_hint:*`），一律带 `needs_review=True`；**store 拒绝把未确认的提示写成判分**（`store._is_storable`），写成 ungraded 并在 `visual_context.intended_grade` 留下意图。
- 选择题的整段大勾按 `scope=section` 处理：只推 10 题"整段正确"的**推断**，逐题仍标 `needs_review`。所以落库时这 10 题是 ungraded，不是 10 条"正确"事实。

### 4.4 红笔检测的已知粒度限制

- `p1-rm12`（x 553–695, y 946–1076）把 **Q11 的红勾**和 **Q14 附近一小段红笔**并成了一个簇（膨胀半径 9px）。后果：Q14 的 `-5` 没法单独成为扣分证据，Q14 因此落 `needs_review`。
- 复核文件只能覆盖"这个簇是什么"，不能拆分簇；要拆需要调整检测参数（本轮未改，因为改参数会重排所有簇 id，复核结果全部失效）。
- 结论：红笔检测对"相邻 10px 内的两个记号"不可分，需要在批量处理前定参。

### 4.5 题面与答题纸的分值冲突（忠实保留）

- 题面 `九月数学统练.md` 第 9 行：选择题「每小题4分，共40分」。
- 答题纸印刷行（`crops/p5_choice_table.png`）：「本大题共10小题，每小题5分，共50分」。
- 两处都保留，写入 `draft.conflicts`，不裁定。
- 附带发现：答题纸该行的**区域 OCR** 把「本大题」「5分」「50分」读成「本人题」「3分」「30分」。所以**分值的自动比对没有接入管线**——它会把 OCR 噪声写成"文档冲突"。管线只接受人工核实后声明的冲突（`spec.verified_conflicts`）。

## 5. 未完成 / 未验证（不要当成已完成）

1. **尚未写入 Jojo 的学习记录**。当前只有 `draft` + `store plan`；`store --apply` 需要 Owner 核对 draft 后执行。
2. 9 科批量处理**未开始**；本轮的 layout/transcription/review 是这张卷子专用的，批量前需要把锚点推导做成通用能力（尤其是解答题分区）。
3. **手写作答 OCR 不可用**：区域 OCR 只稳定读出 Q11，Q12 读出 `2,-3 × -1`（把红叉也读进去），Q13–Q15 全漏。So Q11–Q15 的作答靠人工转录，且带 `needs_review`。
4. **没有 VLM**：`model_catalog.json` 只有 `deepseek`（文本）+ `xiaomi_mimo`（tts/stt），没有视觉模型。所以 ✓/×/扣分**没有**走 VLM，走的是"几何提示 + 人工复核"。若后续接入 VLM，`red_marks.classify_shape` 是替换点。
5. `analyze.py` 的 AI 学习分析**未在 pilot 上跑**（避免在 draft 未核对前花模型调用）；只用注入式单测路径验证过接口。

## 6. 验证命令与结果

```
cd D:\Project\AITutors\DeepTutor
.\.venv\Scripts\python.exe -m pytest tests/services/test_student_paper_red_marks.py \
    tests/services/test_student_paper_answer_sheet.py \
    tests/services/test_student_paper_pipeline.py \
    tests/services/test_student_paper_store.py -q
# 37 passed
# draft 生成（会做 2 次区域 OCR）
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe "Question Core\runs\jojo_student_paper_01\run_draft.py"

# 落库预演（不写库）
cd DeepTutor
.\.venv\Scripts\python.exe -m deeptutor.services.student_paper plan "..\Question Core\runs\jojo_student_paper_01\draft\math_draft.json"
```

> 注意：`plan` 只读 draft、不碰 store；测试用 `LearningStore(root=tmp_path)`，不碰 Jojo 的真实库。

## 7. 下一步（待 Owner 决定）

1. 核对 `draft/math_draft.json`（尤其 Q14/Q15、Q16 的 `partial`），确认后 `store --apply`。
2. 决定选择题整段勾的处理口径：接受"整段正确"逐题落库（需要逐题确认），还是保持 ungraded。
3. 定红笔检测参数（相邻记号可分性）后，再推进 9 科批量。
