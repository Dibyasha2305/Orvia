# ORVIA Agent Architecture

## Decision cycle

Each living agent executes a bounded cycle per simulation tick:

1. **Perceive** — capture position, needs, inventory, resource availability, nearby resource nodes and addressed blackboard messages.
2. **Update memory** — update working state and retrieve relevant episodic records when memory is enabled.
3. **Plan** — record the active goal, target and candidate action.
4. **Select action/tool** — use the selected policy while respecting the agent's configured tool allowlist.
5. **Execute** — `World.execute_action` validates permissions, arguments, resource availability, location and energy.
6. **Observe result** — record success/failure and outcome. Failed movement/collection invalidates the target and increments the replanning counter; the next tick creates a new plan.

## Policy modes

- `rules`: deterministic survival policy.
- `llm`: safety-critical eat/drink/rest actions remain rule-guarded; other choices can be requested from Ollama.
- `hybrid`: uses deterministic safety decisions and invokes Ollama for non-critical decisions.

LLM calls use Ollama's local `/api/chat` endpoint with a constrained JSON schema. Errors and invalid responses fall back to rules and are marked as `rule_fallback`.

## Memory

- Working memory: active goal, current task, last observation and last outcome.
- Episodic memory: bounded action/outcome records, retained for the agent instance lifetime.
- Shared memory: the world's bounded message blackboard, with addressed task assignments, status updates and resource-transfer notices.

Memory is intentionally lightweight and in-process. It is not a durable cross-restart memory store.

## Coordination Lab

The environment assigns complementary food/water collection tasks to agents and publishes task assignments to the shared blackboard. Agents can transfer a surplus unit of food or water to a teammate with an urgent need and empty inventory. This is a controlled coordination mechanic, not a claim of emergent negotiation.

## Trace fields

Decision traces include the selected action, source, latency, goal, observation snapshot, plan, retrieved episodes, execution result and replanning count.
