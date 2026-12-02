"""Minimal local Ollama client with deterministic JSON output and traceability."""

from __future__ import annotations

import json
import time
from typing import Any

import requests


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(
        self,
        model: str,
        base_url: str = "http://127.0.0.1:11434",
        timeout: int = 600,
        num_predict: int = 512,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.num_predict = num_predict
        # Never inherit HTTP_PROXY/HTTPS_PROXY: the TSC OCR proxy on this host
        # would otherwise intercept localhost model calls.
        self._session = requests.Session()
        self._session.trust_env = False

    def tags(self) -> list[dict]:
        response = self._session.get(f"{self.base_url}/api/tags", timeout=30)
        response.raise_for_status()
        return response.json().get("models", [])

    def digest(self) -> str:
        for model in self.tags():
            if model.get("name") == self.model or model.get("model") == self.model:
                return str(model.get("digest") or "")
        return ""

    def generate_json(
        self,
        prompt: str,
        *,
        system: str | None = None,
        num_predict: int | None = None,
        temperature: float = 0.0,
        attempts: int = 3,
    ) -> tuple[dict[str, Any], str, dict]:
        last_error = ""
        for attempt in range(1, max(1, attempts) + 1):
            started = time.time()
            try:
                response = self._session.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "system": system or "",
                        "stream": False,
                        "format": "json",
                        "options": {
                            "temperature": temperature,
                            "num_predict": num_predict or self.num_predict,
                        },
                    },
                    timeout=self.timeout,
                )
                if response.status_code != 200:
                    last_error = f"HTTP {response.status_code}: {response.text[:200]}"
                    time.sleep(2)
                    continue
                body = response.json()
                raw = str(body.get("response") or "")
                parsed = json.loads(raw)
                meta = {
                    "model": self.model,
                    "digest": self.digest(),
                    "elapsed_s": round(time.time() - started, 2),
                    "eval_count": body.get("eval_count"),
                    "attempts": attempt,
                }
                return parsed, raw, meta
            except Exception as exc:  # noqa: BLE001 - retry malformed model output
                last_error = f"{type(exc).__name__}: {exc}"
                time.sleep(2)
        raise OllamaError(f"model call failed after {attempts} attempts: {last_error}")
