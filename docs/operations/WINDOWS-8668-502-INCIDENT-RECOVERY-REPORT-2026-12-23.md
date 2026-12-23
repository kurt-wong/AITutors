# Windows 8668 502 Incident — Diagnosis and Recovery Report

Date: 2026-12-23 (Asia/Shanghai)
Priority: P0 — Windows `8668` is the sole authoritative production entry.
Scope: read-only diagnosis of the Windows production stack, then restoration using the existing `Infrastructure/scripts/start-aitutors-lan.ps1` per Owner instruction.
Environment changes: **none** (no image upgrade, no Compose edit, no port change, no DB initialization, no volume deletion, no data migration).

## 1. Summary

- The Windows infrastructure stack (`aitutor-infra`: `Aitutor-nginx`, `Aitutor-postgresql`, `Aitutor-minio`, `Aitutor-redis`) remained running and healthy.
- The Windows **host application stack** was missing: QCore Student API (8811), Retrieval (8810), TSC (8820), QCore assets (8812), DeepTutor backend (18010) and frontend (3782) all had no listener; only `8668` (nginx) was listening and returned 502.
- Root cause observed: **external termination/lifecycle of the host application processes**, not a crash trace, not a Windows reboot, not a Docker restart, not OOM/container exit. No positive evidence links it to the NAS P3 drill; timeline overlap alone is not causality.
- Service restored with the existing `start-aitutors-lan.ps1` and Startup entry `AITutors-LAN.cmd`. The final start was executed through Windows Task Scheduler (temporary task, now deleted) so the production processes are not tied to the current DSH session. All health checks pass and production QCore data counts are unchanged.

## 2. Read-only diagnosis findings

### 2.1 Fault state (observed 2026-12-23 09:59–10:01 CST)

- `http://127.0.0.1:8668/api/auth/status` → 502; `8668/` → 502.
- Listening ports: `8668` only (docker backend/wslrelay). `8811`, `8810`, `8820`, `8812`, `18010`, `3782`: no listener.
- Docker Compose project `aitutor-infra` (`Infrastructure/docker-compose.yml`): 4/4 running:
  - `Aitutor-nginx` nginx:1.27-alpine — Up 3 days, `0.0.0.0:8668->80/tcp`, RestartCount 0, ExitCode 0, OOMKilled false.
  - `Aitutor-postgresql` postgres:16.15 — Up 3 days (healthy), `127.0.0.1:55432->5432/tcp`.
  - `Aitutor-minio` — Up 2 days (healthy), `127.0.0.1:59000/59001`.
  - `Aitutor-redis` — Up 3 days (healthy).
- Exited project `aitutor-p1-acceptance` (8 exited containers, 2 days old) and other unrelated projects (`compose`, `daily-stock-analysis`) are not part of the Windows production stack.
- No `python`/`node` host processes for DeepTutor/QCore/Retrieval/TSC/Assets existed.

### 2.2 Timeline (CST, from available evidence)

| Time | Evidence |
|---|---|
| 2026-12-20 08:34:38 | Windows boot (`LastBootUpTime`); no reboot occurred before the incident. |
| 2026-12-21 07:03:20 | Last pre-incident runtime start in `DeepTutor\data\user\runtime\lan-start.log`; started QCore/Retrieval/TSC/Assets/DeepTutor; `LAN entry ready` 07:03:46. |
| 2026-12-21 08:14:00 | Last `status requested: ok=True failures=0` in `lan-start.log`; no later stop/failure entries were logged. |
| 2026-12-22 23:56:52Z (2026-12-23 07:56:52 CST) | Last nginx `GET /api/auth/status` → 200. |
| ~2026-12-23 07:57–08:00 | Read-only snapshot at the start of the NAS continuation observed host ports `8810/8811/8812/8820/18010/3782` still listening (PIDs 17596/21172/37816/32372 etc.). |
| 2026-12-23 07:56:34 | `Xiaomi MiMo.exe` private-pipe broker process started (existing application; unrelated to AITutors). |
| 2026-12-23 09:11:06–09:11:09 | Previous DSH session projection last written; DSH Desktop process tree (re)started. This lies inside the failure window. |
| 2026-12-23 01:49:25Z (09:49:25 CST) | First nginx 502 in log (`/api/auth/status`), followed by repeated 502s for `/` and `/api/auth/status`. |
| 2026-12-23 09:59:44 | Read-only diagnosis: 8668 502, all host app ports closed, infra containers up. |
| 2026-12-23 10:18:04–10:18:28 | Restore via existing startup script through Task Scheduler; all ports up; `LAN entry ready`. |
| 2026-12-23 10:22 | Final verification: all endpoints 200; DB counts unchanged. |

### 2.3 Excluded causes

- **Windows reboot:** no; uptime since 2026-12-20 08:34:38.
- **Docker Desktop/daemon restart:** no; `Aitutor-*` infra containers have `StartedAt` 2026-12-20 and `RestartCount=0`.
- **Container crash/OOM:** no; running containers are healthy, `OOMKilled=false`, `ExitCode=0`.
- **Application crash:** no `Application` error events (IDs 1000/1001/1026) in the window; no crash traceback after startup in `qcore-student-8811.log(.err)`, `retrieval-8810.log(.err)`, `tsc-8820.log(.err)`, `qcore-assets-8812.log(.err)`, or `launcher.log`.
- **Startup script failure:** no new `lan-start.log` entries between 2026-12-21 08:14 and the fault; script did not log a stop/abort.
- **Resource exhaustion:** no event-log/resource evidence of OOM or shutdown; infrastructure remained healthy.

### 2.4 Likely mechanism

The clean disappearance of the entire host-side stack while Docker infrastructure stayed up, with no crash/stop logs, is consistent with **external process termination** of the host stack (for example, a session/job-scoped process tree being closed, or a stop-by-port action).

- `scripts/start-aitutors-runtime.ps1 -Stop` stops processes listening on the shared ports (including 8811, 18010, 3782). Such a stop would produce exactly this symptom. No evidence was found that it was run (PowerShell history has no such command; PowerShell script-block logging is not enabled).
- Restored host processes started directly from the current DSH tool session were confirmed to run in the DSH process/job context; this is a real lifecycle risk for a long-running production stack. The previous long-lived DSH session cache was last written at 09:11:06, inside the failure window; the causal attribution is **not proven**.
- **No evidence links this incident to the NAS P3 drill.** NAS commands targeted NAS paths/containers only; NAS work did not issue Windows stop commands. The time overlap is coincidental on available evidence.
- Attribution is limited by missing OS audit data: process creation/termination auditing (4688/4689) and PowerShell script-block logging are not enabled; no System shutdown/restart or Application crash events exist in the window.

## 3. Restoration actions

1. Verified startup target and prerequisites before any restart:
   - `Infrastructure/scripts/start-aitutors-lan.ps1` exists and uses formal DeepTutor home `D:\Project\AITutors\DeepTutor`, ports 18010/3782, QCore 8811, Retrieval 8810, TSC 8820, Assets 8812, LAN 8668.
   - venv Python, QCore student server, Retrieval server, TSC server, asset server/root/allowlist, `Infrastructure/.env`, `DeepTutor\data\user\settings\auth.json` and Windows User `QCORE_DATABASE_URL` all present.
   - All application ports free; Docker infra healthy.
   - Production QCore baseline recorded (see section 4).
2. Ran the existing `start-aitutors-lan.ps1` (no edits to the script).
   - First run was from the DSH shell; it started successfully but processes inherited the DSH session context. To avoid another session-bound outage, the stack was gracefully stopped and restarted through the existing Startup entry `AITutors-LAN.cmd` (`C:\Users\Kurtw\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\AITutors-LAN.cmd`).
   - Final start was executed via a temporary Windows scheduled task (Interactive current user) that ran the existing Startup command; the task was unregistered immediately after successful startup. This mirrors the normal logon start mechanism without changing any production configuration.
   - WMI `Win32_Process.Create` attempt did not run the script (no log) and is recorded as not used.
3. No database initialization, no container recreation, no volume changes, no Compose/port/image changes. Persistent data was only read.

## 4. Recovery verification

### 4.1 Endpoints and ports (verified after temporary task removal and DSH job cleanup)

| Check | Result |
|---|---|
| `http://127.0.0.1:8668/api/auth/status` | **200** — `{"enabled":true,"authenticated":false,...}` (DeepTutor backend response) |
| `http://127.0.0.1:8668/api/health` | **200** — `ready=true`, checks: temp_directory ok, sqlite_temp_directory ok, session_query ok (`plan=index`) |
| `http://127.0.0.1:8668/chat` | 307 (frontend route alive) |
| `http://127.0.0.1:8811/student/questions?limit=1&offset=0` | **200** |
| `http://127.0.0.1:8810/health` | **200** |
| `http://127.0.0.1:8820/health` | **200** |
| `http://127.0.0.1:18010/api/health` | **200** |
| `http://127.0.0.1:3782/` | 307 |
| Ports 8811 / 8810 / 8820 / 8812 / 18010 / 3782 / 8668 | all listening |
| Docker `aitutor-infra` containers | all running/healthy; unchanged |
| Scheduled task `AITutors-LAN-Restore-Temp` | removed; services stayed up |

DeepTutor was exercised with real requests, not just port probes: `/api/health` returned the readiness payload containing a real SQLite session query (`session unified_1797435542198_6bc7956b: 1 row(s); plan=index`), `/api/auth/status` returned the backend auth JSON via nginx, and backend logs showed the requests. Readiness required several successive probes to pass the warm-up debounce (503 while `"reason":"warming up"` with all checks ok, then 200); this is expected behavior of the readiness probe, not a fault.

### 4.2 Production QCore data (read-only, before vs after restore)

Database `qcore_six_subject_accept_01` on `Aitutor-postgresql`:

| Metric | Before restore | After restore |
|---|---|---|
| `qcore_questions` | 228,506 | 228,506 |
| `qcore_revisions` | 246,164 | 246,164 |
| `qcore_question_instances` | 228,506 | 228,506 |
| `qcore_state_history` | 750,831 | 750,831 |
| `qcore_candidates` | 229,706 | 229,706 |
| `qcore_asset_refs` | 56,276 | 56,276 |

No production QCore data was modified.

## 5. Post-incident controls and open items

1. **Do not start the production host stack from an ephemeral agent/terminal session.** It must be started from the Windows logon Startup item or another persistent mechanism; otherwise closing the session can terminate the processes. (The restored stack was started through the existing Startup item via Task Scheduler, not from DSH.)
2. **Do not run `scripts/start-aitutors-runtime.ps1 -Stop` while the daily production stack is running**; it stops by shared ports and would take down production host services. Consider adding a guard in a future authorized change (not done here).
3. For definitive attribution, enable Windows process creation/termination auditing and PowerShell script-block logging; then re-examine the 07:56–09:49 window. Current available evidence cannot prove the exact terminating process/time.
4. No architectural or startup-manager changes were made. Whether to add a watchdog/auto-restart service for the host stack is an Owner decision.
5. This incident is independent of the NAS P3 acceptance. P3 remains BLOCKED, no production switch, and the prior open decisions (DeepTutor fixed-SHA baseline vs P1 working-tree changes, image-format preprocessing acceptance, independent MinIO object-level reconciliation 621→661) remain pending and must not be treated as resolved by this recovery.
