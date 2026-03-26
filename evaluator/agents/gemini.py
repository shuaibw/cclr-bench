"""Gemini CLI agent adapter."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from colorama import Fore, Style

from .base import BaseAgent, AgentResult

log = logging.getLogger("cclr")

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "")


class GeminiAgent(BaseAgent):
    name = "gemini"

    def build_command(self, prompt_file: Path) -> str:
        model_flag = f"-m {GEMINI_MODEL} " if GEMINI_MODEL else ""
        return (
            f"gemini --approval-mode yolo "
            f"--output-format stream-json "
            f"{model_flag}"
            f"-p \"$(cat {prompt_file})\""
        )

    def format_live_line(self, text: str) -> str | None:
        """Pretty-print stream-json lines for terminal display."""
        stripped = text.strip()
        if not stripped.startswith("{"):
            # Suppress JS stack traces
            if stripped.startswith("at ") or stripped.startswith("at async "):
                return None
            # Suppress error object internals (errno, syscall, path, dest, status: NNN)
            if any(stripped.startswith(k) for k in ("errno:", "syscall:", "path:", "dest:")):
                return None
            if stripped == "}":
                return None
            # Collapse retry line: keep message, drop full ApiError JSON
            if "Retrying with backoff" in stripped:
                summary = stripped.split("ApiError:")[0].strip()
                # Grab the HTTP status code from the tail if present
                if "status:" in stripped:
                    import re
                    m = re.search(r'"status"\s*:\s*"([^"]+)"', stripped)
                    if m:
                        summary += f" ({m.group(1)})"
                return f"{Fore.YELLOW}{summary}{Style.RESET_ALL}\n"
            return text  # other non-JSON — pass through
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError:
            return text

        t = obj.get("type", "")

        if t == "message" and obj.get("role") == "assistant":
            content = obj.get("content", "")
            if obj.get("delta"):
                return content  # streaming delta — no newline
            return content + "\n" if content else None

        if t == "tool_use":
            name = obj.get("tool_name", "?")
            params = obj.get("parameters", {})
            cmd = params.get("command", params.get("file_path", params.get("dir_path", "")))
            desc = params.get("description", "")
            header = f"\n{Style.BRIGHT}{Fore.CYAN}▶ {name}{Style.RESET_ALL}"
            if cmd:
                header += f"  {Style.DIM}{cmd}{Style.RESET_ALL}"
            if desc:
                header += f"  — {desc}"
            return header + "\n"

        if t == "tool_result":
            output = obj.get("output", "")
            status = obj.get("status", "")
            if status != "success":
                return f"{Fore.RED}✗ {status}{Style.RESET_ALL}\n{output}\n"
            # Truncate very long output for live display
            lines = output.splitlines()
            if len(lines) > 30:
                output = "\n".join(lines[:30]) + f"\n... ({len(lines) - 30} more lines)"
            return f"{output}\n" if output else None

        if t == "result":
            return f"\n{Style.BRIGHT}{Fore.GREEN}● Session complete{Style.RESET_ALL}\n"

        # init, user messages, etc — suppress
        return None

    def parse_metrics(self, result: AgentResult) -> None:
        if not result.transcript_path or not result.transcript_path.exists():
            return
        tool_calls: dict[str, int] = {}
        try:
            for raw in result.transcript_path.read_text(errors="replace").splitlines():
                raw = raw.strip()
                if not raw.startswith("{"):
                    continue
                try:
                    obj = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                t = obj.get("type", "")

                # Count individual tool invocations
                if t == "tool_use":
                    name = obj.get("tool_name", "unknown")
                    tool_calls[name] = tool_calls.get(name, 0) + 1

                # Final result event carries aggregate stats
                if t == "result":
                    stats = obj.get("stats", {})
                    result.token_usage = {
                        k: v for k, v in stats.items()
                        if k != "models" and k != "tool_calls"
                    }
                    result.token_usage["models"] = stats.get("models", {})

        except OSError as exc:
            log.warning("Could not read transcript for metrics: %s", exc)

        result.tool_calls = tool_calls
        result.tool_call_count = sum(tool_calls.values())
