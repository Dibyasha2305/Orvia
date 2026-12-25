# ORVIA Recruiter Demo (3–4 minutes)

## 1. Introduce the system (20 seconds)
ORVIA is a local-first agent experimentation lab. It lets a developer configure agents, run them in resource-constrained environments, inspect their execution cycle and compare controlled trials.

## 2. Configure an agent (35 seconds)
Open Agent Studio. Create a profile with a clear goal, choose rules/LLM/hybrid, select a personality, enable memory and choose its permitted tools. Save the profile and launch it.

## 3. Run Survival Island (40 seconds)
Select Survival Island in the Simulation view. Initialize and advance several ticks. Point out needs, inventory, map positions and event history.

## 4. Inspect the agent cycle (45 seconds)
Open a decision trace and expand “Inspect Agent Cycle”. Explain the observation, goal, plan, selected action, retrieved memory, execution result and replanning count. Demonstrate how the tool allowlist is enforced.

## 5. Demonstrate coordination (45 seconds)
Switch the Simulation environment to Coordination Lab. Initialize two agents. Show complementary food/water assignments, blackboard task messages and resource transfer when a teammate has an urgent need and no inventory.

## 6. Evaluate behaviour (45 seconds)
Open Experiment Lab. Run repeated rule-based trials, then compare with an LLM/hybrid or memory-disabled configuration. Explain the seed, trial configuration, mean and standard deviation. State clearly that Ollama latency and outputs can vary between runs.

## 7. Close (10 seconds)
Summarize the engineering: FastAPI simulation engine, controlled action tools, Ollama integration, per-agent memory, shared coordination state, PostgreSQL experiment persistence and React observability UI.

## Demo preparation
- Start PostgreSQL and verify it is healthy.
- Start Ollama and pull the model if demonstrating LLM calls.
- Start backend and frontend.
- Run one short rule-based experiment in advance so history contains a completed result.
- Avoid claiming arbitrary natural-language goals are formally evaluated; current goal completion is a survival proxy.
