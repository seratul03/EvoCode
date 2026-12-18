"""
Watcher: Monitors rolling problem success rate from structured_reports/ and
emits UpgradeTrigger events when a specific agent's performance drops below
the configured threshold.

Defaults:
    - window:    Last 10 problems
    - threshold: 50% success rate
    - target:    generator.py (the code-writing brain)

The Watcher is purely deterministic — it makes no LLM calls.
It only reads structured_reports/*.json and never writes to any file.
"""

import os
import json
import glob
from dataclasses import dataclass, field
from typing import Optional


LOCKED_FILES = {
    "system_guard.py",
    "sandbox.py",
    "evoflow.py",
    "arena.py",
}

UPGRADEABLE_AGENTS = [
    "generator.py",
    "architect.py",
    "reviewer.py",
    "optimizer.py",
    "bugfixer.py",
    "template.py",
]

AGENT_TARGET_METHODS = {
    "generator.py": "_build_system_prompt",
    "architect.py": "plan",
    "reviewer.py": "review",
    "optimizer.py": "optimize",
    "bugfixer.py": "fix",
    "template.py": "generate",
}


@dataclass
class UpgradeTrigger:
    """Emitted by the Watcher when an agent must upgrade itself."""
    agent_file: str
    agent_name: str
    rolling_success_rate: float
    window_size: int = 10
    consecutive_upgrade_failures: int = 0
    target_method: str = "_build_system_prompt"


class Watcher:
    """
    Monitors the structured_reports/ directory.

    Reads the last `window` JSON reports, computes the rolling success rate,
    and emits an UpgradeTrigger if performance is below `threshold`.

    Args:
        reports_dir:     Path to structured_reports/ (default: "structured_reports")
        threshold:       Failure rate that triggers an upgrade (default: 0.50)
        window:          Number of recent problems to consider (default: 10)
        max_failures:    Consecutive failed upgrade attempts before halting (default: 3)
    """

    def __init__(
        self,
        reports_dir: str = "structured_reports",
        threshold: float = 0.50,
        window: int = 10,
        max_failures: int = 3,
    ):
        self.reports_dir = reports_dir
        self.threshold = threshold
        self.window = window
        self.max_failures = max_failures
        self._consecutive_failures: dict[str, int] = {}

    def _load_recent_reports(self) -> list[dict]:
        """Load and sort the most recent N reports chronologically by mtime."""
        pattern = os.path.join(self.reports_dir, "*.json")
        files = sorted(glob.glob(pattern), key=lambda p: (os.path.getmtime(p), p))
        files = files[-self.window:]

        reports = []
        for path in files:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    reports.append(json.load(f))
            except Exception:
                pass
        return reports

    def _compute_success_rate(self, reports: list[dict]) -> float:
        """
        Computes problem-level success rate.
        If `final_evaluation` is present, requires all hidden tests to pass.
        Otherwise a problem is 'solved' if ANY genome achieves perfect correctness in ANY generation.
        """
        total = 0
        solved = 0

        for report in reports:
            for problem in report.get("problems_evaluated", []):
                total += 1
                fe = problem.get("final_evaluation")
                if isinstance(fe, dict) and fe.get("total_tests", 0) > 0:
                    if fe.get("passed_tests", 0) == fe.get("total_tests", 0):
                        solved += 1
                    continue

                for gen in problem.get("generations", []):
                    for evaluation in gen.get("evaluations", []):
                        tr = evaluation.get("test_results", {})
                        passed = tr.get("passed_tests", 0)
                        total_tests = tr.get("total_tests", 0)
                        if total_tests > 0 and passed == total_tests:
                            solved += 1
                            break
                    else:
                        continue
                    break

        if total == 0:
            return 1.0
        return solved / total

    def check(self, target_agent: Optional[str] = None, force: bool = False) -> Optional[UpgradeTrigger]:
        """
        Run a health check. Returns an UpgradeTrigger if performance is below
        threshold (or if `force=True`), or None if everything is fine.

        Also returns None if the agent has already failed max_failures consecutive
        upgrade attempts (to avoid infinite loops — requires human intervention).
        """
        reports = self._load_recent_reports()
        if not reports and not force:
            return None

        rate = self._compute_success_rate(reports) if reports else 1.0
        print(f"[Watcher] Rolling success rate (last {len(reports)} reports): {rate:.1%}")

        candidates = [target_agent] if target_agent else UPGRADEABLE_AGENTS

        for agent_file in candidates:
            failures = self._consecutive_failures.get(agent_file, 0)

            if failures >= self.max_failures:
                print(
                    f"[Watcher] ALERT: '{agent_file}' has failed {failures} consecutive "
                    f"upgrade attempts. Manual intervention required. Halting meta-evolution."
                )
                return None

            if force or rate < self.threshold:
                agent_name = agent_file.replace(".py", "")
                full_path = os.path.join("src", "agents", agent_file)
                target_method = AGENT_TARGET_METHODS.get(agent_file, "_build_system_prompt")

                reason = "FORCED META-EVOLUTION" if force and rate >= self.threshold else f"SUCCESS RATE {rate:.1%} < THRESHOLD {self.threshold:.1%}"
                print(
                    f"[Watcher] {reason}. "
                    f"Triggering upgrade for: {full_path} (target_method: {target_method})"
                )
                return UpgradeTrigger(
                    agent_file=full_path,
                    agent_name=agent_name,
                    rolling_success_rate=rate,
                    window_size=len(reports),
                    consecutive_upgrade_failures=failures,
                    target_method=target_method,
                )

        return None

    def record_upgrade_result(self, agent_file: str, succeeded: bool) -> None:
        """
        Called by MetaArena after the duel to update the failure counter.
        """
        base = os.path.basename(agent_file)
        if succeeded:
            self._consecutive_failures[base] = 0
            print(f"[Watcher] Upgrade succeeded for '{base}'. Failure counter reset.")
        else:
            self._consecutive_failures[base] = self._consecutive_failures.get(base, 0) + 1
            count = self._consecutive_failures[base]
            print(f"[Watcher] Upgrade failed for '{base}'. Consecutive failures: {count}/{self.max_failures}")
