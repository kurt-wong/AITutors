#!/usr/bin/env python3
"""Lightweight AITutor engineering-memory continuity tool.

No database, no vector store, no external dependencies. The Markdown index is
the only registry; this script validates it, selects relevant historical
deliverables and EM issues, and writes a short DSH task context manifest.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / ".agents" / "memory" / "ENGINEERING-MEMORY-INDEX.md"
ALLOWED_STATES = {
    "VERIFIED", "PARTIALLY_VERIFIED", "REGRESSED", "NOT_INTEGRATED", "UNRESOLVED", "UNKNOWN"
}
ALLOWED_VALIDITY = {"ACTIVE", "SUPERSEDED", "PARTIALLY_VALID", "UNKNOWN"}
ISSUE_COLUMNS = [
    "ID", "Domain", "Issue", "First seen", "Root cause", "Historical fix / current location",
    "Tests / evidence", "MIMO", "Current main state", "Regression",
]
HISTORY_COLUMNS = [
    "Category", "Task ID", "完成目标", "实际成果", "仓库及路径", "Commit", "Workspace",
    "验证证据", "MIMO", "集成状态", "当前有效性", "后续约束",
]
REQUIRED_IDS = {"EM-001", "EM-002", "EM-003", "EM-004", "EM-005", "EM-006"}
REQUIRED_DELIVERABLES = {
    "AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01",
    "AITUTORS-QCORE-SOURCE-DOCUMENT-PROJECTION-AND-STUDENT-SUMMARY-IMPLEMENTATION-01",
    "AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01",
    "AITUTORS-PREPROCESSING-ADAPTER-ADMISSION-PUBLISH-END-TO-END-CLOSURE-05",
    "AITUTORS-PREPROCESSING-RELIABILITY-AND-PUBLISH-VERIFICATION-CLOSURE-06",
    "AITUTORS-KNOWLEDGE-NODE-RESOLVER-PILOT-01",
    "AITUTORS-KNOWLEDGE-NODE-RESOLVER-PRACTICAL-VALIDATION-02",
    "AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-INTEGRATION-01",
    "AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-STABILIZATION-02",
    "AITUTORS-C08-CANDIDATE-REMEDIATION-AND-BASELINE-CONSOLIDATION-01",
    "AITUTORS-NAS-DEPLOYMENT-AND-DATA-MIGRATION-PLAN-01",
    "NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE",
    "AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01",
    "AITUTORS-QCORE-KNOWLEDGE-CANONICAL-FULL-MAPPING-01",
    "AITUTORS-GRAPH-INTELLIGENCE-COMPLETE-EVALUATION-AND-ARCHITECTURE-DECISION-01",
    "AITUTORS-GRAPH-INTELLIGENCE-NATIVE-IMPLEMENTATION-BATCH-1",
    "AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01",
}
REGRESSION_COMMANDS = {
    "EM-001": 'python -m pytest "Question Core/tests/strict_adapter/test_option_same_line_split.py" "Question Core/tests/strict_adapter/test_option_span_clamp.py" "Question Core/tests/strict_adapter/test_manifest_line_range_contract.py" -q',
    "EM-002": "python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/asset_audit.py  # needs QCORE_DATABASE_URL and read-only 8812",
    "EM-003": "python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/test_backend_errors.py",
    "EM-004": "python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/audit_e2e30.py  # needs Round-2 stack/evidence",
    "EM-005": "no automated regression; requires image-option contract/Owner decision",
    "EM-006": "python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/audit_e2e30.py  # 30/30 evidence",
    "MECH": "python -m unittest discover -s tests/engineering_memory -v",
}
DOMAIN_SYSTEMS = {
    "options": ["Question Core/strict_adapter/mapper.py", "Question Core/tests/strict_adapter", "DeepTutor student practice (isolated Round 2 only)"],
    "assets": ["Question Core/strict_adapter/rebuild_ui_maps.py", "Question Core/strict_adapter/asset_whitelist_server.py", "runs/qcore_six_subject_accept_01", "DeepTutor/web/lib/qcore-adapter"],
    "Student API": ["Question Core/strict_adapter/student_api.py", "DeepTutor practice/find (isolated Round 2 only)"],
    "cross-repo": ["DeepTutor", "Question Core/strict_adapter", ".workspaces/knowledge-node-resolver-student-stabilization-02"],
    "image-options": ["docs/architecture", "Question Core/strict_adapter/mapper.py"],
    "identity": ["Question Core/strict_adapter/student_api.py", "DeepTutor exercise flow (isolated Round 2 only)"],
}
EVIDENCE_PREFIXES = (".workspaces/", "Question Core/", "docs/", "runs/", "scripts/", "tests/", "DeepTutor/", "Preprocessing/", "Knowledge Intelligence/")
REQUIRED_SECTIONS = [
    "## 2. DSH task entry", "## 5. MIMO independent review entry",
    "## 6. Regression test entry", "## 8. Update rules",
    "## 10. Historical deliverables index", "## 11. Owner decisions and deferred direction",
]


def parse_table(header_start, expected_columns):
    text = INDEX.read_text(encoding="utf-8")
    lines = text.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith(header_start):
            header_idx = i
            break
    if header_idx is None:
        raise ValueError(f"table header not found: {header_start}")
    header = [c.strip() for c in lines[header_idx].strip().strip("|").split("|")]
    if header[:len(expected_columns)] != expected_columns:
        raise ValueError(f"unexpected table columns: {header}")
    rows = []
    for line in lines[header_idx + 2:]:
        if not line.strip().startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != len(header):
            raise ValueError(f"row has {len(cells)} columns, expected {len(header)}: {line[:120]}")
        rows.append(dict(zip(header, cells)))
    return rows


def parse_issue_table():
    return parse_table("| ID | Domain |", ISSUE_COLUMNS)


def parse_deliverables_table():
    return parse_table("| Category | Task ID |", HISTORY_COLUMNS)


def evidence_tokens(raw):
    out = []
    for part in (raw or "").split(";"):
        p = part.strip().strip("`")
        if not p or " " in p or p.startswith(("not ", "no ")):
            continue
        if p.startswith(EVIDENCE_PREFIXES):
            out.append(p)
    return out


def deliverable_evidence_tokens(row):
    return evidence_tokens(row.get("验证证据", ""))


def verify():
    errors = []
    rows = []
    deliverables = []
    if not INDEX.is_file():
        return ["index missing"], [], []
    text = INDEX.read_text(encoding="utf-8")
    for required in REQUIRED_SECTIONS:
        if required not in text:
            errors.append(f"missing section: {required}")
    for token in ["ENGINEERING-MEMORY-INDEX.md", "memory_tool.py context", "memory_tool.py gate"]:
        agents = ROOT / "AGENTS.md"
        if not agents.is_file() or token not in agents.read_text(encoding="utf-8"):
            errors.append(f"DSH rule AGENTS.md missing enforcement token: {token}")
    wf = ROOT / "docs" / "engineering" / "ENGINEERING_WORKFLOW.md"
    wf_text = wf.read_text(encoding="utf-8") if wf.is_file() else ""
    for token in ["ENGINEERING-MEMORY-INDEX.md", "memory_tool.py context", "memory_tool.py gate"]:
        if token not in wf_text:
            errors.append(f"workflow rule missing memory token: {token}")
    if "MIMO" not in wf_text or "ENGINEERING-MEMORY-INDEX.md" not in wf_text:
        errors.append("workflow MIMO memory rule missing")
    decision_register = ROOT / "docs" / "authority" / "OWNER_DECISION_REGISTER.md"
    dr_text = decision_register.read_text(encoding="utf-8") if decision_register.is_file() else ""
    if "OD-26" not in dr_text or "AITUTOR-ENGINEERING-MEMORY-ENFORCEMENT-AND-HISTORICAL-CONTINUITY-01" not in dr_text:
        errors.append("Owner decision record for this AGENTS.md change (OD-26) missing")
    mem = ROOT / ".agents" / "memory" / "MEMORY.md"
    if not mem.is_file() or "ENGINEERING-MEMORY-INDEX.md" not in mem.read_text(encoding="utf-8"):
        errors.append("MEMORY.md does not point to the engineering index")
    try:
        rows = parse_issue_table()
        deliverables = parse_deliverables_table()
    except ValueError as exc:
        return [str(exc)], [], []
    ids = [r["ID"] for r in rows]
    if len(ids) != len(set(ids)):
        errors.append("duplicate issue IDs")
    for r in rows:
        for col in ISSUE_COLUMNS:
            if not r.get(col, "").strip():
                errors.append(f"{r.get('ID', '?')}: empty {col}")
        state = r.get("Current main state", "").strip()
        if state not in ALLOWED_STATES:
            errors.append(f"{r['ID']}: invalid state {state!r}")
        if not re.fullmatch(r"EM-\d{3}", r["ID"]):
            errors.append(f"bad issue ID: {r['ID']}")
        for token in evidence_tokens(r.get("Tests / evidence", "")):
            if not (ROOT / token).exists():
                errors.append(f"{r['ID']}: evidence path missing: {token}")
    missing = sorted(REQUIRED_IDS - set(ids))
    if missing:
        errors.append(f"missing required issue IDs: {missing}")
    task_ids = [r["Task ID"] for r in deliverables]
    if len(task_ids) != len(set(task_ids)):
        errors.append("duplicate deliverable task IDs")
    categories = {r["Category"].split()[0] for r in deliverables}
    for required_cat in {"A", "B", "C", "D", "E"}:
        if required_cat not in categories:
            errors.append(f"missing historical category {required_cat}")
    for r in deliverables:
        for col in HISTORY_COLUMNS:
            if not r.get(col, "").strip():
                errors.append(f"{r.get('Task ID', '?')}: empty {col}")
        if r.get("当前有效性") not in ALLOWED_VALIDITY:
            errors.append(f"{r['Task ID']}: invalid validity {r.get('当前有效性')!r}")
        for token in deliverable_evidence_tokens(r):
            if not (ROOT / token).exists():
                errors.append(f"{r['Task ID']}: evidence path missing: {token}")
        # A false mainline claim must not hide a missing commit.
        integration = r.get("集成状态", "")
        commit = r.get("Commit", "")
        if "主线" in integration and any(x in commit for x in ("UNKNOWN", "no task commit", "no implementation commit", "no commit", "未提交")):
            errors.append(f"{r['Task ID']}: mainline integration lacks a concrete commit")
    missing_deliverables = sorted(REQUIRED_DELIVERABLES - set(task_ids))
    if missing_deliverables:
        errors.append(f"missing historical deliverables: {missing_deliverables}")
    if "2026-12-29" not in text:
        errors.append("Owner 2026-12-29 deferred-direction record missing")
    return errors, rows, deliverables


def select_terms(task, keywords, task_ids, issue_ids):
    # Keywords/Task IDs are comma-separated phrases. Do not split a phrase such
    # as "Knowledge Canonical" into "knowledge" (which would match every
    # AITUTORS-KNOWLEDGE-* task) and "canonical".
    if (keywords or "").strip() or (task_ids or "").strip():
        source = " ".join(x for x in [keywords or "", task_ids or ""] if x.strip())
        return [t.strip().lower() for t in re.split(r"[,，;；]+", source) if t.strip()]
    source = task or ""
    return [t.lower() for t in re.split(r"[\s,，;；/]+", source) if t.strip()]


def select_issues(rows, task, keywords, issue_ids, task_ids):
    if issue_ids:
        wanted = {x.strip().upper() for x in issue_ids.replace(",", " ").split() if x.strip()}
        return [r for r in rows if r["ID"].upper() in wanted]
    terms = select_terms(task, keywords, task_ids, issue_ids)
    if not terms:
        return []
    scored = []
    for r in rows:
        hay = " ".join(r.get(k, "") for k in ["ID", "Domain", "Issue", "Root cause", "Historical fix / current location"]).lower()
        score = sum(1 for t in terms if t and t in hay)
        if score:
            scored.append((score, r))
    scored.sort(key=lambda x: (-x[0], x[1]["ID"]))
    return [r for _, r in scored]


def select_deliverables(rows, task, keywords, task_ids):
    terms = select_terms(task, keywords, task_ids, "")
    if not terms:
        return []
    scored = []
    for r in rows:
        hay = " ".join(r.get(k, "") for k in HISTORY_COLUMNS if k != "验证证据").lower()
        # Task ID and actual result should dominate; evidence paths also match.
        score = sum(2 if t in r.get("Task ID", "").lower() else 1 for t in terms if t and t in hay)
        if score:
            scored.append((score, r))
    scored.sort(key=lambda x: (-x[0], x[1]["Task ID"]))
    return [r for _, r in scored]


def systems_for(issues, deliverables):
    out = []
    for r in issues:
        domain = r.get("Domain", "")
        for k, systems in DOMAIN_SYSTEMS.items():
            if k.lower() in domain.lower():
                for s in systems:
                    if s not in out:
                        out.append(s)
    for r in deliverables:
        for part in re.split(r"\s*;\s*", r.get("仓库及路径", "")):
            part = part.strip()
            if part and part not in out and not part.startswith("UNKNOWN"):
                out.append(part)
    return out


def regression_for(issue_id):
    return REGRESSION_COMMANDS.get(issue_id, "run the tests/evidence listed for this issue; see index §6")


def generate_context(task, keywords, issue_ids, task_ids, out):
    errors, rows, deliverables = verify()
    if errors:
        raise RuntimeError("index verification failed: " + "; ".join(errors))
    selected_issues = select_issues(rows, task, keywords, issue_ids, task_ids)
    selected_deliverables = select_deliverables(deliverables, task, keywords, task_ids)
    if not selected_issues and not selected_deliverables:
        content = (
            "# ENGINEERING-CONTEXT-MANIFEST\n"
            f"- Task: {task}\n"
            "- Relevant historical issues: **NO RELEVANT HISTORICAL ISSUE**\n"
            "- Do not fabricate historical issues or deliverables for this task; state the absence.\n"
            "- At close, add a new issue only if a new confirmed issue is found.\n"
        )
        out.write_text(content, encoding="utf-8")
        return content
    lines = [
        "# ENGINEERING-CONTEXT-MANIFEST",
        f"- Task: {task}",
        f"- Index: {INDEX.relative_to(ROOT)}",
        "",
        "## 1. Systems / repositories",
    ]
    for s in systems_for(selected_issues, selected_deliverables):
        lines.append(f"- {s}")
    lines += ["", "## 2. Relevant historical implementations and decisions"]
    if selected_deliverables:
        lines.append("- **Historical deliverables:**")
        for r in selected_deliverables:
            lines.append(f"  - **{r['Task ID']}** [validity={r['当前有效性']}; integration={r['集成状态']}]: {r['实际成果']}")
            lines.append(f"    - paths: {r['仓库及路径']}")
            lines.append(f"    - commit: {r['Commit']}; workspace: {r['Workspace']}")
            lines.append(f"    - MIMO: {r['MIMO']}; constraints: {r['后续约束']}")
    for r in selected_issues:
        lines.append(f"- **{r['ID']}**: {r['Historical fix / current location']}")
        lines.append(f"  - MIMO: {r['MIMO']}")
    if not selected_deliverables:
        lines.append("- No completed historical deliverable matched the supplied terms.")
    lines += ["", "## 3. Similar historical issues"]
    if selected_issues:
        for r in selected_issues:
            lines.append(f"- **{r['ID']}** [{r['Current main state']}]: {r['Issue']}")
            lines.append(f"  - Root cause: {r['Root cause']}")
            lines.append(f"  - Regression: {r['Regression']}")
    else:
        lines.append("- No EM issue matched; historical deliverables above are the relevant inherited work.")
    lines += ["", "## 4. Current main-line state"]
    for r in selected_deliverables:
        lines.append(f"- {r['Task ID']} = **{r['当前有效性']}**; integration: {r['集成状态']}")
    for r in selected_issues:
        lines.append(f"- {r['ID']} = **{r['Current main state']}**")
    lines += ["", "## 5. Required regression tests / commands"]
    for r in selected_issues:
        lines.append(f"- {r['ID']}: {regression_for(r['ID'])}")
        for token in evidence_tokens(r.get("Tests / evidence", "")):
            lines.append(f"  - evidence: {token}")
    for r in selected_deliverables:
        for token in deliverable_evidence_tokens(r):
            lines.append(f"- {r['Task ID']} evidence: {token}")
        lines.append(f"  - reuse constraints: {r['后续约束']}")
    lines += ["", "## 6. Allowed and forbidden operations"]
    lines += [
        "- Follow the current Owner task instruction; it overrides this generated context.",
        "- Default: read-only history; do not modify formal QCore/NAS/production data or 18687/28688/8668 without explicit authorization.",
        "- Do not commit, push, reset, clean, stash, or delete historical files/workspaces/tests.",
        "- Do not treat an isolated candidate, uncommitted patch, design record or historical PASS as current main-line VERIFIED.",
        "- Only make the changes the current task authorized; read related evidence, not all archives.",
    ]
    lines += ["", "## 7. Update required at close"]
    lines += [
        "- Update the affected EM row(s) and/or historical deliverable row: current state, tests/evidence, commit/workspace, MIMO verdict, integration state and constraints.",
        "- If a new issue is confirmed, allocate the next EM ID; do not duplicate an existing issue.",
        "- If a historical fix is still in a workspace, keep status NOT_INTEGRATED/PARTIALLY_VERIFIED.",
        "- If no history is relevant, state that explicitly.",
        "",
    ]
    content = "\n".join(lines)
    out.write_text(content, encoding="utf-8")
    return content


def mimo_check(manifest):
    errors, rows, deliverables = verify()
    if errors:
        return errors
    path = Path(manifest)
    if not path.is_file():
        return [f"manifest missing: {path}"]
    text = path.read_text(encoding="utf-8")
    ids = sorted(set(re.findall(r"\bEM-\d{3}\b", text)))
    task_ids = sorted({r["Task ID"] for r in deliverables if r["Task ID"] in text})
    if not ids and not task_ids:
        if "NO RELEVANT HISTORICAL ISSUE" not in text:
            errors.append("manifest lists neither issue IDs, historical Task IDs nor NO RELEVANT HISTORICAL ISSUE")
        return errors
    for i in ids:
        if i not in {r["ID"] for r in rows}:
            errors.append(f"manifest mentions unknown issue {i}")
    for r in rows:
        if r["ID"] in ids and f"{r['ID']} = **{r['Current main state']}**" not in text:
            errors.append(f"manifest does not show current state for {r['ID']}")
    for r in deliverables:
        if r["Task ID"] in task_ids:
            if f"{r['Task ID']} = **{r['当前有效性']}**" not in text:
                errors.append(f"manifest does not show current validity for {r['Task ID']}")
            if "integration=" not in text:
                errors.append("manifest does not show integration state for historical deliverables")
    for section in ["## 1. Systems / repositories", "## 2. Relevant historical implementations and decisions",
                    "## 3. Similar historical issues", "## 4. Current main-line state",
                    "## 5. Required regression tests / commands", "## 6. Allowed and forbidden operations",
                    "## 7. Update required at close"]:
        if section not in text:
            errors.append(f"manifest missing section: {section}")
    if not ids and task_ids and "Historical deliverables:" not in text:
        errors.append("manifest has historical Task IDs but no Historical deliverables marker")
    return errors


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    sub.add_parser("list")
    p = sub.add_parser("context")
    p.add_argument("--task", default="")
    p.add_argument("--keywords", default="")
    p.add_argument("--task-id", default="", help="explicit historical Task ID(s)")
    p.add_argument("--issue", default="")
    p.add_argument("--out", required=True)
    p = sub.add_parser("mimo-check")
    p.add_argument("--manifest", required=True)
    p = sub.add_parser("gate")
    p.add_argument("--manifest", required=True)
    args = ap.parse_args()
    if args.cmd == "verify":
        errors, rows, deliverables = verify()
        print(json.dumps({"ok": not errors, "issues": len(rows), "deliverables": len(deliverables), "errors": errors}, ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    if args.cmd == "list":
        rows = parse_issue_table()
        for r in rows:
            print(f"{r['ID']} {r['Current main state']} {r['Issue']}")
        for r in parse_deliverables_table():
            print(f"{r['Task ID']} {r['当前有效性']} {r['集成状态']} {r['完成目标']}")
        return 0
    if args.cmd == "context":
        out = Path(args.out)
        if not out.is_absolute():
            out = ROOT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        content = generate_context(args.task, args.keywords, args.issue, args.task_id, out)
        print(f"wrote {out} ({len(content.splitlines())} lines)")
        return 0
    if args.cmd in ("mimo-check", "gate"):
        errors = mimo_check(args.manifest)
        print(json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
