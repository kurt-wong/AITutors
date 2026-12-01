"""Stable local launch entry for the Teaching Script Compiler API.

Usage:
    python run_tsc_server.py --host 127.0.0.1 --port 8820

The canonical ASGI app is built from load_settings() so the server uses the
same data/scripts cache as the compiler tests.
"""
from __future__ import annotations

import argparse

import uvicorn

from tsc_compiler.api import create_app
from tsc_compiler.config import load_settings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8820)
    args = parser.parse_args()
    uvicorn.run(
        create_app(load_settings()),
        host=args.host,
        port=args.port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
