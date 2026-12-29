# AITutors Runtime Baseline

- Audit: `AITUTORS-PRE-REAL-USAGE-CODEBASE-AUDIT-AND-CLEANUP-01`
- Date: 2026-12-01
- Test runtime: `D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe`
- Do not use the partially repaired system Python for verification.

> **Status 2026-12-13 (Owner decision).** The runtime now has exactly two entries:
> LAN is the daily entry over the formal home (`DeepTutor`, auth on) and
> `scripts/start-aitutors-runtime.ps1` is the automated-verification entry over
> `data_e2e` (auth off). Sections below that describe `data_e2e` +
> `AUTH_ENABLED=false` are the **test profile**, not the daily one. Details:
> [AITUTORS-DEEPTUTOR-RUNTIME-LAYOUT-01.md](<AITUTORS-DEEPTUTOR-RUNTIME-LAYOUT-01.md>).

## 1. Required services

| Service | Repository | Port | Required |
|---|---|---|---|
| QCore Student API | Root `Question Core` | 8811 | yes |
| TSC API | Root `Teaching Script Compiler` | 8820 | yes for match/OCR/lesson generation |
| DeepTutor backend | `DeepTutor` | 18010 | yes |
| DeepTutor web | `DeepTutor/web` | 3782 | yes for browser use |
| QCore asset server | Root `Question Core/strict_adapter/asset_whitelist_server.py` | 8812 | optional for images |
| Interactive Lesson | `Interactive Lesson/` | 8821 | optional, not required for paper loop |

Student entries:

```text
http://127.0.0.1:3782/student/chat
http://127.0.0.1:3782/student/papers
http://127.0.0.1:3782/student/settings
```

Paper Library uses the existing MinIO (`:59000`), PostgreSQL (`:55432`, schema
`aitutors_library`) and Redis services; no new infrastructure is started.
MinIO credentials are read from the gitignored `DeepTutor/.env.paper` by the
canonical launcher.

## 2. Required environment

```powershell
# QCore
$env:QCORE_DATABASE_URL = '<qcore postgres url with dbname>'
$env:QCORE_STUDENT_API_HOST = '127.0.0.1'
$env:QCORE_STUDENT_API_PORT = '8811'

# TSC
$env:TSC_SERVICE_TOKEN = '<token from Teaching Script Compiler/.env.local>'
$env:TSC_BASE_URL = 'http://127.0.0.1:8820'

# DeepTutor
$env:DEEPTUTOR_HOME = 'D:\Project\AITutors\DeepTutor\data_e2e'  # required; use a dedicated dir
$env:TEMP = 'D:\Project\AITutors\DeepTutor\runs\tmp'            # writable SQLite temp
$env:TMP = $env:TEMP
$env:SQLITE_TMPDIR = $env:TEMP
$env:AUTH_ENABLED = 'false'                                     # personal/trusted LAN
$env:QCORE_STUDENT_API_BASE = 'http://127.0.0.1:8811'
$env:TSC_BASE_URL = 'http://127.0.0.1:8820'
$env:TSC_SERVICE_TOKEN = '<same token>'

# Next
$env:DEEPTUTOR_API_BASE_URL = 'http://127.0.0.1:18010'
$env:BACKEND_PORT = '18010'
$env:NEXT_PUBLIC_QCORE_ASSET_BASE = 'http://127.0.0.1:8812'
```

### Critical rule: `DEEPTUTOR_HOME`

- Set: data at `<DEEPTUTOR_HOME>/data/...`.
- Unset: data at `<cwd>/data/...`.
- `DeepTutor/data` is rejected as a runtime home by `validate_runtime_home`.
- The Next config also resolves `data/user/settings` from `DEEPTUTOR_HOME`, not from the checkout root, so frontend and backend read the same settings.
- Stale builds are archived as `web/.next.legacy-20261201`, `web/.next-deeptutor.legacy-20261201` and `web/.next_run.legacy-20261202`; the canonical dist is `web/.next_run`.

## 3. Start

There are two launchers and each has one job (2026-12-13 Owner decision):

| Role | Command | Runtime home | Auth | Ports |
|---|---|---|---|---|
| **Daily use** | `Infrastructure\scripts\start-aitutors-lan.ps1` | `D:\Project\AITutors\DeepTutor` | on (`data/user/settings/auth.json`) | 18010 / 3782 |
| **Automated verification** | `scripts\start-aitutors-runtime.ps1` | `D:\Project\AITutors\DeepTutor\data_e2e` | off | 18010 / 3782 |

Both pin their own runtime home, Next dist, API base and writable temp directory,
so old `.next` builds and the old `:8002` setting cannot leak into the active
process. They share ports and therefore **must not run at the same time**; the
test launcher refuses to start when a port is busy.

Daily:

```powershell
$env:QCORE_DATABASE_URL = '<qcore postgres url with dbname>'
powershell -NoProfile -ExecutionPolicy Bypass -File Infrastructure\scripts\start-aitutors-lan.ps1
```

Automated verification:

```powershell
$env:QCORE_DATABASE_URL = '<qcore postgres url with dbname>'
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1 -Preflight   # check only
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1              # test stack
```

The launchers start the Python and Node processes hidden; do not close their
windows as a way to stop the stack. Stop:

```powershell
# daily stack
deeptutor stop --home "D:\Project\AITutors\DeepTutor"

# automated-verification stack
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1 -Stop
```

Details: `docs/architecture/RUNTIME-ISOLATION-AUDIT.md` (historical audit) and
`docs/architecture/AITUTORS-DEEPTUTOR-RUNTIME-LAYOUT-01.md` (current layout).

The manual commands below are **reference only**; do not use them as a second
startup path.

### Reference-only manual launch

```powershell
$py = 'D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe'

# QCore
$env:QCORE_STUDENT_API_HOST='127.0.0.1'
$env:QCORE_STUDENT_API_PORT='8811'
$env:PYTHONPATH='D:\Project\AITutors\Question Core'
Start-Process $py -ArgumentList '-m','strict_adapter.student_api_server' `
  -WorkingDirectory 'D:\Project\AITutors\Question Core'

# TSC
$env:TSC_SERVICE_TOKEN='<token>'
$env:PYTHONPATH='D:\Project\AITutors\Teaching Script Compiler'
Start-Process $py -ArgumentList 'run_tsc_server.py','--port','8820' `
  -WorkingDirectory 'D:\Project\AITutors\Teaching Script Compiler'

# DeepTutor backend
$env:DEEPTUTOR_HOME='D:\Project\AITutors\DeepTutor\data_e2e'
$env:TEMP='D:\Project\AITutors\DeepTutor\runs\tmp'
$env:TMP=$env:TEMP
$env:SQLITE_TMPDIR=$env:TEMP
$env:AUTH_ENABLED='false'
$env:QCORE_STUDENT_API_BASE='http://127.0.0.1:8811'
$env:TSC_BASE_URL='http://127.0.0.1:8820'
$env:TSC_SERVICE_TOKEN='<token>'
$env:PYTHONPATH='D:\Project\AITutors\DeepTutor'
Start-Process $py -ArgumentList '-m','uvicorn','deeptutor.api.main:app','--host','127.0.0.1','--port','18010' `
  -WorkingDirectory 'D:\Project\AITutors\DeepTutor'

# DeepTutor web
$env:DEEPTUTOR_API_BASE_URL='http://127.0.0.1:18010'
$env:BACKEND_PORT='18010'
$env:AUTH_ENABLED='false'
$env:NEXT_PUBLIC_API_BASE='http://127.0.0.1:18010'
$env:NEXT_PUBLIC_AUTH_ENABLED='false'
$env:NEXT_PUBLIC_QCORE_ASSET_BASE='http://127.0.0.1:8812'
$env:DEEPTUTOR_NEXT_DIST_DIR='.next_run'
Start-Process 'C:\Program Files\nodejs\node.exe' `
  -ArgumentList 'node_modules/next/dist/bin/next','dev','-p','3782' `
  -WorkingDirectory 'D:\Project\AITutors\DeepTutor\web'
```

## 4. Health / smoke

```powershell
Invoke-WebRequest http://127.0.0.1:8820/health
Invoke-WebRequest http://127.0.0.1:18010/api/auth/status
Invoke-WebRequest 'http://127.0.0.1:8811/student/questions?limit=1'
Invoke-WebRequest http://127.0.0.1:3782/learning/practice/qcore
```

Verified smoke result:

- QCore list/detail: 200, same `question_id/revision_id`.
- DeepTutor proxy detail: 200, same IDs, answer count > 0.
- Worksheet: 200; PDF: 200, `%PDF-`.
- TSC catalog: 200, 169 questions; bundle: 200.
- Browser page: 169 questions; answer reveal works.

## 5. Stop

```powershell
foreach ($p in 8811, 8820, 18010, 3782) {
  Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
}
```

Verify all four ports are no longer listening.

## 6. Data locations

| Data | Location |
|---|---|
| QCore official DB | `QCORE_DATABASE_URL` (currently `qcore_six_subject_accept_01` for verification) |
| DeepTutor runtime | `<DEEPTUTOR_HOME>/data` |
| DeepTutor chat DB | `<DEEPTUTOR_HOME>/data/user/chat_history.db` |
| Mastery DB | `<DEEPTUTOR_HOME>/data/user/workspace/learning/mastery/mastery.sqlite3` |
| Worksheet PDFs | `<DEEPTUTOR_HOME>/data/worksheets` |
| Paper sheet pages | `<DEEPTUTOR_HOME>/data/paper_sheets` |
| Unknown question photos | `<DEEPTUTOR_HOME>/data/photo_unknown` |
| QCore knowledge map | `Question Core/data/knowledge_map/question_knowledge_v1.jsonl` |
| TSC script cache | `Teaching Script Compiler/data/scripts/**/script.json` |

Historical `DeepTutor/data/...` artifacts are retained but not automatically used when `DEEPTUTOR_HOME` is set.

## 7. Common startup failures

1. `DEEPTUTOR_HOME` unset → writes to `<cwd>/data`; set it explicitly.
2. `DEEPTUTOR_HOME=DeepTutor/data` → rejected by `validate_runtime_home`.
3. `TSC_SERVICE_TOKEN` missing → `/api/search/text` and `/api/search/photo` return 503.
4. QCore DB env missing/mismatch → Student API cannot start or serves the wrong dataset.
5. Stale Next dev bundle → browser keeps old `NEXT_PUBLIC_API_BASE` (often `:8002`) and shows draft/session errors. Start with a fresh `DEEPTUTOR_NEXT_DIST_DIR=.next_run` and explicit `NEXT_PUBLIC_API_BASE=http://127.0.0.1:18010`; close old browser tabs.
6. `C:\Users\<user>\AppData\Local\Temp` is not writable → SQLite queries that need a temp file fail with `unable to open database file`, especially image/message lineage. Set `TEMP`, `TMP` and `SQLITE_TMPDIR` to a writable project directory such as `D:\Project\AITutors\DeepTutor\runs\tmp` before starting DeepTutor.
7. `psycopg2` missing → use `DeepTutor/.venv` (it has `psycopg2-binary` installed).
6. Next dev cannot spawn under constrained sandbox/low-integrity shell → start as a normal user process with a writable cwd.
7. Port already in use → stop the old process and verify ownership/working directory before restart.

## 8. Git baseline at audit

- Root: `d6b6c4285` (start), branch `main`, `origin/main`.
- DeepTutor: `333dc859d`, branch `aitutor/deeptutor-integration`, `fork`.
- Preprocessing: `3a5e822`, `origin/main`; worktree has pre-existing modifications, not pushed.
- Root gitlink: DeepTutor `333dc859d`; Preprocessing `3a5e822`.

## 9. Do not use

- Temporary `C:\Windows\Temp\run_tsc_8820.py` (superseded by `run_tsc_server.py`).
- `DeepTutor/data` as runtime home.
- Legacy `qid-map-g4` as identity source.
- Any V3 consumer/import as a formal Preprocessing path.
- Test/audit directories as production data.
