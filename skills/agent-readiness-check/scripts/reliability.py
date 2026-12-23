#!/usr/bin/env python3
"""How often does a multi-step agent run finish?

Assumes each step fails independently. With --retries, also assumes every
failure is noticed and that a retry has the same chance of working.

  python3 reliability.py --steps 100 --per-step 0.99
  python3 reliability.py --steps 100 --per-step 0.99 --retries 1
  python3 reliability.py --steps 100 --target 0.95
"""
import argparse


def with_retries(per_step: float, retries: int = 0) -> float:
    """Chance that one step works within 1 + retries attempts."""
    return 1 - (1 - per_step) ** (retries + 1)


def run_success(steps: int, per_step: float, retries: int = 0) -> float:
    """Chance that every step works."""
    return with_retries(per_step, retries) ** steps


def needed_per_step(steps: int, target: float) -> float:
    """Per-step rate needed for the whole run to reach the target."""
    return target ** (1 / steps)


def rate(text: str) -> float:
    value = float(text)
    if not 0 < value <= 1:
        raise argparse.ArgumentTypeError("use a rate above 0 and up to 1, for example 0.99")
    return value


def count(text: str) -> int:
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("cannot be negative")
    return value


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--steps", type=count, required=True, help="model calls plus tool calls in one run")
    p.add_argument("--per-step", type=rate, help="share of steps that work, for example 0.99")
    p.add_argument("--retries", type=count, default=0, help="extra attempts per step")
    p.add_argument("--target", type=rate, help="success rate you want for the whole run")
    a = p.parse_args()
    if a.steps == 0:
        p.error("--steps must be at least 1")
    if a.per_step is None and a.target is None:
        p.error("give --per-step, --target or both")
    if a.per_step is not None:
        extra = f", {a.retries} retries per step" if a.retries else ", no recovery"
        print(f"{a.steps} steps at {a.per_step:.4%} each{extra}: {run_success(a.steps, a.per_step, a.retries):.1%} of runs finish")
    if a.target is not None:
        print(f"To finish {a.target:.1%} of {a.steps}-step runs, each step must work {needed_per_step(a.steps, a.target):.4%} of the time")
    print("Assumes steps fail independently. Real failures often cluster, so measure your own runs.")


if __name__ == "__main__":
    main()
