# ORVIA Recruiter Edition — Build Verification

## Changes included in this package

- Existing Survival Island engine retained.
- Simulation view can select Survival Island or Coordination Lab.
- Agent lifecycle captures observation, working state, a plan, selected tool/action and execution outcome.
- Bounded episodic memory retrieval is included in LLM decision context.
- Failed movement/collection outcomes invalidate the active target and increment replanning count.
- Agent profiles persist a configurable tool allowlist; backend validates the list and execution enforces it.
- Coordination Lab assigns complementary food/water roles through a shared blackboard and supports one-unit resource transfers to teammates with urgent needs.
- Decision traces expose goal, observation, plan, retrieved memory and replanning count.
- Experiment summaries include mean and population standard deviation, plus goal-completion proxy, tool success, resource-efficiency proxy, communication and fallback metrics.
- Only completed experiments can be compared.
- Light/dark theme toggle is included and persists the selection in local storage.
- Frontend API base URL can be configured with `VITE_API_URL`.

## Verification performed in this packaging environment

- Backend Python compilation: passed.
- Backend test suite: **10 passed** using SQLite.
- Tests cover simulation traces, memory enable/disable, same-configuration rule-run reproducibility, Coordination Lab task assignment, resource transfer, tool permission enforcement and API experiment persistence/comparison.
- Frontend JSX/TSX syntax transpilation check: **0 diagnostics**.

## Not verified here

- Full Vite production build: not verified. The uploaded `node_modules` contained Windows-native optional dependencies and could not run in this Linux packaging environment. Run `npm install` and `npm run build` on the target Windows machine.
- Live PostgreSQL/Docker connection: not run in this packaging environment. The project includes the PostgreSQL driver, Docker Compose service and additive migration for the new agent tool column.
- Live Ollama inference: not run here. Verify using `/ollama/status` and a short LLM trial on the target machine.
- Public cloud deployment: not included. This is a reliable local-first demo package.

## Important limitations to disclose

- Working and episodic memory are held in agent runtime memory for the duration of an agent instance; they are not durable across backend restarts.
- Coordination Lab uses deterministic complementary role assignment and rule-based resource transfer. It is a bounded coordination demonstration, not emergent negotiation.
- `goal_completion_rate` currently uses survival at trial end as a proxy. Arbitrary natural-language goals are not independently verified.
- `resource_efficiency` is a simple benchmark-specific proxy.
- Rule-based runs are deterministic for the current non-stochastic environment. Seeds are recorded as provenance; they do not yet drive random environment transitions. Ollama results may vary.
