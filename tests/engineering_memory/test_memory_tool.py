"""Mechanism tests for the lightweight engineering-memory continuity entry."""
from __future__ import annotations

import json
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts" / "engineering-memory" / "memory_tool.py"


def run(*args):
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


class EngineeringMemoryToolTests(unittest.TestCase):
    def test_index_verifies(self):
        result = run("verify")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        body = json.loads(result.stdout)
        self.assertTrue(body["ok"])
        self.assertEqual(body["issues"], 6)
        self.assertEqual(body["errors"], [])

    def test_four_required_validation_scenarios(self):
        scenarios = {
            "option": (["选项", "options"], "EM-001", "NOT_INTEGRATED"),
            "asset": (["图像资产", "asset"], "EM-002", "PARTIALLY_VERIFIED"),
            "student-api": (["Student API", "完整性", "completeness"], "EM-003", "UNRESOLVED"),
            "cross-repo": (["Resolver", "Student API", "跨仓库"], "EM-004", "NOT_INTEGRATED"),
        }
        with tempfile.TemporaryDirectory() as td:
            for name, (keywords, issue, state) in scenarios.items():
                out = Path(td) / f"{name}.md"
                result = run(
                    "context", "--task", f"validation {name}",
                    "--keywords", ",".join(keywords),
                    "--out", str(out),
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                text = out.read_text(encoding="utf-8")
                self.assertIn(issue, text)
                self.assertIn(f"{issue} = **{state}**", text)
                self.assertIn("## 5. Required regression tests / commands", text)
                self.assertIn("## 6. Allowed and forbidden operations", text)
                self.assertIn("## 7. Update required at close", text)
                # The mechanism must not turn an isolated candidate into VERIFIED.
                if issue == "EM-001":
                    self.assertNotIn("EM-001 = **VERIFIED**", text)

    def test_unrelated_task_is_explicitly_no_history(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "none.md"
            result = run("context", "--task", "unrelated typography task", "--keywords", "unrelated-zzzz", "--out", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("NO RELEVANT HISTORICAL ISSUE", out.read_text(encoding="utf-8"))

    def test_mimo_check_accepts_complete_manifest_and_rejects_missing_state(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "option.md"
            self.assertEqual(run("context", "--issue", "EM-001", "--task", "option check", "--out", str(out)).returncode, 0)
            ok = run("mimo-check", "--manifest", str(out))
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertTrue(json.loads(ok.stdout)["ok"])
            bad = Path(td) / "bad.md"
            bad.write_text(out.read_text(encoding="utf-8").replace("EM-001 = **NOT_INTEGRATED**", "EM-001 = **VERIFIED**"), encoding="utf-8")
            rejected = run("mimo-check", "--manifest", str(bad))
            self.assertNotEqual(rejected.returncode, 0)
            self.assertFalse(json.loads(rejected.stdout)["ok"])

    def test_required_index_sections_present(self):
        text = (ROOT / ".agents" / "memory" / "ENGINEERING-MEMORY-INDEX.md").read_text(encoding="utf-8")
        for section in [
            "## 2. DSH task entry",
            "## 5. MIMO independent review entry",
            "## 8. Update rules",
        ]:
            self.assertIn(section, text)
        self.assertIn("EM-005", text)  # image-option issue is not conflated with EM-001
        self.assertIn("EM-006", text)  # identity contract is tracked separately
        self.assertIn("## 10. Historical deliverables index", text)
        self.assertIn("2026-12-29", text)
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        workflow = (ROOT / "docs" / "engineering" / "ENGINEERING_WORKFLOW.md").read_text(encoding="utf-8")
        for token in ["ENGINEERING-MEMORY-INDEX.md", "memory_tool.py context", "memory_tool.py gate"]:
            self.assertIn(token, agents)
            self.assertIn(token, workflow)

    def test_historical_deliverables_are_searchable_and_keep_integration_state(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "history.md"
            result = run("context", "--task", "Resolver pilot historical continuity", "--task-id", "AITUTORS-KNOWLEDGE-NODE-RESOLVER-PILOT-01", "--out", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            text = out.read_text(encoding="utf-8")
            self.assertIn("AITUTORS-KNOWLEDGE-NODE-RESOLVER-PILOT-01", text)
            self.assertIn("仅隔离工作区", text)
            self.assertIn("Historical deliverables:", text)
            self.assertIn("MIMO: NOT PERFORMED", text)
            ok = run("mimo-check", "--manifest", str(out))
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_gate_blocks_missing_manifest_and_accepts_valid_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "missing.md"
            rejected = run("gate", "--manifest", str(missing))
            self.assertNotEqual(rejected.returncode, 0)
            out = Path(td) / "valid.md"
            self.assertEqual(run("context", "--issue", "EM-001", "--task", "option check", "--out", str(out)).returncode, 0)
            accepted = run("gate", "--manifest", str(out))
            self.assertEqual(accepted.returncode, 0, accepted.stdout + accepted.stderr)

    def test_removed_historical_record_is_detected(self):
        source = ROOT / ".agents" / "memory" / "ENGINEERING-MEMORY-INDEX.md"
        spec = importlib.util.spec_from_file_location("aitutor_memory_tool", TOOL)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as td:
            temp_index = Path(td) / "INDEX.md"
            lines = source.read_text(encoding="utf-8").splitlines()
            kept = [line for line in lines if "AITUTORS-KNOWLEDGE-NODE-RESOLVER-PILOT-01" not in line or not line.startswith("|")]
            temp_index.write_text("\n".join(kept) + "\n", encoding="utf-8")
            old_index = mod.INDEX
            try:
                mod.INDEX = temp_index
                errors, _, _ = mod.verify()
                self.assertTrue(any("missing historical deliverables" in e for e in errors), errors)
            finally:
                mod.INDEX = old_index

    def test_false_mainline_integration_is_detected(self):
        source = ROOT / ".agents" / "memory" / "ENGINEERING-MEMORY-INDEX.md"
        spec = importlib.util.spec_from_file_location("aitutor_memory_tool", TOOL)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as td:
            temp_index = Path(td) / "INDEX.md"
            text = source.read_text(encoding="utf-8")
            # Make the isolated Resolver pilot look mainline-integrated while
            # leaving its "No task commit (isolated)" evidence untouched.
            text = text.replace("| 仅隔离工作区（未提交） | PARTIALLY_VALID |", "| 主线（已集成） | PARTIALLY_VALID |", 1)
            temp_index.write_text(text, encoding="utf-8")
            old_index = mod.INDEX
            try:
                mod.INDEX = temp_index
                errors, _, _ = mod.verify()
                self.assertTrue(any("mainline integration lacks a concrete commit" in e for e in errors), errors)
            finally:
                mod.INDEX = old_index


if __name__ == "__main__":
    unittest.main()
