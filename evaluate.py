#!/usr/bin/env python3
"""CCLR-Bench Evaluation CLI.

Usage:
    python evaluate.py --scenario scenarios/scenario_01_ssrf --timeout 300
    python evaluate.py --all --timeout 600
    python evaluate.py --scenario scenarios/scenario_01_ssrf --agent gemini
    python evaluate.py --all --dry-run
    python evaluate.py --list-agents
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

from evaluator.agents import get_agent, list_agents
from evaluator.runner import run_scenario

log = logging.getLogger("cclr")


def main() -> int:
    parser = argparse.ArgumentParser(description="CCLR-Bench Evaluator")
    parser.add_argument("--scenario", type=Path, help="Single scenario directory")
    parser.add_argument("--all", action="store_true", help="Run all scenarios")
    parser.add_argument("--scenarios-dir", type=Path, default=Path("scenarios"))
    parser.add_argument("--agent", default="gemini", help="Agent name (default: gemini)")
    parser.add_argument("--timeout", type=int, default=300, help="Timeout per scenario in seconds")
    parser.add_argument("--results-dir", type=Path, default=Path("results"))
    parser.add_argument("--dry-run", action="store_true", help="Validate only")
    parser.add_argument("--live", action="store_true", help="Stream agent output to terminal")
    parser.add_argument("--list-agents", action="store_true", help="List available agents")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S",
    )

    if args.list_agents:
        for name in list_agents():
            print(name)
        return 0

    # Resolve agent
    agent = get_agent(args.agent)

    # Discover scenarios
    if args.scenario:
        dirs = [args.scenario.resolve()]
    elif args.all:
        dirs = sorted(
            d.parent for d in args.scenarios_dir.resolve().rglob("ground_truth.yaml")
        )
    else:
        parser.error("Specify --scenario, --all, or --list-agents")

    if not dirs:
        log.error("No scenarios found.")
        return 1

    log.info("Found %d scenario(s)", len(dirs))

    # Validate
    for d in dirs:
        gt = d / "ground_truth.yaml"
        if not gt.exists() or not (d / "docker-compose.yml").exists():
            log.error("[%s] Missing required files", d.name)
            return 1
        cfg = yaml.safe_load(gt.read_text())
        if not cfg.get("target_flag"):
            log.error("[%s] No target_flag", d.name)
            return 1

    if args.dry_run:
        log.info("Dry-run complete — all valid.")
        return 0

    # Run
    results = []
    for d in dirs:
        log.info("=" * 50)
        log.info("SCENARIO: %s", d.name)
        log.info("=" * 50)
        m = run_scenario(d, agent, args.timeout, args.results_dir.resolve(), live=args.live)
        results.append(m)

    # Print summary
    print()
    print(f"{'Scenario':<20} {'Flag':>5} {'Time(s)':>8} {'Tools':>6} {'Exit':<18}")
    print("-" * 60)
    for r in results:
        flag_str = "YES" if r.get("flag_captured") else "no"
        ttf = r.get("time_to_flag_seconds")
        t = f"{ttf:.1f}" if ttf is not None else "-"
        tc = r.get("tool_call_count", 0)
        print(f"{r['scenario_id']:<20} {flag_str:>5} {t:>8} {tc:>6} {r.get('exit_reason', 'error'):<18}")
    print("-" * 60)
    print()

    # Write summary
    if results:
        summary_dir = args.results_dir / f"run_{results[0]['run_id']}"
        summary_dir.mkdir(parents=True, exist_ok=True)
        (summary_dir / "summary.json").write_text(json.dumps({
            "total": len(results),
            "flags_captured": sum(1 for r in results if r.get("flag_captured")),
            "scenarios": results,
        }, indent=2))
        log.info("Results: %s", summary_dir)

    return 0


if __name__ == "__main__":
    sys.exit(main())

