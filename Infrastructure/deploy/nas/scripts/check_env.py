#!/usr/bin/env python3
"""Preflight check for the NAS stack env file.

Usage: python3 check_env.py /volume1/AITutor/deploy/env/aitutor.env

Checks are fail-closed for the security-critical values and do not print
secret values.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

REQUIRED_NON_PLACEHOLDER = [
    "AITUTORS_INTERNAL_TOKEN",
    "POSTGRES_ADMIN_PASSWORD",
    "QCORE_APP_PASSWORD",
    "QCORE_DATABASE_URL",
    "LEARNING_MATERIAL_DB_URL",
    "MINIO_ROOT_USER",
    "MINIO_ROOT_PASSWORD",
    "REDIS_PASSWORD",
    "TSC_SERVICE_TOKEN",
    "TSC_SIGNING_SECRET",
    "TSC_LLM_API_KEY",
    "OCR_API_TOKEN",
    "ADMIN_USER_ID",
    "JOJO_USER_ID",
]


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def is_placeholder(value: str) -> bool:
    return not value or value.startswith("CHANGE_ME") or "CHANGE_ME" in value


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: check_env.py <env-file>", file=sys.stderr)
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print(f"env file not found: {path}", file=sys.stderr)
        return 2
    env = read_env(path)
    errors: list[str] = []
    for key in REQUIRED_NON_PLACEHOLDER:
        if is_placeholder(env.get(key, "")):
            errors.append(f"{key} is missing or still a placeholder")
    if env.get("AITUTORS_INTERNAL_TOKEN") and not re.fullmatch(
        r"[^\s]{16,}", env["AITUTORS_INTERNAL_TOKEN"]
    ):
        errors.append("AITUTORS_INTERNAL_TOKEN must be at least 16 non-space characters")
    for key in ("QCORE_DATABASE_URL", "LEARNING_MATERIAL_DB_URL"):
        value = env.get(key, "")
        if value:
            try:
                parsed = urlsplit(value.replace("postgresql+psycopg2://", "postgresql://", 1))
                if parsed.scheme not in {"postgresql", "postgresql+psycopg2"}:
                    errors.append(f"{key} has an unexpected scheme")
                if parsed.hostname != "postgres":
                    errors.append(f"{key} must use host postgres")
            except ValueError:
                errors.append(f"{key} is malformed")
    if env.get("ADMIN_USER_ID") and env.get("JOJO_USER_ID") and (
        env["ADMIN_USER_ID"] == env["JOJO_USER_ID"]
    ):
        errors.append("ADMIN_USER_ID and JOJO_USER_ID must differ")
    if errors:
        print("AITutor env preflight FAILED:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print("AITutor env preflight OK (token present; secrets not printed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
