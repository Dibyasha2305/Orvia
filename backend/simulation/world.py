
import math


class World:
    def __init__(self, name, food, water):
        self.name = name
        self.food = food
        self.water = water

        self.agents = []
        self.tick = 0
        self.events = []
        self.traces = []
        self.trace_sequence = 0
        self.messages = []
        self.environment = "survival_island"
        self.coordination_assignments = {}
        self.shared_goal = "Keep the team alive while maintaining shared resources."

        self.map_nodes = {
            "food": {"x": 25, "y": 30},
            "water": {"x": 65, "y": 70}
        }

        self.movement_speed = 15
        self.resource_radius = 10

    def add_agent(self, agent):
        spawn_positions = [
            {"x": 28, "y": 48},
            {"x": 70, "y": 52}
        ]

        agent.position = spawn_positions[
            len(self.agents) % len(spawn_positions)
        ].copy()

        self.agents.append(agent)
        print(f"{agent.name} has entered {self.name}!")

    def distance_to_resource(self, agent, resource):
        node = self.map_nodes[resource]

        dx = node["x"] - agent.position["x"]
        dy = node["y"] - agent.position["y"]

        return math.sqrt(dx * dx + dy * dy)

    def is_at_resource(self, agent, resource):
        return (
            self.distance_to_resource(agent, resource)
            <= self.resource_radius
        )

    def record_action(self, agent, action, success, reason=None):
        agent.observe_execution(action, success, reason, tick=self.tick)

        self.events.append({
            "tick": self.tick,
            "agent": agent.name,
            "agent_id": agent.agent_id,
            "action": action,
            "success": success,
            "reason": reason,
            "position": agent.position.copy()
        })

        self.events = self.events[-200:]

    def record_decision(
        self,
        agent,
        decision,
        success,
        result_reason=None,
        result_event=None
    ):
        self.trace_sequence += 1

        trace = {
            "trace_id": f"{self.tick}-{agent.agent_id}-{self.trace_sequence}",
            "tick": self.tick,
            "agent": agent.name,
            "agent_id": agent.agent_id,
            "source": decision["source"],
            "reason": decision["reason"],
            "action": decision["action"],
            "amount": decision["amount"],
            "latency_ms": decision["latency_ms"],
            "success": bool(success),
            "result_reason": result_reason,
            "result_event": result_event,
            "position": agent.position.copy(),
            "goal": decision.get("goal", agent.goal),
            "observation": decision.get("observation", {}),
            "plan": decision.get("plan"),
            "memory_retrieved": decision.get("memory_retrieved", []),
            "replanning_count": decision.get("replanning_count", agent.replanning_count)
        }

        self.traces.append(trace)
        self.traces = self.traces[-500:]

    def collect_resource(self, agent, resource, amount=3):
        if agent.needs["health"] <= 0:
            return False

        if resource not in ("food", "water"):
            return False

        if not self.is_at_resource(agent, resource):
            self.record_action(
                agent,
                f"collect_{resource}",
                False,
                "Not at resource node"
            )
            return False

        available = getattr(self, resource)

        if available <= 0:
            self.record_action(
                agent,
                f"collect_{resource}",
                False,
                f"No {resource} remaining"
            )
            agent.current_target = None
            return False

        if agent.needs["energy"] < 5:
            self.record_action(
                agent,
                f"collect_{resource}",
                False,
                "Insufficient energy"
            )
            return False

        amount = min(amount, 5, available)

        if amount <= 0:
            return False

        setattr(self, resource, available - amount)
        agent.inventory[resource] += amount

        agent.needs["energy"] = max(
            0,
            agent.needs["energy"] - 5
        )

        if agent.current_target == resource:
            agent.current_target = None

        print(f"{agent.name} collected {amount} {resource}!")

        self.record_action(
            agent,
            f"collect_{resource}",
            True,
            f"Collected {amount} {resource}"
        )

        return True

    def move_agent(self, agent, resource):
        if resource not in ("food", "water"):
            return False

        target = self.map_nodes[resource]
        current = agent.position

        if getattr(self, resource) <= 0:
            agent.current_target = None

            self.record_action(
                agent,
                f"move_to_{resource}",
                False,
                f"No {resource} remaining"
            )
            return False

        if self.is_at_resource(agent, resource):
            return self.collect_resource(
                agent,
                resource,
                min(5, getattr(self, resource))
            )

        if agent.needs["energy"] < 5:
            self.record_action(
                agent,
                f"move_to_{resource}",
                False,
                "Insufficient energy"
            )
            return False

        dx = target["x"] - current["x"]
        dy = target["y"] - current["y"]

        distance = math.sqrt(dx * dx + dy * dy)

        if distance == 0:
            return self.collect_resource(
                agent,
                resource,
                min(5, getattr(self, resource))
            )

        travel = min(self.movement_speed, distance)
        ratio = travel / distance

        current["x"] = round(
            current["x"] + dx * ratio, 2
        )
        current["y"] = round(
            current["y"] + dy * ratio, 2
        )

        agent.needs["energy"] = max(
            0,
            agent.needs["energy"] - 5
        )

        arrived = self.is_at_resource(agent, resource)

        print(
            f"{agent.name} moved toward {resource}: "
            f"({current['x']}, {current['y']})"
        )

        self.record_action(
            agent,
            f"move_to_{resource}",
            True,
            "Arrived at resource node"
            if arrived else "Moving toward resource"
        )

        if arrived:
            self.collect_resource(
                agent,
                resource,
                min(5, getattr(self, resource))
            )

        return True

    def update_needs(self, agent):
        agent.needs["hunger"] = min(
            100,
            agent.needs["hunger"] + 5
        )

        agent.needs["thirst"] = min(
            100,
            agent.needs["thirst"] + 7
        )

        if agent.needs["hunger"] >= 100:
            agent.needs["health"] = max(
                0,
                agent.needs["health"] - 5
            )

        if agent.needs["thirst"] >= 100:
            agent.needs["health"] = max(
                0,
                agent.needs["health"] - 8
            )

    def execute_action(self, agent, action, amount):
        if agent.needs["health"] <= 0:
            return False
        if action != "do_nothing" and action not in getattr(agent, "available_tools", []):
            self.record_action(agent, action, False, "Tool is not enabled for this agent")
            return False

        if action in {"move_to_food", "move_to_water"}:
            if isinstance(amount, bool) or amount != 0:
                self.record_action(
                    agent, action, False, "Invalid amount"
                )
                return False

            resource = (
                "food" if action == "move_to_food" else "water"
            )
            return self.move_agent(agent, resource)

        if action in {"collect_food", "collect_water"}:
            if (
                isinstance(amount, bool)
                or not isinstance(amount, int)
                or not 1 <= amount <= 5
            ):
                self.record_action(
                    agent, action, False, "Invalid amount"
                )
                return False

            resource = (
                "food" if action == "collect_food" else "water"
            )
            return self.collect_resource(agent, resource, amount)

        if action in {"share_food", "share_water"}:
            if isinstance(amount, bool) or amount != 1:
                self.record_action(agent, action, False, "Sharing amount must be 1")
                return False
            resource = "food" if action == "share_food" else "water"
            teammate = next((
                other for other in self.agents
                if other.agent_id != agent.agent_id
                and other.needs["health"] > 0
                and other.inventory[resource] <= 0
            ), None)
            if teammate is None or agent.inventory[resource] <= 1:
                self.record_action(agent, action, False, "No eligible teammate or no surplus resource")
                return False
            agent.inventory[resource] -= 1
            teammate.inventory[resource] += 1
            self.record_action(agent, action, True, f"Shared 1 {resource} with {teammate.name}")
            self.messages.append({
                "tick": self.tick, "sender": agent.name, "recipient": teammate.name,
                "type": "resource_transfer", "content": f"Transferred 1 {resource}."
            })
            return True

        if action in {"eat", "drink"}:
            if isinstance(amount, bool) or amount != 1:
                self.record_action(
                    agent, action, False, "Invalid amount"
                )
                return False

        elif action in {"rest", "do_nothing"}:
            if isinstance(amount, bool) or amount != 0:
                self.record_action(
                    agent, action, False, "Invalid amount"
                )
                return False

        else:
            self.record_action(
                agent, action, False, "Unknown action"
            )
            return False

        success = False
        reason = None

        if action == "eat":
            if agent.inventory["food"] > 0:
                agent.inventory["food"] -= 1
                agent.needs["hunger"] = max(
                    0,
                    agent.needs["hunger"] - 40
                )
                success = True
            else:
                reason = "No food in inventory"

        elif action == "drink":
            if agent.inventory["water"] > 0:
                agent.inventory["water"] -= 1
                agent.needs["thirst"] = max(
                    0,
                    agent.needs["thirst"] - 45
                )
                success = True
            else:
                reason = "No water in inventory"

        elif action == "rest":
            agent.needs["energy"] = min(
                100,
                agent.needs["energy"] + 25
            )
            success = True

        elif action == "do_nothing":
            success = True

        self.record_action(agent, action, success, reason)
        return success

    def coordinate_agents(self):
        """Allocate complementary resource roles and publish them on the shared blackboard."""
        if self.environment != "coordination_lab":
            return
        resources = ["food", "water"]
        alive_agents = [agent for agent in self.agents if agent.needs["health"] > 0]
        for index, agent in enumerate(alive_agents):
            resource = resources[index % len(resources)]
            agent.coordination_task = resource
            assignment = {
                "tick": self.tick,
                "sender": "ORVIA_COORDINATOR",
                "recipient": agent.name,
                "type": "task_assignment",
                "content": f"Collect and maintain the shared {resource} reserve.",
                "resource": resource
            }
            self.messages.append(assignment)
        self.messages = self.messages[-200:]

    def display_status(self):
        print(f"\n--- {self.name} ---")
        print(f"Tick: {self.tick}")
        print(f"World Food: {self.food}")
        print(f"World Water: {self.water}")

        for agent in self.agents:
            print(
                f"\n{agent.name} | "
                f"Position: {agent.position} | "
                f"Target: {agent.current_target} | "
                f"Hunger: {agent.needs['hunger']} | "
                f"Thirst: {agent.needs['thirst']} | "
                f"Energy: {agent.needs['energy']} | "
                f"Health: {agent.needs['health']} | "
                f"Inventory: {agent.inventory}"
            )

    def run_tick(self):
        self.tick += 1
        print(f"\n       TICK {self.tick}       ")
        self.coordinate_agents()

        for agent in self.agents:
            if agent.needs["health"] <= 0:
                print(f"{agent.name} is no longer alive.")
                continue

            self.update_needs(agent)

            if agent.needs["health"] <= 0:
                print(f"{agent.name} died from survival needs.")
                continue

            decision = agent.make_decision(self)
            action = decision["action"]
            amount = decision["amount"]

            print(
                f"\n{agent.name} decided: {action} "
                f"| Source: {decision['source']} "
                f"| Amount: {amount}"
            )

            # Capture this decision's events only. Automatic side effects
            # (such as collection after movement) remain separate events.
            event_start = len(self.events)
            success = self.execute_action(agent, action, amount)
            decision_events = [
                event for event in self.events[event_start:]
                if event["agent_id"] == agent.agent_id
                and event["tick"] == self.tick
            ]

            matching_event = next(
                (
                    event for event in decision_events
                    if event["action"] == action
                ),
                decision_events[0] if decision_events else None
            )

            result_reason = (
                matching_event["reason"]
                if matching_event else (
                    "Action completed without a recorded event."
                    if success else "Action failed without a recorded event."
                )
            )

            self.record_decision(
                agent,
                decision,
                success,
                result_reason,
                matching_event
            )
            self.messages.append({
                "tick": self.tick,
                "sender": agent.name,
                "recipient": "all",
                "type": "status",
                "content": (
                    f"action={action}; health={agent.needs['health']}; "
                    f"hunger={agent.needs['hunger']}; thirst={agent.needs['thirst']}; "
                    f"target={agent.current_target}"
                )
            })
            self.messages = self.messages[-200:]

        self.display_status()
