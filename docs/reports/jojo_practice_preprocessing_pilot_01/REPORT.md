# Jojo 日常练习 Preprocessing 试点报告 01（2026-12-15）

## 目标与边界

- 仅以原始 JPG 页为源；`Preprocessing/original/Jojo统练` 下的合并 PDF 不参与。
- OCR 阶段复用 2026-12-13/14 由 Preprocessing OCR 客户端对同一批 JPG 生成的分页 `.md` + `.ocr_raw.jsonl`，本次不重复调用 OCR API。
- 本次只跑题面提取/切分/QC，不写日常练习题库，不写 QCore。
- 试点三套卷及送入切分的页：
  - 化学 `26高一期中化学`：JPG 01–08（01–07 试卷，08 参考答案）；09–11 学生答题纸不送入。
  - 语文 `26高一期中语文`：JPG 01–10（01–08 试卷，09–10 参考答案）；11–15 学生答题纸不送入。
  - 英语 `26高一期中英语`：JPG 01–08（试卷）；09–10 学生答题纸不送入；源内没有印刷版参考答案页。

## 运行

- 输入交由 Preprocessing 正式 `scripts/reslice_pipeline.py` 执行（JSON 证据映射 + 版面证据 + 双源门禁 + 切片）。
- 模型：`mimo-v2.6-pro`；沿用 Preprocessing 既有推理模型启动方式，仅在运行时将 `max_tokens` 以 128000 调用。
- 产出目录：`Question Core/runs/jojo_practice_preprocessing_pilot_01/`
  - 输入：`Ocr-markdown/高一/<学科>/<卷名>/<卷名>.md` 及同名 `.ocr_raw.jsonl`、`imgs/`
  - 切分产物：`resliced/高一/<学科>/<卷名>/<卷名>.manifest.json`、`.annotated.md`、`.md`
  - 日志/结果：`logs/reslice_resliced_log.txt`、`reslice_pilot_qc.json`
- 运行 `Preprocessing/scripts/reslice_qc.py --out resliced --result reslice_pilot_qc.json`。

## 结果

| 学科 | 送入页 | units | 覆盖题号 | 答案完整度 | 生成期校验问题 | reslice_qc |
|---|---:|---:|---|---|---:|---|
| 化学 | 01–08 | 27 | 1–27 | full 27/27 | 0 | FAIL：C8 7 条图片行坐标标记不一致；C14 section_ref 缺失（复核项） |
| 语文 | 01–10 | 22 | 1–33 | full 17、partial 2、unknown 3 | 4（U18/U19/U20 R02-BIND mismatch，答案值 withheld） | PENDING_REVIEW：仅 C14 section_ref 缺失 |
| 英语 | 01–08 | 13 | 1–49 | full 1、partial 2、unknown 10 | 10（10 个 unit 无 answer_lines） | FAIL：C3 答案区为空（10 个 unit）；C14 section_ref 缺失 |

- 三科题数与《王九九 2026-2027 学年第一学期高一期中练习》成绩单的题号范围一致：化学 1–27、语文 1–33、英语 1–49。
- 化学切片抽查 Q1–Q6 等题面干净，答案区取到共享答案表；未发现答题纸内容误入题面。
- 英语切片中出现的「答题纸」均为题面指导语（如「在答题纸上将该项涂黑」），不是学生答题纸泄漏；但源内缺参考答案，导致 10 个 unit 无答案。
- 语文 3 个 unit（5 个小题，U18–U20）的答案值在源文中无法锚定，已被 R02 绑定降级并计入校验问题，需人工复核。

## 待处理/下一步

1. 化学 QC 的 C8 是 `annotate_img_boxes` 注入坐标标记与 QC 比对源文的差异（7 条图片行，纯注解非正文）；C14 是 section_ref 身份复核项。两者未改动 Preprocessing 代码，留待确定处理口径。
2. 英语需要补充正式答案来源（官方答案/答案页），否则无法达到 QCore answer 完整性要求，也不能作为错题判分依据。
3. 语文 U18–U20 的 R02 失锚答案需逐题人工核对。
4. 通过上述复核后，再用同一批 manifest 分别适配日常练习与 QCore 候选入口；不绕过 QCore admission/review/publish。
