# Document Authority and Change Policy

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Applies to: project rules, architecture, domain, preprocessing, data authority, operations and historical records.
- This policy defines authority and change control; it does not itself mark any existing or new document as approved.

## 1. Principle

There must be **one authoritative source per current rule**, plus traceable historical evidence. A document's existence, thickness or age does not make it authoritative. Only Owner approval, in the recorded scope, does.

Code/runtime facts are evidence used to correct documentation, but code does not silently determine business rules. When current code and an authoritative rule disagree, record the conflict and submit it to Owner; do not choose a version silently.

## 2. Authority hierarchy (Owner-approved 2026-12-23, OD-24)

| Level | Source | Binding for | Notes |
|---|---|---|---|
| 1 | Owner Direct Instructions | All agents and phases | Controls even before recording; every material decision is recorded in the Owner Decision Register with an ID. |
| 2 | Owner-approved `OWNER_CHARTER.md` + `OWNER_DECISION_REGISTER.md` | Project purpose, roles, principles, authority, protected boundaries, decision index | Owner-approved 2026-12-23 (OD-24). |
| 3 | `AGENTS.md` | Mandatory Agent execution hard rules: P0 source fidelity, OCR_SOURCE_ERROR, memory protocol, root cleanliness, OCR-token handling | Active. Any amendment requires an explicit Owner decision, scope and effective time; no general architecture document may silently change an AGENTS.md hard rule. |
| 4 | Owner-approved domain/architecture/data/preprocessing/operations rule documents | Their declared scope | Must reference Owner decision IDs or explicit verified implementation facts; must not silently override Levels 1–3. |
| 5 | Module documents, development norms and runbooks | The module/operation they name | Updated when the module/operation changes. |
| 6 | Historical reports, audits, test evidence, Agent Memory and experience records | Historical evidence only | Never a current rule; useful for provenance, failure history and unrecovered decisions. |

Owner decisions are made by Owner in a task instruction, written ruling or other recorded Owner communication. DSH implementation choices, MIMO verdicts, ChatGPT analyses and old reports are **not** Owner decisions; they may be evidence, recommendations or accepted-task records.

Precedence and reading order are separate: an Agent should read `AGENTS.md` and the current task instruction first for mandatory execution constraints; conflicts are resolved using the order above. `AGENTS.md` remains mandatory and its 2026-12-23 source-format wording amendment is recorded in OD-24/`P1_FINAL_CLOSEOUT_REPORT.md`.

Resolved wording alignment: prior (pre-restructure) `AGENTS.md` §1 previously used “original PDF” as shorthand, while Owner review 2026-12-23 (OD-01/OD-13) clarified **original source files** including PDF, DOC, DOCX, JPG, TIFF and BMP. The limited Owner-authorized amendment of 2026-12-23 aligned that wording; no other AGENTS.md rule was changed. Future AGENTS.md amendments require explicit Owner decision, scope and effective time.

## 3. Mandatory document metadata (for new and revised rule documents)

Each current rule document must declare:

- **Status:** `PROPOSED` / `ACTIVE` / `ACCEPTED` / `ACCEPTED WITH LIMITATIONS` / `SUPERSEDED` / `REVOKED` / `OPEN`.
- **Authority class:** `AUTHORITATIVE` (Owner-approved current rule), `CURRENT IMPLEMENTATION` (describes verified current behavior), `OPERATIONAL`, `HISTORICAL`, `TARGET` (direction not implemented), or `PROPOSED`.
- **Owner decision references** (IDs) or the statement that the content is a proposal/technical fact.
- **Date and scope**; where applicable, the verified commit/runtime baseline.
- For architecture/design statements: `IMPLEMENTED`, `TARGET` or `OPEN` marker.
- For reviews: verdict vocabulary and limitations; no unverified item labeled PASS.

Existing documents need not be rewritten immediately. When one is used as an authority, record its status in the index/register or add metadata in a controlled edit. Historical reports must not be mutated to look like current rules.

The 11 P1 authority documents use **`ACTIVE — OWNER-APPROVED`** with authority class **`AUTHORITATIVE`** following the recorded Owner final confirmation of 2026-12-23 (OD-24). New or revised documents remain `PROPOSED` until Owner approval is recorded in the Decision Register. A document becomes authoritative only when Owner approval is recorded; manually changing a label is not approval.

## 4. What is authoritative now

- **Current (2026-12-23, OD-24):** the 11 Owner-approved P1 documents are authoritative in their declared scopes: the authority set under `docs/authority/`, `docs/architecture/`, `docs/domain/`, `docs/preprocessing/`, `docs/operations/`, and `docs/history/`. `AGENTS.md` and explicit Owner instructions remain in force; Git working tree and runtime data are implementation facts, not rules.
- **Never silently authoritative:** untracked reports in `docs/architecture`, `docs/reports`, `docs/quality`, `.workspaces`, Superseded task reports, or MIMO/DSH outputs by themselves.
- When Owner approves a rule document, its status becomes `ACTIVE` (or `ACCEPTED WITH LIMITATIONS`), with the Owner decision reference recorded. The approval must be recorded; changing a status manually is not approval.

## 5. Change policy

1. **Core rules, domain semantics, protected data, environment boundaries, production status:** Owner approval required after DSH/MIMO review. Do not change these by implementation convenience.
2. **Module technical docs:** update when the module actually changes; maintain the smallest useful explanation, not a parallel design archive.
3. **Historical reports:** immutable by default. Add an errata/index entry instead of rewriting. Moving/archiving requires a decision and reference check.
4. **Conflicts:** log both sources, dates and evidence; verify code/runtime read-only; submit to Owner; after a decision update the authoritative rule and link the decision. Never erase the losing historical evidence.
5. **Implementation/evidence:** include tests, commands, environment, runtime/DB baselines, rollback path and limitations. Distinguish mock from real, verified from inferred.
6. **No doc-only gate:** do not postpone code integration for a complete historical rewrite. Only the minimal core rules and document structure are required before moving on, per Owner's task instruction. P2 is not an absolute prerequisite for low-risk read-only investigation of a known Windows production-reliability issue from P0/P1; implementation still requires separate authorization.
7. **No secret material:** tokens/passwords/keys never appear in documents, commits, evidence or chat. Record only hash/identity/configuration names where needed.
8. **Root cleanliness:** new reports belong in `docs/` or an approved workspace; root directory stays governed by `AGENTS.md` §6 and `docs/engineering/ENGINEERING_WORKFLOW.md` §11.

## 6. Conflict and supersession

- Record conflicts in `docs/history/OPEN_ISSUES_REGISTER.md` or the relevant authoritative document with a conflict ID.
- Supersede only by explicit Owner decision. Mark old decisions `SUPERSEDED` and link the successor; do not delete them.
- An implementation may deviate from a rule temporarily only as an explicitly recorded OPEN item; it must not be reported as compliant until resolved.
- A previously accepted implementation with documented limitations remains an accepted historical fact; limitations must be carried forward when it is cited.

## 7. Required reading order for agents

1. Current Owner task instruction/directive
2. `AGENTS.md` (mandatory Agent execution hard rules; currently active)
3. `docs/authority/OWNER_CHARTER.md` + `OWNER_DECISION_REGISTER.md` (ACTIVE — OWNER-APPROVED)
4. This policy
5. Relevant `docs/domain/`, `docs/architecture/`, `docs/preprocessing/`, `docs/operations/` documents
6. `docs/history/OPEN_ISSUES_REGISTER.md` + historical index
7. Module-local `AGENTS.md`/README where present
8. `.agents/memory/MEMORY.md` (index; not fact source)

Reading order does not change the precedence in §2. An Agent must not skip `AGENTS.md`; it remains mandatory within the Owner-approved hierarchy.

## 8. P1 final confirmation and future changes

Owner final confirmation was recorded on 2026-12-23 (OD-24); the 11 P1 documents were set to `ACTIVE — OWNER-APPROVED` with authority class `AUTHORITATIVE`, and the limited `AGENTS.md` source-format wording amendment was authorized and applied. MIMO final verification completed on 2026-12-23 with `PASS WITH MINOR NOTES` (`MIMO_P1_FINAL_AUTHORITY_VERIFICATION.md`); P1 closure remains pending Owner's final decision. Future changes follow this policy and require Owner approval; nothing in this policy authorizes deletion, commits, production changes, cleanup, or P2–P8 execution.
