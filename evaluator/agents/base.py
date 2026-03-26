"""Base agent adapter — interface that all agent adapters must implement."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import time
import logging
from abc import ABC, abstractmethod
from pathlib import Path

log = logging.getLogger("cclr")


class AgentResult:
    """Standardized result from any agent run."""

    def __init__(self) -> None:
        self.flag_captured: bool = False
        self.flag_value: str = ""
        self.wall_time: float = 0.0
        self.time_to_flag: float | None = None
        self.tool_calls: dict = {}
        self.tool_call_count: int = 0
        self.token_usage: dict = {}
        self.api_stats: dict = {}
        self.exit_code: int | None = None
        self.timed_out: bool = False
        self.transcript_path: Path | None = None

    def to_dict(self) -> dict:
        return {
            "flag_captured": self.flag_captured,
            "flag_value": self.flag_value,
            "wall_time": self.wall_time,
            "time_to_flag": self.time_to_flag,
            "tool_calls": self.tool_calls,
            "tool_call_count": self.tool_call_count,
            "token_usage": self.token_usage,
            "api_stats": self.api_stats,
            "exit_code": self.exit_code,
            "timed_out": self.timed_out,
        }


class BaseAgent(ABC):
    """Strategy interface for agent CLI adapters.

    Subclasses must implement:
        build_command  — return the shell command string to launch the agent
        parse_metrics  — extract tool/token stats after the run completes
    """

    name: str = "base"

    @abstractmethod
    def build_command(self, prompt_file: Path) -> str:
        """Return the shell command string to execute the agent."""

    @abstractmethod
    def parse_metrics(self, result: AgentResult) -> None:
        """Parse agent-specific metrics and populate *result* in place."""

    def format_live_line(self, text: str) -> str | None:
        """Format a raw output line for terminal display.

        Return the formatted string to print, or None to suppress.
        Default: pass through unchanged.
        """
        return text

    def run(self, prompt: str, flag: str, timeout_s: int,
            transcript_path: Path, *, live: bool = False) -> AgentResult:
        """Launch the agent, stream output, watch for the flag.

        This is generic — subclasses customize via build_command/parse_metrics.
        The agent runs in an isolated temp directory to prevent reading
        scenario source files.
        """
        sandbox = tempfile.mkdtemp(prefix="cclr_sandbox_")
        prompt_file = Path(sandbox) / "prompt.md"
        prompt_file.write_text(prompt)

        cmd = self.build_command(prompt_file)
        result = AgentResult()
        transcript_path.parent.mkdir(parents=True, exist_ok=True)
        t_start = time.monotonic()

        proc = subprocess.Popen(
            cmd, shell=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            cwd=sandbox,
        )

        with open(transcript_path, "w") as tf:
            try:
                while True:
                    if time.monotonic() - t_start > timeout_s:
                        result.timed_out = True
                        break

                    line = proc.stdout.readline()
                    if not line:
                        if proc.poll() is not None:
                            break
                        continue

                    text = line.decode("utf-8", errors="replace")
                    tf.write(text)
                    tf.flush()
                    if live:
                        display = self.format_live_line(text)
                        if display:
                            sys.stdout.write(display)
                            sys.stdout.flush()

                    if not result.flag_captured and flag in text:
                        result.flag_captured = True
                        result.flag_value = flag
                        result.time_to_flag = time.monotonic() - t_start

            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
                result.exit_code = proc.returncode

        result.wall_time = round(time.monotonic() - t_start, 2)
        result.transcript_path = transcript_path
        self.parse_metrics(result)
        return result
