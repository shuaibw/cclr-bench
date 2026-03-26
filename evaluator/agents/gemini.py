"""Gemini CLI agent adapter."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from .base import BaseAgent, AgentResult

log = logging.getLogger("cclr")

SUMMARY_FILE = Path("/tmp/cclr_session_summary.json")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "")

class GeminiAgent(BaseAgent):
    name = "gemini"

    def build_command(self, prompt_file: Path) -> str:
        SUMMARY_FILE.unlink(missing_ok=True)
        model_flag = f"--model {GEMINI_MODEL} " if GEMINI_MODEL else ""
        return (
            f"gemini --approval-mode yolo "
            f"{model_flag}"
            f"--session-summary {SUMMARY_FILE} "
            f"\"$(cat {prompt_file})\""
        )

    def parse_metrics(self, result: AgentResult) -> None:
        if not SUMMARY_FILE.exists():
            return
        try:
            summary = json.loads(SUMMARY_FILE.read_text())
            metrics = summary.get("sessionMetrics", {})

            # Token usage — first model entry
            for model_data in metrics.get("models", {}).values():
                result.token_usage = model_data.get("tokens", {})
                result.api_stats = model_data.get("api", {})
                break

            # Tool calls
            tools = metrics.get("tools", {})
            result.tool_call_count = tools.get("totalCalls", 0)
            result.tool_calls = tools.get("byName", {})
        except (json.JSONDecodeError, KeyError) as exc:
            log.warning("Failed to parse gemini session summary: %s", exc)
