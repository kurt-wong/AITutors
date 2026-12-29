#!/usr/bin/env python3
"""Prepare a small, secret-free Docker build context for aitutor-core.

Only the runtime source and dependency manifests are copied. Production data,
runs, tests, virtualenvs, node_modules and secrets are never included.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
NAS = ROOT / "Infrastructure" / "deploy" / "nas"


def copy_file(src: str, dst: str) -> None:
    target = Path(dst)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / src, target)


def copy_tree(src: str, dst: str) -> None:
    shutil.copytree(
        ROOT / src,
        dst,
        ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc", ".pytest_cache", "tests", "runs", "data",
            ".venv", "node_modules", ".next", ".env", ".env.*", "*.log",
        ),
    )


def prepare_core(output: Path) -> None:
    (output / "Question Core").mkdir(parents=True, exist_ok=True)
    (output / "Teaching Script Compiler").mkdir(parents=True, exist_ok=True)
    (output / "Knowledge Intelligence").mkdir(parents=True, exist_ok=True)
    for name in ("requirements-persistence.txt", "requirements-strict-adapter.txt"):
        copy_file(f"Question Core/{name}", str(output / "Question Core" / name))
    copy_tree("Question Core/question_core", str(output / "Question Core" / "question_core"))
    copy_tree("Question Core/strict_adapter", str(output / "Question Core" / "strict_adapter"))
    copy_tree("Question Core/data/knowledge_map", str(output / "Question Core" / "data" / "knowledge_map"))
    copy_tree("Teaching Script Compiler/tsc_compiler", str(output / "Teaching Script Compiler" / "tsc_compiler"))
    copy_file("Teaching Script Compiler/run_tsc_server.py", str(output / "Teaching Script Compiler" / "run_tsc_server.py"))
    copy_file("Teaching Script Compiler/requirements.txt", str(output / "Teaching Script Compiler" / "requirements.txt"))
    copy_tree("Teaching Script Compiler/schema", str(output / "Teaching Script Compiler" / "schema"))
    # The candidate core image carries the accepted Preprocessing source for
    # provenance and regression inspection; C-02 has no Preprocessing service.
    copy_tree("Preprocessing/exam_import", str(output / "Preprocessing" / "exam_import"))
    (output / "Knowledge Intelligence" / "Retrieval").mkdir(parents=True, exist_ok=True)
    for name in ("server.py", "service.py", "contracts.py", "indexer.py", "__init__.py"):
        copy_file(
            f"Knowledge Intelligence/Retrieval/{name}",
            str(output / "Knowledge Intelligence" / "Retrieval" / name),
        )
    copy_file("Infrastructure/deploy/nas/core/Dockerfile", str(output / "core" / "Dockerfile"))
    copy_file("Infrastructure/deploy/nas/core/supervisord.conf", str(output / "core" / "supervisord.conf"))


def prepare_deeptutor(output: Path) -> None:
    ignore = shutil.ignore_patterns(
        "__pycache__", "*.pyc", ".pytest_cache", "tests", "runs", "data",
        ".venv", "node_modules", ".next", ".next*", "test-results", "dist",
        ".env", ".env.*", "*.log", "docs", "docs-for-dev", "platforms", "apps",
    )
    for name in ("deeptutor", "deeptutor_cli", "web", "scripts", "requirements"):
        shutil.copytree(ROOT / "DeepTutor" / name, output / name, ignore=ignore)
    for name in ("pyproject.toml", "build_metadata.py", "requirements.txt"):
        copy_file(f"DeepTutor/{name}", str(output / name))
    copy_file(
        "Infrastructure/deploy/nas/deeptutor/Dockerfile",
        str(output / "runtime" / "Dockerfile"),
    )
    copy_file(
        "Infrastructure/deploy/nas/deeptutor/runtime/entrypoint.sh",
        str(output / "runtime" / "entrypoint.sh"),
    )
    copy_file(
        "Infrastructure/deploy/nas/deeptutor/runtime/supervisord.conf",
        str(output / "runtime" / "supervisord.conf"),
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=["core", "deeptutor"], required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    if args.kind == "core":
        prepare_core(output)
    elif args.kind == "deeptutor":
        prepare_deeptutor(output)
    print(f"build context ready: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
