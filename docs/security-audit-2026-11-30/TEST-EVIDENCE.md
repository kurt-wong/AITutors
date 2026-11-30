# 测试与验证证据

## Verification scope（统一口径）

| 层级 | 含义 | 本轮状态 |
|---|---|---|
| `unit` | pytest/vitest 单元、源码契约 | 已执行 |
| `isolated_integration` | TestClient、隔离 PG、临时目录重跑、隔离认证实例 | 已执行（见各 Finding） |
| `contract` | 跨服务 wire-format 契约 | SEC-02 已执行 |
| `production` | 真实生产部署认证/外部暴露面/生产数据 | **NOT_VERIFIED（全部 Finding）** |

`findings.json` 的每个 Finding 都带 `verification_scope`，其中 `production` 固定为 `NOT_VERIFIED`；`FIXED_AND_TESTED` 只表示前两层，不等于生产安全关闭。

## 0. 补全轮（2026-11-30 晚）

- SEC-06 隔离 PostgreSQL：`QCORE_TEST_DATABASE_URL` 指向专用测试库 `qcore_answer_fidelity_03_pgtest`，运行 `test_pg_state_history.py`，**22 passed**；含非法迁移拒绝、并发审批竞争、失败回滚。
- SEC-05 隔离 PostgreSQL：`test_student_api_query_count.py`，固定 `limit=2` 时增加总题数不改变 SQL 次数，**1 passed**。
- SEC-04 残留：`batch_convert_pdf.py` 图片下载会话已改为 `verify=True`（或 `OCR_CA_BUNDLE`）；Preprocessing 静态 TLS guard **1 passed**，扫描 4 个 OCR 入口均无 `verify = False`。
- FUNC-02：新增 `chapter_guards.py` 纯函数与测试，覆盖显式区间、topic 不作为父级、短名称不误配长块，**2 passed**。
- FUNC-01：`verified_content_origin` 守卫测试通过；TOC 起点跳过仍在 `chapter_build.py`，完整 LLM/OCR 生成未重跑。
- FUNC-03：多实例顺序不变性测试通过。
- SEC-05：分页参数与 `one_reader` 路径测试通过。
- SEC-02：新增 DeepTutor mint → QCore verify 跨服务契约测试，**2 passed**。
- SEC-01：启动隔离认证实例（`DEEPTUTOR_HOME` 临时目录、端口 18003、`AUTH_ENABLED=true`），注册/登录取得真实 `dt_token`；Next 帮助函数对真实后端：真实 Cookie 放行、伪造 Cookie 401，**2 passed**。实例已停止；现有 8002 未修改。
- SEC-03：补齐 DeepTutor 运行时依赖（`defusedxml`、`python-jose`、`loguru`）后真实导入 `practice` router；FastAPI TestClient 验证 AUTH 关闭 403、learner 403、admin 200，**3 passed**；静态 AST 契约 **1 passed**。
- SEC-02：practice 代理集成测试验证“无提交不签发、有提交才带 `X-QCore-Submission-Token`”，**2 passed**；另有 QCore mint/verify 跨服务契约 **2 passed**。
- FUNC-01：`chapter_build` 隔离重跑测试使用真实数学章节/页面 + 合成模型输出，写入 `tmp_path`，验证不产出目录页节点、`source_transcription` 不被默认保留，**1 passed**。
- SEC-09：清理逻辑提为模块级函数，新增“过期删除、运行中保留、幂等”测试，**1 passed**；TSC 全量 **66 passed**。
- Preprocessing 守卫：chapter 3 + TLS 1 + isolated build 1 = **5 passed**；全量套件另有 16 个既有数据/锚点失败，未计为通过。

执行日期：2026-11-30；Python 3.12；Node.js（DeepTutor web 本地 node_modules）。

## 1. QCore

### 1.1 strict_adapter

命令：

```powershell
python -m pytest -q "Question Core/tests/strict_adapter" --disable-warnings
```

结果：

```text
1 failed, 466 passed in 9.09s
```

失败项：`test_q14_attribution.py::test_ambiguous_evidence_is_explicitly_unattributed`。
该测试文件与 `figure_attribution` 均**未被本轮修改**（`git diff` 无该文件），属基线既有失败；本轮未将其计为通过。
新增/修改的 `test_student_api.py` 全部通过（15 passed），其中新增“客户端 `submitted=true` 不是证明、合法 HMAC token 才返回答案”。

### 1.2 PostgreSQL 集成测试

已执行 SEC-06 相关隔离测试：`test_pg_state_history.py` 使用专用测试库 `qcore_answer_fidelity_03_pgtest`，**22 passed**（含并发审批、失败回滚、非法迁移拒绝）。其余 integration 套件在 fixture 数据上存在既有 `input_contract_gap`（Q8 缺 `sub_questions`），与本轮状态机修改无关，未继续扩展。

SEC-06 的 repository 迁移强制已通过隔离 PG 运行时验证。SEC-05 另有 `test_student_api_query_count.py` 在该库验证列表 SQL 次数不随总题数增长，**1 passed**。

## 2. Teaching Script Compiler

```powershell
python -m pytest "Teaching Script Compiler/tests" --disable-warnings
```

```text
66 passed in 1.49s
```

覆盖：health 不再泄漏内部字段、OCR 客户端默认证书验证、lesson token 必须带 revision_id、缺少服务令牌 fail-closed、上传/搜索既有安全测试。

## 3. DeepTutor web（SEC-01）

```powershell
cd DeepTutor/web
node ./scripts/typecheck.mjs          # exit 0
npx eslint app/api/qcore-teach lib/qcore-teach/require-auth.ts   # exit 0
npx vitest run tests/qcore-teach-auth.spec.ts
```

```text
Test Files 1 passed (1)
Tests 4 passed (4)
```

新增测试覆盖：

- 无 cookie → 401；
- AUTH 关闭且无显式 allow → 401（fail closed）；
- 后端拒绝 cookie → 401；
- 后端确认 cookie → 放行。

## 4. DeepTutor Python（SEC-03 / SEC-02 proxy）

```powershell
python -c "from deeptutor.api.routers.practice import router"
```

结果：安装 `defusedxml`、`python-jose`、`loguru` 后成功导入 `practice` router（17 routes）。新增两个 TestClient 集成测试：`test_practice_acceptance_auth.py`（3 passed）与 `test_practice_submission_proxy.py`（2 passed）。

SEC-03 权限与 SEC-02 代理均已在真实导入的 router 上完成 TestClient 验证。

## 5. 编译检查

```powershell
python -m py_compile student_api.py student_api_server.py repository.py api.py config.py ocr_client.py chapter_build.py assemble_chapter.py practice.py
```

```text
compile ok
```

## 6. V0.1-usable 基线保护

- `v0.1_usable/manifest.json` SHA-256（本轮前后）：`56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea`，未变化。
- 本轮未对 `v0.1_usable/` 执行写入；FUNC-01 修复只在 `v0.1_chapter` 生产脚本与测试文档中。
- `v0.1_final/`、`v0.1_complete/` 未修改。

## 7. 未执行 / 环境限制

- PostgreSQL 运行了 SEC-06 state-history 与 SEC-05 查询次数测试；其余 integration 套件受既有 fixture `input_contract_gap` 阻断，未继续。
- SEC-01 已用隔离认证实例完成真实登录 Cookie 正负向测试；未启动完整 Next 前端 + FastAPI 组合服务。SEC-02/03 用 FastAPI TestClient 导入真实 router。
- 未做线上/反向代理探测（部署事实缺失，见 `DEPLOYMENT-VALIDATION.md`）。
- 未对生产数据执行迁移/清理。
