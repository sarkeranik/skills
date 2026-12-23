"""Checks the skill's claims by running them, not by reading them."""
import importlib.util
import os
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).parent
SCRIPT = HERE.parents[1] / "skills/agent-readiness-check/scripts/reliability.py"
spec = importlib.util.spec_from_file_location("reliability", SCRIPT)
rel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rel)


def refunds_after_crash(version, crash_at):
    """Crash one run, restart it with the same run id, count the refunds."""
    with tempfile.TemporaryDirectory() as folder:
        cmd = [sys.executable, str(HERE / version / "agent.py"), folder, "run-1", "order-7"]
        first = subprocess.run(cmd, env={**os.environ, "CRASH_AT": crash_at}, capture_output=True)
        assert first.returncode == 137, f"expected a hard crash, got {first.returncode}"
        second = subprocess.run(cmd, env={k: v for k, v in os.environ.items() if k != "CRASH_AT"}, capture_output=True, text=True)
        assert second.returncode == 0, second.stderr
        db = sqlite3.connect(os.path.join(folder, "payments.db"))
        total = db.execute("SELECT COUNT(*) FROM refunds").fetchone()[0]
        db.close()
        return total


class CrashAndReplay(unittest.TestCase):
    POINTS = ("before_refund", "after_refund", "saved_refund")

    def test_broken_agent_refunds_twice(self):
        self.assertEqual([refunds_after_crash("broken", p) for p in self.POINTS], [1, 2, 2])

    def test_fixed_agent_refunds_once(self):
        self.assertEqual([refunds_after_crash("fixed", p) for p in self.POINTS], [1, 1, 1])


class Reliability(unittest.TestCase):
    def test_matches_exact_decimal_arithmetic(self):
        for steps, p in ((100, "0.99"), (100, "0.999"), (7, "0.8")):
            self.assertAlmostEqual(rel.run_success(steps, float(p)), float(Decimal(p) ** steps), places=12)

    def test_known_values(self):
        self.assertEqual(f"{rel.run_success(100, 0.99):.1%}", "36.6%")
        self.assertEqual(f"{rel.run_success(100, 0.999):.1%}", "90.5%")

    def test_retries_match_a_simulation(self):
        rng = random.Random(7)
        runs, steps, p, retries = 20000, 20, 0.9, 1
        done = sum(all(any(rng.random() < p for _ in range(retries + 1)) for _ in range(steps)) for _ in range(runs))
        self.assertAlmostEqual(rel.run_success(steps, p, retries), done / runs, delta=0.012)

    def test_target_is_the_inverse(self):
        self.assertAlmostEqual(rel.run_success(100, rel.needed_per_step(100, 0.95)), 0.95, places=12)

    def test_rejects_a_percentage(self):
        bad = subprocess.run([sys.executable, str(SCRIPT), "--steps", "10", "--per-step", "99"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("0.99", bad.stderr)


if __name__ == "__main__":
    unittest.main()
