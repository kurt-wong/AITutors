# AITutors Owner Charter

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Owner decision reference: AITUTORS-PROJECT-AUTHORITATIVE-BASELINE-UNIFICATION-AND-RUNTIME-RESTORATION-01 (2026-12-23); Owner P1 comprehensive review (2026-12-23, OD-23); Owner final confirmation OD-24 (2026-12-23)
- Supersedes: none. `AGENTS.md` remains active Agent execution hard rules; its 2026-12-23 limited source-format wording amendment is recorded in OD-24/`P1_FINAL_CLOSEOUT_REPORT.md`.
- Scope: project purpose, roles, principles, environment posture, authorization/stop conditions, rule hierarchy and decision discipline; not module implementation details.

## 1. Purpose

AITutors is a tutoring system whose authoritative question content is maintained by Question Core (QCore), whose source material is preserved by Preprocessing, whose student interaction is provided by DeepTutor, whose teaching-material and knowledge retrieval is provided by LML and Retrieval, whose photo/question processing and compilation is provided by Teaching Script Compiler (TSC), and whose operations are supported by Assets, Runner, Gateway and other services.

The project must become:

1. **Reproducible from formal GitHub code** — every production build traceable to repository SHAs, a clean build context and an image.
2. **Reliable in production** — Windows 8668 is the only authoritative production entry; production service lifetime must not depend on a DSH/agent session.
3. **Independent where required** — Windows and NAS share a code baseline but keep separate runtime configuration, databases, object storage and user/test data.
4. **Traceable in knowledge** — Owner decisions, architecture rules, implementation evidence and open issues are identifiable without depending on a single chat transcript.
5. **Protective of history and data** — no deletion or rewrite before purpose, dependency and rollback conditions are known.

This Charter states rules, not implementation details. Module and operation details belong in the documents named in §6.

## 2. Roles and decision authority

| Role | Responsibility | Cannot do |
|---|---|---|
| **Owner** | Final decision authority; confirms core rules, authorizes high-risk actions, accepts project state | Delegated to an agent |
| **DSH** | Main executor: investigation, implementation within authorized scope, testing, build/deploy execution, evidence, unified reports | Self-approve business rules, self-sign acceptance, expand authority |
| **MIMO** | Independent read-only reviewer: historical/decision reconciliation, architecture/data-boundary and evidence review, independent tests, clear verdict vocabulary | Replace Owner decision, merely repeat DSH, treat unverified matters as verified |
| **ChatGPT** | Assists Owner in integrating DSH/MIMO reports, identifying conflicts and preparing stage decisions | Become an authority independent of Owner |

A technical suggestion by DSH, MIMO, ChatGPT or any other agent is not an Owner decision. MIMO's `ACCEPTED`, `PASS` or recommendation is not an Owner decision. Only Owner direction/approval makes a rule or change authoritative.

## 3. Non-negotiable principles

- **A. Protect first, organize later.** Do not delete or rewrite historical code, documents, databases, backups, images or deployment assets before their purpose, dependencies and rollback conditions are established.
- **B. Authority before implementation.** Implementation facts do not create business rules. Existing code does not become approved architecture because it exists.
- **C. Unify code and contracts; do not force-unify environments and data.** GitHub, Windows and NAS should share a code baseline; their databases, configuration, credentials, business data and environment-specific assets remain independent.
- **D. Solve real runtime problems; do not stall in governance.** After the minimal core rules and document architecture are agreed, proceed to code integration, architecture repair and real runtime acceptance. Do not require all history or all module documentation to be rewritten first. P2 is not an absolute prerequisite for low-risk read-only investigation of a known production-reliability issue (for example Windows lifecycle) from P0/P1; implementation still requires separate explicit authorization.
- **E. High-risk change must be traceable, verifiable and reversible.** No deletion or production change on the grounds of “seems unused”, “already on GitHub”, “container stopped” or “directory is large”.
- **F. Real business paths decide acceptance.** Container health, HTTP 200 and unit tests are evidence, not final acceptance. Student question query, learning interaction, data processing and related real flows must work.

## 4. Current environment posture

- **Windows** under `D:\Project\AITutors\`: current **only authoritative production**; `8668` is the sole authoritative access entry. Windows formal QCore data, LML, DeepTutor user data, MinIO objects, original source material and valid backups are protected.
- **NAS** under `/volume1/AITutor/` only: independent candidate environment. The P3 Candidate (`aitutor-production`, 18687) remains **BLOCKED**. No production switch is authorized by this Charter or by any P3 repair/build.
- No agent may treat a task's final objective as blanket authorization for deletion, migration, deployment or production change.

## 5. Authorization, protected objects and stop conditions

The following require explicit Owner authorization before the corresponding operation:

1. Deleting/moving/overwriting formal assets or protected data, or cleaning historical evidence.
2. Modifying production data, schema, Compose/config, image, port or Windows system-level setting.
3. Changing Windows 8668 as the authoritative production entry or switching NAS to production.
4. Cross-environment copying, overwriting or merging of formal business data.
5. Accessing NAS paths outside `/volume1/AITutor/` or using privileged/host-network/Docker-socket boundary bypasses.
6. Enabling global Windows audit/security changes or installing system-level services.
7. Paid LLM/OCR calls without an approved budget/authorization.
8. Any operation whose result would alter question semantics or Admission rules.

Stop and submit to Owner if: formal data and backup disagree; historical Owner decisions materially conflict; a change would alter question semantics/Admission; formal schema or irreversible migration is needed; a protected asset might be deleted; or an action exceeds the authorized environment/scope.

## 6. Rule hierarchy and document entry points

**Owner-approved precedence (2026-12-23, OD-24):**

1. **Owner direct instruction/decision** — including the current task instruction; every material decision is recorded in the Owner Decision Register.
2. **Owner-approved project rules** — `OWNER_CHARTER.md` + `OWNER_DECISION_REGISTER.md`.
3. **`AGENTS.md`** — mandatory Agent execution hard rules (P0 source fidelity, OCR_SOURCE_ERROR, memory protocol, root cleanliness, OCR-token handling). It remains active; any amendment requires an explicit Owner decision with scope and effective time; no general architecture document may silently modify an AGENTS.md hard rule.
4. Owner-approved domain / architecture / preprocessing / data / operations rule documents.
5. Module documents, development norms and runbooks.
6. Historical reports, audits, Agent Memory and experience records.

**AGENTS.md and conflicts:** `AGENTS.md` remains mandatory. Its 2026-12-23 limited source-format wording amendment is recorded in OD-24 and `P1_FINAL_CLOSEOUT_REPORT.md`. Any further AGENTS.md change requires an explicit Owner decision, scope and effective time. No general architecture document may indirectly or silently change AGENTS.md hard rules. Where AGENTS.md and an Owner-approved rule conflict, record both and submit to Owner; an agent must not silently select one.

For task execution, read `AGENTS.md` and the current task instruction first for mandatory execution constraints; then this Charter and the Decision Register, the Document Authority policy, the relevant domain/operations documents, the Open Issues Register and history index, and `.agents/memory/MEMORY.md` (index, not fact source). A historical report may be the only evidence for a decision or defect; preserve it and cite it, but it does not override a current Owner rule. If two current documents conflict, record both and submit the conflict to Owner; an agent must not silently select one.

## 7. Decision and status discipline

- Every material rule should have a decision ID in the Owner Decision Register, or be explicitly marked as a verified implementation fact.
- Use the vocabulary in `DOCUMENT_AUTHORITY_AND_CHANGE_POLICY.md`: `IMPLEMENTED`, `TARGET`, `OPEN`, and authority/status labels.
- Accepted implementations remain valid evidence even when later work is planned; do not reopen closed tasks without new evidence and Owner direction.
- Limitations attached to an acceptance remain part of that acceptance. Do not drop them when summarizing.
- This Charter was formally confirmed by Owner on 2026-12-23 (OD-24). Future changes follow `DOCUMENT_AUTHORITY_AND_CHANGE_POLICY.md` and require Owner approval.
