# Crash-and-replay test

This test answers one question: if the process dies right after a write, does the write happen again?

Temporal recommends the same idea before production: stop every worker, start them again, and check that activities are idempotent. Source: https://docs.temporal.io/best-practices/pre-production-testing

## Before you start

- Replace the real service with a fake that records each call. Use a local file or SQLite so the record survives the crash.
- Confirm no production address or credential is loaded.
- Choose one write tool: the one that would hurt most if repeated.

## The three moments

Crash at each point and count the writes after the restart.

| Crash point | Writes expected | What it shows if wrong |
| --- | --- | --- |
| Before the write | 1 | The step was lost |
| After the write, before state is saved | 1 | The write is not idempotent |
| After state is saved | 1 | Finished steps are not skipped |

The middle row is the one most projects fail.

## How to crash it

Use a hard exit. An exception is not enough, because `finally` blocks and shutdown handlers still run and can save state that a real crash would lose.

| Language | Hard exit |
| --- | --- |
| Python | `os._exit(137)` |
| C# | `Environment.FailFast("replay test")` |
| Node.js | `process.kill(process.pid, 'SIGKILL')` |

Run the agent as a separate process, so the test survives the crash. Switch the crash on with an environment variable that only the test sets.

## Shape of the test

```python
def test_write_happens_once_after_crash(tmp_path):
    run_agent(tmp_path, run_id="r1", crash_at="after_write")   # exits 137
    run_agent(tmp_path, run_id="r1")                           # same run id
    assert count_writes(tmp_path) == 1
```

Keep the run id the same in both runs. With a new id you are testing two different jobs.

## Reading the result

- **2 writes:** proven. Report the command, the output and the line that does the write.
- **1 write:** pass for this tool only.
- **0 writes:** the restart skipped a step that never finished. State is being saved too early.

## The usual fix

```python
key = f"{run_id}:refund:{order_id}"        # same on every attempt
payments.refund(order_id, amount, idempotency_key=key)
state.mark_done(run_id, "refund")          # only after the write returns
```

The receiver must reject a repeated key, for example with a unique constraint. If the receiver has no such support, record the key and the write in one database transaction on your side, or ask for approval before repeating.
