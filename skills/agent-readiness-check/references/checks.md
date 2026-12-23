# The six checks

For each check: what to look for, what counts as a pass, what counts as a gap, and the smallest useful fix. Search terms are starting points, not a complete list.

## Contents

1. [Step safety and checkpoints](#1-step-safety-and-checkpoints)
2. [Tool access](#2-tool-access)
3. [Agent identity](#3-agent-identity)
4. [Orchestration](#4-orchestration)
5. [Model routing](#5-model-routing)
6. [Tracing and grading](#6-tracing-and-grading)

---

## 1. Step safety and checkpoints

**Question:** if the process dies halfway, does the next run continue, and does any write happen twice?

**Look for**

- State saved after each step to something that survives a restart: a database, a queue, a durable workflow engine.
- A stable key passed with every write: `idempotency_key`, `Idempotency-Key`, `dedup`, `ON CONFLICT`, `upsert`, a unique constraint.
- Durable engines: `DurableTask`, `ConfigureDurableAgents`, `TaskOrchestrationContext`, `temporalio`, `@workflow.defn`, `checkpointer=`, `checkpoint_storage`.

**Pass:** finished steps are skipped after a restart, and every write carries a key that the receiving side uses to reject duplicates.

**Gap**

- Run state lives only in memory: a list of messages, a local variable, a singleton.
- A key is created with `uuid4()`, `Guid.NewGuid()` or the current time *inside* the step. A new attempt gets a new key, so nothing is deduplicated.
- The code checks "did I already do this?" and then writes, as two separate operations. Two workers can pass the check together.

**Fix:** build the key from values that do not change between attempts, such as `run_id + step_name + business_id`. Save the step result only after the write returns. Let the receiver enforce uniqueness.

**Why a durable engine is not enough:** activities run at least once, so an unfinished one can run again.

Sources:
- Durable Task programming model: https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview
- Durable agents, including the note on external side effects: https://learn.microsoft.com/en-us/azure/durable-task/sdks/durable-agents-microsoft-agent-framework
- Temporal, make activities idempotent: https://docs.temporal.io/develop/python/best-practices/error-handling

---

## 2. Tool access

**Question:** can the agent do its job through a small, described set of tools, with the dangerous ones held back?

**Look for**

- Tool definitions: `@tool`, `[McpServerTool]`, `AIFunctionFactory.Create`, `registerTool`, `tools=[`.
- Browser or screen automation used to reach a service that has an API.
- An approval step before writes that cannot be undone.
- MCP annotations: `readOnlyHint`, `destructiveHint`, `idempotentHint`.

**Pass:** each tool does one thing, validates its input, and says whether it changes anything. Irreversible tools need approval or are not exposed.

**Gap**

- A general tool such as `run_sql(query)`, `http_request(url)` or `shell(cmd)` with no limits.
- A delete, pay or send tool the agent can call with no approval and no limit.
- Annotations used as the only protection. They are hints to the client. The server must still check.

**Fix:** replace the general tool with narrow ones. Put limits and permission checks inside the tool, not in the prompt. If other agents need this service, expose the same functions as MCP tools beside the existing API.

**Not applicable:** MCP itself, if nothing outside this project needs the tools.

Sources:
- MCP schema, tool annotations: https://modelcontextprotocol.io/specification/2026-07-28/schema
- What annotations can and cannot do: https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/
- OWASP ASI02, tool misuse: https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/

---

## 3. Agent identity

**Question:** when something goes wrong, can you tell which agent did it, who owns it, and what it was allowed to do?

**Look for**

- How each agent signs in: API keys in environment variables, a user's token passed through, managed or workload identity.
- The same key or service account used by several agents.
- Scopes or roles, and whether they match the tool map from Step 2.
- A named owner in config, tags or docs.

**Pass:** each agent has its own identity, only the permissions its tools need, and a named owner. Logs on the receiving side show which agent acted.

**Gap**

- Two or more agents share one credential.
- The agent uses an admin key, or a person's own login, for unattended work.
- An orchestrator hands its full access to a worker that needs one permission.

**Fix:** one identity per agent, then remove every permission the tool map does not need. On Azure, Microsoft Entra Agent ID is made for this. Elsewhere, use one service account or workload identity per agent.

Sources:
- OWASP ASI03, identity and privilege abuse: https://genai.owasp.org/agentic-applications-2026/asi03-identity-and-privilege-abuse/
- Microsoft Entra Agent ID: https://learn.microsoft.com/en-us/entra/agent-id/whats-new-agent-id

---

## 4. Orchestration

**Question:** is one part of the system clearly responsible for state, retries, limits and the final answer?

**Look for**

- The number of tools given to each agent.
- Who decides the next step, and where run state is held.
- Limits: maximum steps, timeout, maximum cost.
- Agents calling each other with no coordinator.

**Pass:** one owner of state and stopping rules. This can be a single agent, plain code or an orchestrator.

**Gap**

- No maximum number of steps, or no timeout.
- Two agents can write to the same record with no owner.
- One agent holds many unrelated tools *and* there is evidence it picks the wrong one: logs, failed evaluations or bug reports. A high count alone is something to watch, not a gap.

**Fix:** add limits first, because that is cheap. Split an agent only where the evidence shows confusion or where permissions differ. Keep state and retries in the orchestrator, not in the workers.

**Not applicable:** splitting into several agents, when one agent with a few related tools works.

---

## 5. Model routing

**Question:** does each call use a model that suits its difficulty?

**Look for**

- Model names, and whether every call uses the same one.
- Simple calls such as classifying, extracting or formatting sent to a reasoning model.
- Model names hard-coded in many places.
- Token counts and latency per call type.

**Pass:** the model is set in one place per call type, and the choice is backed by a measurement.

**Gap:** a large share of calls are simple, all go to the most expensive model, and the volume makes it matter. Show the count.

**Fix:** move model names into config. Test the cheaper model on the project's own examples before switching. A managed router is an option once there is a test set to judge it with.

**Not applicable:** low volume, or only one type of call.

Sources:
- Microsoft Foundry model router: https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-router

---

## 6. Tracing and grading

**Question:** can you replay what the agent did last Tuesday, and can you tell whether a change made it better?

**Look for**

- Spans for the run, each model call and each tool call, joined by one trace id: `UseOpenTelemetry`, `invoke_agent`, `execute_tool`, `gen_ai.`.
- A set of saved examples with expected results, run before a release.
- Prompt or personal data written to logs.

**Pass:** one trace covers a run from request to tool result, and a repeatable test set runs before prompts, models or tools change.

**Gap**

- Only `print` or free-text logs, with no id joining the steps.
- Prompts or models change with no test run.
- Sensitive content is logged with no decision behind it.

**Fix:** turn on the framework's OpenTelemetry support first. Then save 20 real runs, including failures, and grade them the same way each time. Keep the old examples when adding new ones, so a fix does not break what worked.

Sources:
- OpenTelemetry GenAI conventions (still in development, so names can change): https://github.com/open-telemetry/semantic-conventions-genai
- Microsoft Agent Framework observability: https://learn.microsoft.com/en-us/agent-framework/agents/observability
