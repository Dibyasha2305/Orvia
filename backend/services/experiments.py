from statistics import mean
from agents.agent import Agent
from simulation.world import World

PERSONALITIES = {"balanced", "cautious", "adventurous"}
MODES = {"rules", "llm", "hybrid"}


def build_world(environment, agent_configs, initial_food=40, initial_water=40):
    title = "ORVIA Coordination Lab" if environment == "coordination_lab" else "ORVIA Survival Island"
    world = World(title, food=initial_food, water=initial_water)
    world.environment = environment
    world.messages = []
    if environment == "coordination_lab":
        # A constrained shared-resource scenario with a central rendezvous area.
        world.map_nodes = {"food": {"x": 40, "y": 40}, "water": {"x": 60, "y": 60}}
        world.movement_speed = 12
        world.resource_radius = 12
    for index, config in enumerate(agent_configs, start=1):
        mode = config.get("decision_mode", "rules")
        agent = Agent(
            agent_id=index,
            name=config.get("name", f"Agent {index}"),
            goal=config.get("goal", "Survive and gather resources"),
            decision_mode=mode,
            model=config.get("model", "qwen3:4b"),
            personality=config.get("personality", "balanced"),
            available_tools=config.get("available_tools")
        )
        agent.memory_enabled = config.get("memory_enabled", True)
        if not agent.memory_enabled:
            agent.memory = []
        world.add_agent(agent)
    return world


def calculate_metrics(world, requested_ticks):
    traces = world.traces
    events = world.events
    alive = [a for a in world.agents if a.needs["health"] > 0]
    total_actions = len(traces)
    successful = sum(1 for t in traces if t["success"])
    action_counts = {}
    source_counts = {}
    for trace in traces:
        action_counts[trace["action"]] = action_counts.get(trace["action"], 0) + 1
        source_counts[trace["source"]] = source_counts.get(trace["source"], 0) + 1
    llm_latencies = [t["latency_ms"] for t in traces if t["source"] == "llm"]
    rule_latencies = [t["latency_ms"] for t in traces if t["source"] == "rule"]
    agents = [{
        "id": a.agent_id, "name": a.name, "alive": a.needs["health"] > 0,
        "health": a.needs["health"], "hunger": a.needs["hunger"],
        "thirst": a.needs["thirst"], "energy": a.needs["energy"],
        "inventory": dict(a.inventory), "position": dict(a.position),
        "memory_items": len(a.memory)
    } for a in world.agents]
    return {
        "ticks_completed": world.tick,
        "tick_limit": requested_ticks,
        "survival_rate": round(len(alive) / max(1, len(world.agents)) * 100, 2),
        "agents_alive": len(alive), "agent_count": len(world.agents),
        "mean_health": round(mean([a.needs["health"] for a in world.agents]), 2) if agents else 0,
        "mean_hunger": round(mean([a.needs["hunger"] for a in world.agents]), 2) if agents else 0,
        "mean_thirst": round(mean([a.needs["thirst"] for a in world.agents]), 2) if agents else 0,
        "mean_energy": round(mean([a.needs["energy"] for a in world.agents]), 2) if agents else 0,
        "decision_success_rate": round(successful / max(1, total_actions) * 100, 2),
        "decisions": total_actions, "successful_decisions": successful,
        "failed_decisions": total_actions - successful,
        "average_decision_latency_ms": round(mean([t["latency_ms"] for t in traces]), 3) if traces else 0,
        "average_llm_latency_ms": round(mean(llm_latencies), 3) if llm_latencies else 0,
        "average_rule_latency_ms": round(mean(rule_latencies), 3) if rule_latencies else 0,
        "llm_decisions": source_counts.get("llm", 0),
        "messages_exchanged": len(getattr(world, "messages", [])),
        "team_survival_rate": 100.0 if world.agents and len(alive) == len(world.agents) else 0.0,
        "fallback_decisions": source_counts.get("rule_fallback", 0),
        "fallback_rate": round(source_counts.get("rule_fallback", 0) / max(1, total_actions) * 100, 2),
        "tool_execution_success_rate": round(successful / max(1, total_actions) * 100, 2),
        "goal_completion_rate": round(len(alive) / max(1, len(world.agents)) * 100, 2),
        "resource_efficiency": round(
            (sum(a.inventory["food"] + a.inventory["water"] for a in world.agents)
             + sum(1 for event in events if event["success"] and event["action"].startswith("collect_")))
            / max(1, total_actions), 3
        ),
        "communication_count": len(getattr(world, "messages", [])),
        "action_counts": action_counts,
        "source_counts": source_counts,
        "world_food_remaining": world.food, "world_water_remaining": world.water,
        "food_collected": sum(1 for e in events if e["action"] == "collect_food" and e["success"]),
        "water_collected": sum(1 for e in events if e["action"] == "collect_water" and e["success"]),
        "agents": agents,
        "reproducibility_note": "Rules-based runs are deterministic for a fixed configuration because the current environment has no stochastic transitions. The seed is recorded for provenance; Ollama outputs may vary between runs.",
        "goal_completion_definition": "For the current Survival Island benchmark, goal completion is proxied by agents alive at the end of the trial. Custom natural-language goals are not yet independently verified."
    }


def run_trial(environment, agent_configs, tick_limit, seed, initial_food=40, initial_water=40):
    # The current Survival Island engine contains no random transitions. The seed is
    # recorded for reproducibility/future stochastic environments.
    world = build_world(environment, agent_configs, initial_food, initial_water)
    for _ in range(tick_limit):
        if not any(a.needs["health"] > 0 for a in world.agents):
            break
        world.run_tick()
    return calculate_metrics(world, tick_limit), {
        "tick": world.tick, "food": world.food, "water": world.water,
        "agents": [{"id": a.agent_id, "name": a.name, "needs": dict(a.needs),
                    "inventory": dict(a.inventory), "position": dict(a.position),
                    "alive": a.needs["health"] > 0} for a in world.agents]
    }
