
import json
import time
import urllib.request
import os


class Agent:
    def __init__(
        self,
        agent_id,
        name,
        goal=None,
        decision_mode="llm",
        model="qwen3:4b",
        personality=None,
        available_tools=None
    ):
        self.agent_id = agent_id
        self.name = name
        self.goal = goal
        self.decision_mode = decision_mode
        self.model = model
        self.available_tools = list(available_tools or [
            "move_to_food", "move_to_water", "collect_food",
            "collect_water", "eat", "drink", "rest",
            "share_food", "share_water"
        ])

        profiles = {
            "adventurous": {
                "risk_tolerance": 0.9,
                "food_priority": 0.6,
                "water_priority": 0.7,
                "gather_threshold": 2,
                "description": "Explores aggressively and gathers resources proactively."
            },
            "cautious": {
                "risk_tolerance": 0.3,
                "food_priority": 0.8,
                "water_priority": 0.9,
                "gather_threshold": 0,
                "description": "Conserves resources and prioritizes survival."
            },
            "balanced": {
                "risk_tolerance": 0.5,
                "food_priority": 0.7,
                "water_priority": 0.8,
                "gather_threshold": 1,
                "description": "Balances exploration and resource conservation."
            }
        }

        if personality is None:
            if name.lower() == "arav":
                personality = "adventurous"
            elif name.lower() == "navya":
                personality = "cautious"
            else:
                personality = "balanced"

        self.personality = personality.lower()
        self.traits = profiles.get(
            self.personality,
            profiles["balanced"]
        )

        self.inventory = {"food": 5, "water": 5}

        self.needs = {
            "hunger": 30,
            "thirst": 30,
            "energy": 100,
            "health": 100
        }

        # Working state is volatile and updated every decision cycle.
        self.working_memory = {
            "active_goal": goal or "Survive and gather resources",
            "current_task": None,
            "last_observation": {},
            "last_outcome": None
        }
        # Episodic memory stores compact action/outcome records.
        self.memory = []
        self.memory_enabled = True
        self.position = {"x": 50, "y": 50}
        self.current_target = None
        self.current_plan = None
        self.last_observation = {}
        self.last_retrieved_memories = []
        self.consecutive_failures = 0
        self.replanning_count = 0
        self.coordination_task = None

        self.llm_interval = 5
        self.last_llm_tick = -self.llm_interval

    def display_status(self):
        print(f"\nAgent: {self.name}")
        print(f"ID: {self.agent_id}")
        print(f"Personality: {self.personality}")
        print(f"Position: {self.position}")
        print(f"Target: {self.current_target}")
        print(f"Inventory: {self.inventory}")
        print(f"Needs: {self.needs}")

    def perceive(self, world):
        """Create a bounded observation snapshot before choosing an action."""
        observation = {
            "tick": world.tick,
            "environment": getattr(world, "environment", "survival_island"),
            "shared_goal": getattr(world, "shared_goal", None),
            "position": self.position.copy(),
            "needs": self.needs.copy(),
            "inventory": self.inventory.copy(),
            "resources": {"food": world.food, "water": world.water},
            "near_food": world.is_at_resource(self, "food"),
            "near_water": world.is_at_resource(self, "water"),
            "messages": [
                message for message in getattr(world, "messages", [])
                if message.get("recipient") in ("all", self.name)
            ][-5:]
        }
        self.last_observation = observation
        self.working_memory["last_observation"] = observation
        return observation

    def retrieve_memories(self, query=None, limit=4):
        """Retrieve recent, context-relevant episodes without external storage."""
        if not self.memory_enabled:
            self.last_retrieved_memories = []
            return []
        terms = set(str(query or "").lower().replace("_", " ").split())
        scored = []
        for item in self.memory:
            text = f"{item.get('action', '')} {item.get('reason', '')}".lower()
            score = sum(1 for term in terms if term in text)
            scored.append((score, item))
        scored.sort(key=lambda pair: (pair[0], pair[1].get("tick", 0)), reverse=True)
        selected = [item for score, item in scored if score > 0][:limit]
        if len(selected) < limit:
            selected.extend(self.memory[-(limit-len(selected)):])
        self.last_retrieved_memories = selected[-limit:]
        return self.last_retrieved_memories

    def record_memory(self, action, success, reason=None, tick=None):
        if not self.memory_enabled:
            return
        episode = {
            "tick": tick,
            "action": action,
            "success": bool(success),
            "reason": reason
        }
        self.memory.append(episode)
        self.memory = self.memory[-50:]
        self.working_memory["last_outcome"] = episode

    def observe_execution(self, action, success, reason, tick=None):
        """Update working memory and trigger a bounded replan after failures."""
        self.record_memory(action, success, reason, tick)
        if success:
            self.consecutive_failures = 0
            self.working_memory["current_task"] = self.current_target
        else:
            self.consecutive_failures += 1
            if self.consecutive_failures >= 1:
                self.replanning_count += 1
                self.current_plan = None
                if action.startswith("move_to_") or action.startswith("collect_"):
                    self.current_target = None
                self.working_memory["current_task"] = None

    def continue_target(self, world):
        resource = self.current_target

        if resource not in ("food", "water"):
            self.current_target = None
            return None

        if getattr(world, resource) <= 0:
            self.current_target = None
            return None

        # Continue gathering even when inventory is low but non-zero.
        # Stop only after reaching the target inventory level.
        target_inventory = 5

        if self.inventory[resource] >= target_inventory:
            self.current_target = None
            return None

        if world.is_at_resource(self, resource):
            remaining_capacity = (
                target_inventory - self.inventory[resource]
            )

            amount = min(
                5,
                remaining_capacity,
                getattr(world, resource)
            )

            if amount <= 0:
                self.current_target = None
                return None

            return {
                "action": f"collect_{resource}",
                "amount": amount
            }

        return {
            "action": f"move_to_{resource}",
            "amount": 0
        }

    def rule_based_decision(self, world):
        hunger = self.needs["hunger"]
        thirst = self.needs["thirst"]
        energy = self.needs["energy"]

        if energy <= 25:
            return {
                "action": "rest",
                "amount": 0
            }

        # In Coordination Lab, agents can transfer surplus resources to a teammate.
        if getattr(world, "environment", "") == "coordination_lab":
            for teammate in world.agents:
                if teammate.agent_id == self.agent_id or teammate.needs["health"] <= 0:
                    continue
                if teammate.needs["thirst"] >= 70 and teammate.inventory["water"] <= 0 and self.inventory["water"] > 1:
                    return {"action": "share_water", "amount": 1}
                if teammate.needs["hunger"] >= 75 and teammate.inventory["food"] <= 0 and self.inventory["food"] > 1:
                    return {"action": "share_food", "amount": 1}

        if thirst >= 70:
            if self.inventory["water"] > 0:
                self.current_target = None
                return {
                    "action": "drink",
                    "amount": 1
                }

            if world.water > 0:
                self.current_target = "water"
                return self.continue_target(world)

        if hunger >= 75:
            if self.inventory["food"] > 0:
                self.current_target = None
                return {
                    "action": "eat",
                    "amount": 1
                }

            if world.food > 0:
                self.current_target = "food"
                return self.continue_target(world)

        if self.current_target:
            decision = self.continue_target(world)

            if decision is not None:
                return decision

        if thirst >= 50:
            if self.inventory["water"] > 0:
                return {
                    "action": "drink",
                    "amount": 1
                }

            if world.water > 0:
                self.current_target = "water"
                return self.continue_target(world)

        if hunger >= 50:
            if self.inventory["food"] > 0:
                return {
                    "action": "eat",
                    "amount": 1
                }

            if world.food > 0:
                self.current_target = "food"
                return self.continue_target(world)

        # Coordination assignments prevent every agent from pursuing the same task.
        assigned = getattr(self, "coordination_task", None)
        if (
            getattr(world, "environment", "") == "coordination_lab"
            and assigned in ("food", "water")
            and energy >= 50
            and self.inventory[assigned] < 5
            and getattr(world, assigned) > 0
        ):
            self.current_target = assigned
            return self.continue_target(world)

        threshold = self.traits["gather_threshold"]

        if energy >= 50:
            if (
                self.inventory["food"] <= threshold
                and world.food > 0
            ):
                self.current_target = "food"
                return self.continue_target(world)

            if (
                self.inventory["water"] <= threshold
                and world.water > 0
            ):
                self.current_target = "water"
                return self.continue_target(world)

        return {
            "action": "do_nothing",
            "amount": 0
        }

    def explain_rule_decision(self, action):
        hunger = self.needs["hunger"]
        thirst = self.needs["thirst"]
        energy = self.needs["energy"]

        explanations = {
            "rest": f"Energy is critically low ({energy}%).",
            "eat": f"Hunger is elevated ({hunger}%). Using available food.",
            "drink": f"Thirst is elevated ({thirst}%). Using available water.",
            "collect_food": "Agent is collecting food at the resource node.",
            "collect_water": "Agent is collecting water at the resource node.",
            "do_nothing": "No immediate survival action is required."
        }

        if action == "move_to_food":
            if hunger >= 75:
                return "Emergency hunger response: travelling to food."

            return "Seeking food to maintain survival resources."

        if action == "move_to_water":
            if thirst >= 70:
                return "Emergency thirst response: travelling to water."

            return "Seeking water to maintain survival resources."

        return explanations.get(
            action,
            "Action selected by the survival rule system."
        )

    def llm_decision(self, world):
        context = {
            "agent": self.name,
            "personality": self.personality,
            "personality_traits": self.traits,
            "goal": self.goal,
            "shared_goal": getattr(world, "shared_goal", None),
            "tick": world.tick,
            "position": self.position,
            "current_target": self.current_target,
            "needs": self.needs,
            "inventory": self.inventory,
            "world_resources": {
                "food": world.food,
                "water": world.water
            },
            "at_food_node": world.is_at_resource(self, "food"),
            "at_water_node": world.is_at_resource(self, "water"),
            "recent_memory": self.retrieve_memories(
                self.current_target or self.goal, limit=4
            ),
            "working_memory": self.working_memory,
            "team_messages": [
                message for message in getattr(world, "messages", [])
                if message.get("recipient") in ("all", self.name)
            ][-8:],
            "coordination_assignment": self.coordination_task
        }

        actions = list(dict.fromkeys(
            self.available_tools + ["do_nothing"]
        ))

        output_schema = {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": actions
                },
                "amount": {
                    "type": "integer"
                }
            },
            "required": ["action", "amount"],
            "additionalProperties": False
        }

        system_prompt = f"""
You are an autonomous agent in ORVIA.

Your personality is {self.personality}.
Your personality traits are {json.dumps(self.traits)}.

Your behavioural identity:
{self.traits['description']}

Make decisions consistent with your personality.
Consider your needs, inventory, position and world resources.

Actions:
move_to_food, move_to_water: amount 0
collect_food, collect_water: amount 1-5
eat, drink, share_food, share_water: amount 1
rest, do_nothing: amount 0

Rules:
- Survival always matters.
- Use available inventory when necessary.
- Collect only at the correct resource node.
- Respect your current target unless survival requires otherwise.
- Consider energy before travelling.
- Return only valid JSON.
"""

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": json.dumps(context)
                }
            ],
            "format": output_schema,
            "stream": False,
            "think": False,
            "keep_alive": "10m",
            "options": {
                "temperature": 0,
                "num_predict": 64,
                "num_ctx": 2048
            }
        }

        try:
            ollama_base = os.getenv(
                "OLLAMA_BASE_URL",
                "http://localhost:11434"
            ).rstrip("/")

            request = urllib.request.Request(
                f"{ollama_base}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json"
                },
                method="POST"
            )

            with urllib.request.urlopen(
                request,
                timeout=60
            ) as response:
                result = json.loads(
                    response.read().decode("utf-8")
                )

            output = result["message"]["content"]
            decision = json.loads(output)

            action = decision["action"]
            amount = decision["amount"]

            if action not in actions:
                raise ValueError("Unknown action")

            if isinstance(amount, bool) or not isinstance(amount, int):
                raise ValueError("Amount must be an integer")

            if action in {"collect_food", "collect_water"}:
                if not 1 <= amount <= 5:
                    raise ValueError(
                        "Collection amount must be 1-5"
                    )

            elif action in {"eat", "drink", "share_food", "share_water"}:
                if amount != 1:
                    raise ValueError(
                        "Eating, drinking and sharing amount must be 1"
                    )

            elif amount != 0:
                raise ValueError("Invalid action amount")

            return {
                "action": action,
                "amount": amount,
                "_source": "llm"
            }

        except Exception as error:
            print(
                f"{self.name}: LLM error: {error}"
            )

            print(
                f"{self.name}: Using rule-based fallback."
            )

            fallback = self.rule_based_decision(world)

            # Never allow a failed fallback to crash the simulation.
            if not isinstance(fallback, dict):
                fallback = {
                    "action": "do_nothing",
                    "amount": 0
                }

            fallback["_source"] = "rule_fallback"

            fallback["_reason"] = (
                f"LLM request failed ({type(error).__name__}). "
                "Survival rules supplied the fallback decision."
            )

            return fallback

    def make_decision(self, world):
        start_time = time.perf_counter()

        observation = self.perceive(world)
        survival_decision = self.rule_based_decision(world)
        self.working_memory["current_task"] = self.current_target
        self.current_plan = {
            "goal": self.goal,
            "target": self.current_target,
            "selected_action": survival_decision.get("action") if isinstance(survival_decision, dict) else "do_nothing",
            "created_at_tick": world.tick
        }

        # Defensive guard against missing rule decisions.
        if not isinstance(survival_decision, dict):
            survival_decision = {
                "action": "do_nothing",
                "amount": 0
            }

        action_from_rules = survival_decision.get("action", "do_nothing")
        if action_from_rules not in self.available_tools and action_from_rules != "do_nothing":
            survival_decision = {"action": "do_nothing", "amount": 0}
            action_from_rules = "do_nothing"
        safety_actions = {"rest", "eat", "drink"}
        use_safety_rule = action_from_rules in safety_actions
        use_rules_only = self.decision_mode == "rules"
        use_hybrid_guard = self.decision_mode == "hybrid" and use_safety_rule

        if use_rules_only or use_safety_rule or use_hybrid_guard:
            decision = survival_decision
            source = "rule"
            reason = self.explain_rule_decision(decision["action"])

        else:
            llm_due = (
                world.tick - self.last_llm_tick
                >= self.llm_interval
            )

            if llm_due:
                self.last_llm_tick = world.tick

                llm_result = self.llm_decision(world)

                if not isinstance(llm_result, dict):
                    llm_result = {
                        "action": "do_nothing",
                        "amount": 0,
                        "_source": "rule_fallback",
                        "_reason": "Invalid LLM response."
                    }

                source = llm_result.pop(
                    "_source",
                    "llm"
                )

                fallback_reason = llm_result.pop(
                    "_reason",
                    None
                )

                decision = llm_result

                if decision["action"] == "move_to_food":
                    self.current_target = "food"

                elif decision["action"] == "move_to_water":
                    self.current_target = "water"

                if source == "rule_fallback":
                    reason = fallback_reason

                else:
                    reason = (
                        f"LLM selected {decision['action']} "
                        "using the supplied agent and environment context."
                    )

            else:
                decision = survival_decision
                source = "rule"

                reason = self.explain_rule_decision(
                    decision["action"]
                )

        self.current_plan = {
            "goal": self.goal,
            "target": self.current_target,
            "selected_action": decision["action"],
            "decision_source": source,
            "created_at_tick": world.tick
        }
        latency_ms = round(
            (time.perf_counter() - start_time) * 1000,
            3
        )

        return {
            "action": decision["action"],
            "amount": decision["amount"],
            "source": source,
            "reason": reason,
            "latency_ms": latency_ms,
            "observation": observation,
            "goal": self.goal,
            "plan": self.current_plan,
            "memory_retrieved": self.last_retrieved_memories[-4:],
            "replanning_count": self.replanning_count
        }
