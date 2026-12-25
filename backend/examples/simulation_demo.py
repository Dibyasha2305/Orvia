
from agents.agent import Agent
from simulation.world import World


# Create survival environment
island = World(
    name="ORVIA Survival Island",
    food=40,
    water=40
)


# Create autonomous agents
arav = Agent(
    agent_id=1,
    name="Arav",
    decision_mode="rules"
)

navya = Agent(
    agent_id=2,
    name="Navya",
    decision_mode="rules"
)


# Add agents
island.add_agent(arav)
island.add_agent(navya)


# Run survival simulation
for _ in range(10):
    island.run_tick()


# Final results
print("\n        SURVIVAL REPORT        ")

arav.display_status()
navya.display_status()
