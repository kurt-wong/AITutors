# Runtime Isolation Audit

- Date: 2026-12-01
- Scope: AITutors active runtime, DeepTutor frontend/backend, TSC, asset server, lesson player
- Goal: keep the active flow on one runtime home, one Next build, one port set, and one temp directory; isolate legacy caches/pipelines without deleting source or user data

> **Superseded in part, 2026-12-13 (Owner decision).** The single-entry policy
> below was replaced by a two-entry one: **LAN is the daily entry over the formal
> home (`DeepTutor`, auth on)** and `scripts/start-aitutors-runtime.ps1` is the
> **automated-verification entry over `data_e2e`** (auth off). Operating rules
> 1, 3 and 5 at the end of this document are marked accordingly. Current layout:
> [AITUTORS-DEEPTUTOR-RUNTIME-LAYOUT-01.md](<AITUTORS-DEEPTUTOR-RUNTIME-LAYOUT-01.md>).

## 1. Active runtime

As audited on 2026-12-01, the only supported start entry was:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1
```

*(2026-12-13: that launcher is now the automated-verification entry over
`data_e2e`; daily use starts through
`Infrastructure\scripts\start-aitutors-lan.ps1` over `DeepTutor`. Both are
supported, for different jobs — see the layout document.)*

Stop (for the launcher above):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1 -Stop
```

| Component | Active path | Port |
|---|---|---|
| QCore Student API | `Question Core/strict_adapter/student_api_server.py` | 8811 |
| TSC | `Teaching Script Compiler/run_tsc_server.py` | 8820 |
| DeepTutor backend | `DeepTutor/deeptutor/api/main.py` via uvicorn | 18010 |
| DeepTutor web | `DeepTutor/web` with `DEEPTUTOR_NEXT_DIST_DIR=.next_run` | 3782 |
| Asset server | `Question Core/strict_adapter/asset_whitelist_server.py` | 8812 |
| Interactive Lesson | `Interactive Lesson` Vite | 8821 |

Runtime home:

```text
D:\Project\AITutors\DeepTutor\data_e2e
```

Runtime temp:

```text
D:\Project\AITutors\DeepTutor\runs\tmp
```

## 2. Interference found and isolated

### 2.1 Stale Next build caches

The web directory contained three independent builds:

| Directory | Size | Old state | Decision |
|---|---:|---|---|
| `.next` | 6.2 GB | mtime 2026-12-01 00:08 | renamed to `.next.legacy-20261201` |
| `.next-deeptutor` | 1.35 GB | mtime 2026-11-07 | renamed to `.next-deeptutor.legacy-20261201` |
| `.next_run` | 1.43 GB | old audit build | renamed to `.next_run.legacy-20261202`; a fresh `.next_run` was compiled for the current process |

The stale directories were **moved, not deleted**. The canonical launcher always sets `DEEPTUTOR_NEXT_DIST_DIR=.next_run`, so a default `next dev` cannot pick up the old build.

### 2.2 Frontend read the checkout-root data directory

`DeepTutor/web/next.config.js` previously derived settings from:

```text
DeepTutor/data/user/settings
```

even when the backend ran with:

```text
DEEPTUTOR_HOME=DeepTutor/data_e2e
```

The historical `DeepTutor/data/user/settings/system.json` contains `backend_port: 8002`. That produced a split-brain frontend: page served on 3782, client API base still pointing at old 8002, with draft/session errors.

Fix:

```js
const RUNTIME_HOME = process.env.DEEPTUTOR_HOME || path.resolve(__dirname, "..");
const SETTINGS_DIR = path.resolve(RUNTIME_HOME, "data", "user", "settings");
```

With `DEEPTUTOR_HOME` set, frontend settings now come from the same home as the backend. The canonical launcher additionally sets an explicit `NEXT_PUBLIC_API_BASE=http://127.0.0.1:18010`.

### 2.3 SQLite temp directory

The Windows profile temp directory was not writable:

```text
C:\Users\Kurtw\AppData\Local\Temp
```

SQLite needed a temp file for message JOIN/ORDER BY queries, which surfaced as:

```text
unable to open database file
```

This was not database corruption. The canonical launcher sets:

```text
TEMP, TMP, SQLITE_TMPDIR = D:\Project\AITutors\DeepTutor\runs\tmp
```

### 2.4 Old ports and manual launch paths

- `8001` and `8002` are not listening.
- The canonical launcher does not reference either port.
- Old `DeepTutor/scripts/start_web.py`, `start_backend.bat` and `deeptutor start` are **not** the AITutors canonical path; they may use their own dist/port defaults.
- The temporary `C:\Windows\Temp\run_tsc_8820.py` is not used; the formal entry is `Teaching Script Compiler/run_tsc_server.py`.

### 2.5 Duplicate React trace keys

Trace rows used only `callId` as the React key. A repeated tool call ID in one turn produced:

```text
Encountered two children with the same key, 'm5'
```

The key now includes the row index, so duplicate call IDs remain renderable without a React identity collision. This is a display fix, not a data change.

## 3. Legacy inventory

These are intentionally **outside** the active flow:

| Item | Status |
|---|---|
| `DeepTutor/web/.next.legacy-20261201` | archived old dev build; not referenced |
| `DeepTutor/web/.next-deeptutor.legacy-20261201` | archived old production build; not referenced |
| `DeepTutor/data/` | historical runtime data; not used when `DEEPTUTOR_HOME` is set |
| `DeepTutor/data/user/settings/system.json` (`backend_port: 8002`) | historical setting; ignored by canonical env |
| `ARCHIVE/` | old AITutors/Preprocessing clones; not referenced |
| `_dsh/`, `_dsh_tmp/`, `_dsh_review/`, `_recovery/`, `_acl_reports/` | audit/recovery/eval material; not referenced |
| Preprocessing V3 code/docs/tests | not imported by active producer path |
| `Preprocessing` pre-existing dirty worktree | retained; not reset/committed |
| Old QCore test/migration dirs | retained; not imported by Student API |

No legacy source or user data was deleted in this isolation pass.

## 4. Verification

After the canonical restart:

```text
8811 QCore          up
8820 TSC            up
18010 DeepTutor     up
3782 Next           up
8812 asset          up
8821 lesson         up
8001 / 8002         down
```

HTTP checks:

```text
/chat                         200
/api/auth/status              200 (through 3782)
/api/sessions                 200 (through 3782)
/student/questions?limit=1    200 (QCore 8811)
/health                       200 (TSC 8820)
```

The current Next process uses `.next_run`; the archived builds are not in the path.

## 5. Operating rules

1. ~~Start only through `scripts/start-aitutors-runtime.ps1`.~~ *(superseded 2026-12-13:
   daily use starts through `Infrastructure\scripts\start-aitutors-lan.ps1`; that
   script is the automated-verification entry and uses `data_e2e`.)*
2. Do not run `next dev` from `web/` without `DEEPTUTOR_NEXT_DIST_DIR=.next_run` and the API base/temp environment.
3. ~~Do not point the frontend at `DeepTutor/data` while the backend uses `data_e2e`.~~ *(superseded 2026-12-13:
   the daily stack deliberately serves `DeepTutor/data`; the test stack deliberately serves
   `data_e2e`. What still holds: never mix them in one stack, and never run both at once.)*
4. Do not use `C:\Users\...\Temp` for SQLite until its ACL is repaired.
5. ~~Treat `data_e2e` as the current isolated runtime home; do not treat `DeepTutor/data` as active.~~ *(superseded 2026-12-13:
   `DeepTutor/data` is the daily/formal home again; `data_e2e` is the test home.)*
6. Keep legacy caches/archives as evidence until the Owner explicitly authorizes removal.
7. Do not mix Preprocessing's pre-existing dirty worktree into runtime isolation commits.
