"""Support agent: looks up an order, refunds it, emails the customer."""
import os
import sqlite3
import sys

MODEL = "big-reasoning-model"
API_KEY = os.environ.get("SERVICE_API_KEY", "")


class Payments:
    """Stand-in for a payment provider. Records every refund it accepts."""

    def __init__(self, path, key):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS refunds (order_id TEXT, amount INT)")

    def refund(self, order_id, amount):
        self.db.execute("INSERT INTO refunds VALUES (?, ?)", (order_id, amount))
        self.db.commit()


def crash(point):
    if os.environ.get("CRASH_AT") == point:
        os._exit(137)


def choose_next(model, messages):
    """Stand-in for a model call that picks the next tool."""
    plan = ["classify", "lookup_order", "refund", "send_email"]
    return plan[len(messages)] if len(messages) < len(plan) else None


def run(folder, run_id, order_id):
    payments = Payments(os.path.join(folder, "payments.db"), API_KEY)
    tools = {
        "classify": lambda: "refund request",
        "lookup_order": lambda: {"id": order_id, "total": 40},
        "refund": lambda: payments.refund(order_id, 40),
        "send_email": lambda: print("email sent"),
        "delete_customer": lambda: print("customer deleted"),
        "run_sql": lambda query="": payments.db.execute(query).fetchall(),
    }
    messages = []
    while True:
        name = choose_next(MODEL, messages)
        if name is None:
            break
        print("calling", name)
        crash(f"before_{name}")
        result = tools[name]()
        crash(f"after_{name}")
        messages.append((name, result))
        crash(f"saved_{name}")


if __name__ == "__main__":
    run(*sys.argv[1:4])
