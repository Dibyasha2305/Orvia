from agents.agent import Agent
from simulation.world import World

island = World("ORVIA Island", 100, 50)

farmer = Agent(1, "Arav", "Collect food")
trader = Agent(2, "Navya", "Collect water")

island.add_agent(farmer)
island.add_agent(trader)

island.display_status()

farmer.display_status()
trader.display_status()

island.collect_food(farmer, 10)

island.collect_water(trader, 20)

island.display_status()
farmer.display_status()
trader.display_status()
