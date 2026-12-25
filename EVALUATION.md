# ORVIA Evaluation Guide

## Supported experiment dimensions

- Rule-based vs Ollama-assisted policies.
- Memory enabled vs disabled.
- Survival Island vs Coordination Lab.
- Personality profiles.
- Single-agent vs multi-agent runs.

## Metrics

- `survival_rate`: percentage of agents alive at the end of a trial.
- `goal_completion_rate`: currently a survival proxy; arbitrary natural-language goals are not independently evaluated.
- `decision_success_rate` / `tool_execution_success_rate`: successful decision executions divided by recorded decisions.
- `average_decision_latency_ms`: mean wall-clock latency for decisions.
- `average_llm_latency_ms`: mean latency for LLM-sourced decisions.
- `fallback_rate`: rule-fallback decisions divided by total decisions.
- `resource_efficiency`: a simple resource/decision proxy for this benchmark, not a universal score.
- `communication_count`: number of messages recorded in the world blackboard.

Each experiment stores its configuration, trial seeds, trial metrics and final states. Aggregate summaries report the mean and population standard deviation across trials.

## Reproducibility

The current rule-based environments contain no stochastic transitions. Identical configurations therefore produce identical state outcomes; seeds are recorded as experiment provenance and are ready for future stochastic extensions. Ollama outputs may vary by model/runtime and should not be represented as bit-for-bit reproducible.

## Interpreting results

Do not compare failed/running experiments. Compare completed experiments with matching environments, trial counts and tick limits where possible. Report local model, model version and hardware when discussing LLM latency.
