# 练习题库 / 错题库缺失配图与配表情况检查

日期：2026-12-16
检查方式：**只读**（未修改 Notebook、Mastery、QCore 或任何代码/原始文件）
范围：Jojo 用户 `chat_history.db` 的 `notebook_entries`（练习题库，834 条，49 套卷）及
`practice_review_state.is_mistake=1`（错题库，80 条；与 Notebook `result=incorrect` 的 80 条一致）。
源数据：对应 49 份 Manifest 的 `units[].figures`、`image_assets`、源 Markdown 的
题干/选项/解析行区间；全量逐条结果见同目录 `audit_refined.json`、`asset_audit.json`、`audit_summary.json`。

## 一、结论摘要

配图和配表缺失**真实存在，且是系统性的投影/展示缺陷，不是个别题目的偶发问题**：

| 项目 | 练习题库（834 条） | 错题库（80 条） |
|---|---:|---:|
| 题干/选项源区含图片（源 `<img>` 或 Manifest `figures`） | **308（36.9%）** | **30（37.5%）** |
| 其中源题干/选项区有 `<img>` 标签 | 299 | 28 |
| 其中 Manifest `figures` 非空 | 290 | 26 |
| Notebook 题干/选项含图片标记的条数 | **0** | **0** |
| 源题目区含 `<table>` | 18 | 2 |
| Notebook 题干/选项含 `<table>` 存档 | 17 | 2 |
| 表格在题干/选项正常按表格渲染 | **0**（见下） | **0** |
| 解析区 `<img>`（相对路径） | 12 | 3 |

核心结论：

1. **题干/选项配图 100% 未进入 Notebook 投影**：834 条中没有任何一条题干/选项
   带图片标记或图片资产引用；所有 308 条与配图相关的条目在练习题库/错题库中
   只剩“如图所示/图7/图甲”等文字，图本身缺失。截图中的 `物理期中复习练习1`
   q12/q13（Notebook id 8433/8432）和 `期中复习练习2` q22（id 7610）均属此类，
   来源 Manifest 分别有 2/3 个 figures、源题干区有图片标签。
2. **配表同样不可用**：18 条源题目区含 HTML `<table>`；17 条把原始 `<table>`
   原样存进 `notebook_entries.question`，但题干/选项渲染显式 `allowHtml={false}`，
   原始 HTML 表格被转义为字面标签文本，不会渲染成表格；另有 1 条
   （`高一-化学-26高一期中化学:Q13`，id 2132）表格在投影时已被解析破坏，
   `options_json` 变成含 `</td><td ...></tr></table>` 碎片的错误选项文本。
3. **模型字段与投影缺口**：`preprocessed_papers.py` 在生成 `PreprocessedUnit`
   前执行 `_without_images`（题干/选项去掉图片），`to_question_bank_items` 只投影
   文本字段，`notebook_entries` 也没有题目图片/表格资产字段，且 Manifest 的
   `figures` / `image_assets` 未传入 Notebook。因此这不是前端单点问题，而是
   投影链路 + 展示层的双重缺口。
4. **上游 Manifest 本身也有配图信息缺口**：18 条源题干区有 `<img>` 但 Manifest
   `figures` 为空；18 条有 figures 但 `asset_ref` 为空；2 个 figure 的
   `asset_ref` 不在 `image_assets` 中（`牛顿定律周末练习:U19/U20`）；8 条题干
   文字引用图（如“如图”）但 Manifest figures 为空且源题干区未检出图片标签。
   这些即使后续只修 Notebook 投影也会漏，需要单独核对 Manifest/OCR。
5. **附带发现（与截图中的“简答题”标签有关）**：Manifest 中
   `original_question_type="multiple_choice"` 共 152 条，但
   `preprocessed_papers._BANK_TYPES` 未包含 `multiple_choice`（只有 `multi_choice`），
   这 152 条全部落入默认 `short_answer`，在 Notebook 中显示为“简答题”；截图中的
   q12/q13 正是这种映射结果。该项不在配图/配表检查范围内，未修改，建议另案处理。

## 二、配图详情

### 2.1 统计口径

- **Manifest `figures`**：Manifest 单元显式声明的图对象（含 `asset_ref`、证据行号）。
  290 条 Notebook 条目的对应单元 `figures` 非空，共有 482 个 figure 引用
  （472 个证据行落在题干/选项/材料/extra 区，10 个落在答案解析区；7 条条目的
  figures 全部属于答案解析区：id 2192、2449、2455、2499、2551、2714、2757）。
- **源题干/选项区 `<img>`**：按 Manifest 的 `material_lines` / `questions_lines` /
  `stem_lines` / `options_lines` / `extra_lines` 切片源 Markdown，检出 `<img>`
  的条目 299 条（错题 28 条）。
- 两者合并去重后 **308 条（错题 30 条）**；按科目：物理 220 条（错题 16）、
  数学 42（错题 4）、生物 25（错题 7）、化学 21（错题 3）。

### 2.2 Notebook 中图片缺失情况

- 834 条 `notebook_entries.question` / `options_json` 中 `<img>` / `![](...)` 标记数：**0**。
- 290 条 Manifest 有 figures 的条目：全部缺少题干/选项配图；
  281 条同时有源题干 `<img>`，18 条仅源题干有 `<img>`（Manifest figures 为空），
  9 条仅 Manifest figures 非空（其中 7 条 figures 位于答案解析区）。
- 12 条条目的 `explanation` 中存有 `<img src="imgs/...">`（3 条错题：
  id 2455、2757、7610），对应源图片文件在 `Ocr-markdown/.../imgs/` 中实际存在；
  但 Notebook 保存的是相对路径 `imgs/...`，Web 端 `public/` 下无 `imgs` 映射，
  `markdownUrlTransform` 对相对路径原样放行，按浏览器相对路径请求会落到
  `/space/imgs/...` 等不存在的地址（按代码判断为无法加载；未启动服务实测）。
  解析区渲染器会自动允许 HTML（`allowHtml` 默认探测），但图片 `src` 仍是
  不可解析的相对路径；这部分也应纳入后续修复。

### 2.3 Manifest/资产层缺口

- 482 个 figure 引用中，446 个能匹配到 `image_assets` 且 `resolved_from`
  指向的源文件存在（可恢复性较好）；34 个引用 `asset_ref` 为空（18 条条目，
  主要是 `高一-物理-十月物理统练` 的 U2/U3/U5/U6/U7/U9/U10/U12-U19/U21 等，
  以及 `离子反应作业一:U4`、`1120周末练习:U4`）；2 个引用不在
  `image_assets` 中（`牛顿定律周末练习:U19`、`U20`）。合计 **20 条**条目至少有
  一个不可用 figure 引用。
- 18 条源题干区有 `<img>` 但 Manifest `figures` 为空，主要是
  `高一-物理-期中复习练习二`（U4/U5/U7-U10/U13-U18/U20-U22 等）、
  `高一-数学-国庆练习二:U15`、`高一-物理-实验-探究弹簧弹力与形变量的关系:U4`、
  `高一-生物-26高一期中生物:U17`。
- 8 条题干文字引用图（“如图/图 N”等）但既无 Manifest figures、源题干区也无
  `<img>`：id 2697 `期中复习热身卷:U18`、2837 `国庆统练二:U4`、
  2861 `实验-探究弹簧弹力与形变量的关系:U2`、2866 同卷 `U7`、
  7573 `十月物理统练:U4`、7580 `U11`、7589 `U20`、7599 `期中复习练习二:U11`。
  需上游核对原 PDF/OCR 是否漏图或图被归到其他单元。
- 截图三个条目核对：
  - `高一-物理-期中复习练习一:U13`（id 8433，printed 12，incorrect/错题）：
    Manifest 2 个 figures（`img_in_image_box_2448_...`、`...3163_...`），源题干区有
   2 个 `<img>`，题干文字“如图8甲、乙所示”；Notebook 无图。
  - `高一-物理-期中复习练习一:U12`（id 8432，printed 13，incorrect/错题）：
    Manifest 3 个 figures，源 `extra_lines` 有 3 个 `<img>`，题干“如图7”；Notebook 无图。
  - `高一-物理-期中复习练习二:U22`（id 7610，incorrect/错题）：源题干区有 `<img>`，
    无 Manifest figures，解析区还有 5 个 `<img>`；题干“其原理如图所示”；Notebook 无图。

## 三、配表详情

- 源题目区（排除答案解析区）含 `<table>` 的条目 **18 条**（错题 2 条：
  `高一-化学-离子反应作业二:U14`、`高一-物理-牛顿定律周末练习:U1`）。
- 其中 17 条把 `<table>` 原样存于 `notebook_entries.question`；但
  `web/components/space/question-bank/QuestionCard.tsx` 对题干与选项均传
  `allowHtml={false}`，`MarkdownRenderer` 不加载 `rehype-raw`；实测（Node
  `react-markdown` 默认行为）原始 HTML 表格会被转义成字面文本
  `&lt;table...&gt;`，不会渲染成表格。
- 剩余 1 条 `高一-化学-26高一期中化学:Q13`（id 2132）：源 `options_lines`
  是一个含 4 个 `<img>` 的 HTML 表格；投影后 `question` 为
  `") 下列实验的对应操作中，不合理的是"`，`options_json` 的 A–D 文本尾部混入
  `</td><td style=...>` / `</tr></table>` 碎片且没有开头 `<table>`，表格结构
  和单元格内容均已损坏。
- 另有 1 条（`高一-物理-26高一期中物理:U16`，id 2804）题干明确写“填在下面的表格中”，
  但源题目区没有 `<table>` 标记，Manifest 也没有表格字段（该题有 7 个 figures，
  表格可能是图像或 OCR/Manifest 未抽出）；按文字引用检查属于“提到表格但无表格”。
- 17 条已存 `<table>` 的条目分布：物理 8（含错题 1）、化学 4（含错题 1）、
  生物 4、数学 2；其余 1 条 id 2132 为化学。

## 四、根因定位（代码与数据）

1. `DeepTutor/deeptutor/services/preprocessed_papers.py`
   - `_BANK_TYPES`（约 line 34）未包含 `multiple_choice`，导致 152 条多选题
     被记为 `short_answer`（显示为“简答题”）。
   - `_without_images`（约 line 326）在装载时删除题干/选项中的图片标记；
     line 641-642 对 `stem` / `options_text` 调用；`image_paths` 只存入
     `PreprocessedUnit`（line 711），但 `to_question_bank_items`（line 787 起）
     的 item 只输出文本字段（`question` line 821 等），没有图片路径/资产字段，
     也没有把 Manifest `figures`/`image_assets` 写入 Notebook。
2. `chat_history.db` 的 `notebook_entries` 表没有题目图片/表格资产列，只有
   `question` / `options_json` / `explanation` 等文本列（`user_answer_images_json`
   只用于学生作答图片）。因此当前数据模型本身无法显示题目配图。
3. `web/components/space/question-bank/QuestionCard.tsx`：
   - 题干 `MarkdownRenderer allowHtml={false}`（line 316），选项
     `allowHtml={false}`（line 364）；HTML 表格不会按表格渲染。
   - 解析 `MarkdownRenderer` 未禁 HTML 且自动检测 HTML，但解析中的 `<img>`
     保存为 `imgs/...` 相对路径，Web 端无对应静态资源映射/URL 改写（line 412-425 附近）。
4. Manifest 数据侧：
   - `figures` 字段在部分卷（尤其 `期中复习练习二`、`十月物理统练`）缺失或
     `asset_ref` 为空；`image_assets` 未覆盖 2 个 figure ref；源 Markdown
     的题干区 `<img>` 并不总被 Manifest 结构化为 `figures`。

## 五、建议的后续处理顺序（仅建议，本轮未实施）

1. **先修可恢复的展示链路（最小改动）**：评估在 Notebook 条目中增加题目
   图片资产引用（复用现有 Manifest `figures`/`image_assets` + 现有静态资源
   服务路径），或让 `to_question_bank_items` 保留/转换图片为可访问 URL；
   对 17 条 HTML `<table>` 评估放开题干/选项的受控 HTML（已有 sanitizer /
   `ALLOWED_HTML_TAGS` 支持 table）或把表格转换成 Markdown 表格。
2. **修复上游未绑定的图片元数据**：18 条源图但 figures 为空、20 条含空
   `asset_ref`/缺失 `image_assets`，以及 8 条只引用文字无图源的题，需要回到
   原 PDF/OCR/Manifest 核对，不应在 Notebook 端凭空补图。
3. **修复 `multiple_choice` 类型映射**（152 条）和 id 2132 表格解析损坏；
   这两项可在下一轮小范围修复（含测试）中处理，不影响本轮配图检查结论。
4. 修复后需重新做一次全量投影对账（将配图/表格字段纳入一致性检查），并保留
   原 834 条记录 ID 与历史。

## 六、限制与说明

- 本次仅做只读检查，未修改任何数据库、代码、Manifest 或原始图片/PDF。
- 配图/配表判断基于 Manifest 结构字段 + 源 Markdown 行区间 + Notebook 文本字段；
  “源题干区”按 `material/questions/stem/options/extra_lines` 统计，答案解析区
  单独统计，避免把共享答案表（如答案行的 `<table>`）误算成题目配表。
- 表格/图片数量为条目级去重；同一条目可能含多个图/表（例如 482 个 figure 引用）。
- 前端 HTML 表格行为由 `QuestionCard.tsx` 与 `react-markdown` 默认行为确认；
  解析图片相对路径的 404 为代码/路径分析结论，未启动额外 Web 服务进行浏览器实测。
- 未对 114 条 missing 答案、评分、Task 03 历史结论做重新审查。
