"""Support agent: looks up an order, refunds it, emails the customer."""
import json
import os
import sqlite3
import sys

MODELS = {"classify": "small-fast-model", "default": "big-reasoning-model"}
AGENT = {"id": "refund-agent", "owner": "payments team", "scopes": ["orders.read", "refunds.create", "email.send"]}
MAX_STEPS = 10


class Payments:
    """Stand-in for a payment provider that rejects a repeated key."""

    def __init__(self, path, agent_id):
        self.agent_id = agent_id
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS refunds (order_id TEXT, amount INT, key TEXT UNIQUE, agent TEXT)")

    def refund(self, order_id, amount, key):
        self.db.execute("INSERT OR IGNORE INTO refunds VALUES (?, ?, ?, ?)", (order_id, amount, key, self.agent_id))
        self.db.commit()


class State:
    """Finished steps, saved where a restart can read them."""

    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS steps (run_id TEXT, name TEXT, result TEXT, PRIMARY KEY (run_id, name))")

    def load(self, run_id):
        rows = self.db.execute("SELECT name, result FROM steps WHERE run_id = ? ORDER BY rowid", (run_id,))
        return [(name, json.loads(result)) for name, result in rows]

    def save(self, run_id, name, result):
        self.db.execute("INSERT OR REPLACE INTO steps VALUES (?, ?, ?)", (run_id, name, json.dumps(result)))
        self.db.commit()


def crash(point):
    if os.environ.get("CRASH_AT") == point:
        os._exit(137)


def choose_next(model, messages):
    """Stand-in for a model call that picks the next tool."""
    plan = ["classify", "lookup_order", "refund", "send_email"]
    return plan[len(messages)] if len(messages) < len(plan) else None


def trace(run_id, name, model):
    print(json.dumps({"trace_id": run_id, "agent": AGENT["id"], "tool": name, "model": model}))


def run(folder, run_id, order_id):
    payments = Payments(os.path.join(folder, "payments.db"), AGENT["id"])
    state = State(os.path.join(folder, "state.db"))
    tools = {
        "classify": lambda: "refund request",
        "lookup_order": lambda: {"id": order_id, "total": 40},
        "refund": lambda: payments.refund(order_id, 40, key=f"{run_id}:refund:{order_id}"),
        "send_email": lambda: "queued",
    }
    messages = state.load(run_id)
    for _ in range(MAX_STEPS):
        model = MODELS["classify"] if not messages else MODELS["default"]
        name = choose_next(model, messages)
        if name is None:
            return
        trace(run_id, name, model)
        crash(f"before_{name}")
        result = tools[name]()
        crash(f"after_{name}")
        state.save(run_id, name, result)
        messages.append((name, result))
        crash(f"saved_{name}")
    raise RuntimeError(f"stopped after {MAX_STEPS} steps")


if __name__ == "__main__":
    run(*sys.argv[1:4])
