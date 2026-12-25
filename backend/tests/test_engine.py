from services.experiments import run_trial
from agents.agent import Agent
from simulation.world import World


def test_rule_world_records_one_trace_per_agent_per_tick():
    world = World("test", food=40, water=40)
    world.add_agent(Agent(1, "A", decision_mode="rules"))
    world.add_agent(Agent(2, "B", decision_mode="rules"))
    world.run_tick()
    assert len(world.traces) == 2
    assert {trace["agent_id"] for trace in world.traces} == {1, 2}
    assert len(world.messages) == 2


def test_memory_can_be_disabled():
    world = World("test", food=40, water=40)
    agent = Agent(1, "A", decision_mode="rules")
    agent.memory_enabled = False
    world.add_agent(agent)
    world.run_tick()
    assert agent.memory == []


def test_rule_trial_is_reproducible_for_same_configuration():
    configs = [
        {"name": "A", "decision_mode": "rules", "personality": "balanced"},
        {"name": "B", "decision_mode": "rules", "personality": "cautious"},
    ]
    first, first_state = run_trial("survival_island", configs, 12, 99)
    second, second_state = run_trial("survival_island", configs, 12, 99)
    # Latency is measured wall-clock time and is intentionally nondeterministic.
    first.pop("average_decision_latency_ms")
    second.pop("average_decision_latency_ms")
    first.pop("average_rule_latency_ms")
    second.pop("average_rule_latency_ms")
    assert first == second
    assert first_state == second_state


def test_coordination_environment_changes_scenario_and_emits_messages():
    configs = [{"name": "A", "decision_mode": "rules", "personality": "balanced"}]
    metrics, state = run_trial("coordination_lab", configs, 3, 1)
    assert metrics["messages_exchanged"] >= 3
    assert state["tick"] == 3


def test_decision_trace_contains_observation_plan_and_memory():
    world = World("trace-test", food=40, water=40)
    agent = Agent(1, "Scout", decision_mode="rules")
    world.add_agent(agent)
    world.run_tick()
    trace = world.traces[0]
    assert trace["goal"] == agent.goal
    assert "needs" in trace["observation"]
    assert "selected_action" in trace["plan"]
    assert "memory_retrieved" in trace


def test_coordination_lab_assigns_distinct_tasks():
    world = World("coordination-test", food=40, water=40)
    world.environment = "coordination_lab"
    world.add_agent(Agent(1, "Food Scout", decision_mode="rules"))
    world.add_agent(Agent(2, "Water Scout", decision_mode="rules"))
    world.run_tick()
    assert world.agents[0].coordination_task == "food"
    assert world.agents[1].coordination_task == "water"
    assert any(message["type"] == "task_assignment" for message in world.messages)


def test_memory_retrieval_respects_memory_setting():
    agent = Agent(1, "Memory Scout", decision_mode="rules")
    agent.record_memory("move_to_water", True, "water shortage", tick=1)
    assert agent.retrieve_memories("water", limit=2)
    agent.memory_enabled = False
    assert agent.retrieve_memories("water", limit=2) == []


def test_tool_permissions_are_enforced_by_world():
    world = World("permissions", food=40, water=40)
    agent = Agent(1, "Restricted", decision_mode="rules", available_tools=["rest"])
    world.add_agent(agent)
    assert world.execute_action(agent, "move_to_food", 0) is False
    assert world.events[-1]["reason"] == "Tool is not enabled for this agent"


def test_coordination_lab_can_transfer_surplus_resource():
    world = World("sharing", food=40, water=40)
    world.environment = "coordination_lab"
    donor = Agent(1, "Donor", decision_mode="rules")
    recipient = Agent(2, "Recipient", decision_mode="rules")
    donor.inventory["water"] = 3
    recipient.inventory["water"] = 0
    recipient.needs["thirst"] = 80
    world.add_agent(donor)
    world.add_agent(recipient)
    assert world.execute_action(donor, "share_water", 1) is True
    assert donor.inventory["water"] == 2
    assert recipient.inventory["water"] == 1
    assert world.messages[-1]["type"] == "resource_transfer"
