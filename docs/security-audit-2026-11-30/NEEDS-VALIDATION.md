# Needs validation — deployment facts required

> Owner decision (2026-11-30): accepted under the personal single-user, trusted-LAN baseline. These items are **not** treated as confirmed vulnerabilities and are **not** blockers for the Source + Isolated-Test baseline. They remain outside `Production Security Verified`; no external probing will be performed. Reopen only if the triggers in `SECURITY-BASELINE.md` occur.

These items are source-observed but cannot be assigned a confirmed severity without the deployed topology. Do not treat them as confirmed vulnerabilities until validated.

## NV-01 — Auth disabled by default + permissive CORS

**Source facts**

- `DeepTutor/deeptutor/api/main.py:95-100`: when auth is disabled (default), CORS uses `allow_origin_regex = r"https?://.*"` and credentials mode is permissive.
- `DeepTutor/web/proxy.ts:82`: when `AUTH_ENABLED` is false, the web auth gate is skipped entirely.
- `DeepTutor/compose.yaml:161-163`: the frontend port is bound to `127.0.0.1` by default, which limits network exposure.

**Why it matters**

If the web origin is exposed through a reverse proxy, LAN, or port-forward while auth is disabled, SEC-01 and SEC-03 become **unauthenticated** exposures (answers, unpublished candidates), not just auth bypass.

**Validation**

1. From a host outside the machine, `curl -i http://<web-origin>/api/qcore-teach/search-text -X POST -d '{"text":"test"}'`.
2. `curl -i http://<web-origin>/api/question-notebook/practice/qcore-acceptance/proxy/student/questions`.
3. Check env: `DEEPTUTOR_AUTH_ENABLED`, `AUTH_ENABLED`, reverse-proxy public routes.
4. If either returns data without a valid session, raise SEC-01/SEC-03 to critical and fix immediately.

## NV-02 — Internal service tokens over plain HTTP

**Source facts**

- `DeepTutor/web/lib/qcore-teach/server-config.ts:34-39`: TSC base defaults to `http://127.0.0.1:8820`.
- `DeepTutor/deeptutor/api/routers/practice.py:202`: QCore Student API base defaults to `http://127.0.0.1:8811`.
- `Teaching Script Compiler/tsc_compiler/api.py:203-208`: `X-TSC-Token` is the only gate.

**Why it matters**

The TSC service token and QCore internal token are bearer secrets. On loopback they are not network-exposed; if any service is moved to another host, a LAN attacker can sniff and replay them.

**Validation**

1. Inspect deployment env for `TSC_BASE_URL` and `QCORE_STUDENT_API_BASE`; any non-loopback value crosses a host boundary.
2. Check whether services share a Docker network or host and whether TLS/mTLS terminates in front.
3. If cross-host: move to TLS, Unix socket, or a service mesh; do not send bearer tokens over cleartext.

## Coverage gaps (not vulnerabilities)

- DeepTutor upstream (HKUDS/DeepTutor, ~30k Python files) was not audited line-by-line; only AITutors integration surfaces.
- Strict Adapter `mapper.py` (~4.4k lines) was reviewed selectively; a full line audit is a separate task.
- No dynamic testing/pen-test was performed; all findings are source-verified, not runtime-exploited.
- No expert review of question/answer content correctness.
