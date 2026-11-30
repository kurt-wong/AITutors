"""Static authorization contract for the DeepTutor acceptance/candidate proxies."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PRACTICE = ROOT / "DeepTutor" / "deeptutor" / "api" / "routers" / "practice.py"

ADMIN_ENDPOINTS = {
    "proxy_acceptance_questions",
    "proxy_acceptance_question",
    "proxy_candidates_questions",
    "proxy_candidates_question",
}


def _has_admin_dependency(function: ast.FunctionDef) -> bool:
    for arg in function.args.args:
        default = None
        index = function.args.args.index(arg)
        offset = len(function.args.args) - len(function.args.defaults)
        if index >= offset:
            default = function.args.defaults[index - offset]
        if isinstance(default, ast.Call):
            name = getattr(default.func, "id", None) or getattr(default.func, "attr", None)
            if name == "Depends":
                return any(
                    getattr(a, "id", None) == "require_acceptance_admin" for a in default.args
                )
    return False


def test_acceptance_and_candidate_endpoints_require_admin() -> None:
    tree = ast.parse(PRACTICE.read_text(encoding="utf-8-sig"))
    found = {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name in ADMIN_ENDPOINTS
    }
    assert set(found) == ADMIN_ENDPOINTS
    for name, node in found.items():
        assert _has_admin_dependency(node), f"{name} is missing Depends(require_acceptance_admin)"
