from datetime import datetime, timezone
from statistics import mean, pstdev
from contextlib import asynccontextmanager
from threading import Lock
from typing import Literal
import json
import os
import urllib.request
import urllib.error

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from agents.agent import Agent
from core.database import get_db, init_db
from core.models import AgentProfile, Experiment, ExperimentTrial
from services.experiments import PERSONALITIES, MODES, run_trial
from simulation.world import World

@asynccontextmanager
async def lifespan(application):
    init_db()
    yield

app = FastAPI(title="ORVIA — The Agent Intelligence Lab", description="An experimentation platform for autonomous and multi-agent systems.", version="1.0.0", lifespan=lifespan)
frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,https://orvia-eight.vercel.app"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip().rstrip("/") for origin in frontend_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
simulation_status = "idle"
simulation_lock = Lock()

class AgentProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    goal: str = Field(default="Survive and gather resources", max_length=500)
    decision_mode: Literal["rules", "llm", "hybrid"] = "rules"
    model: str = "qwen3:4b"
    personality: Literal["balanced", "cautious", "adventurous"] = "balanced"
    memory_enabled: bool = True
    available_tools: list[str] = Field(min_length=1, max_length=9, default_factory=lambda: [
        "move_to_food", "move_to_water", "collect_food", "collect_water",
        "eat", "drink", "rest", "share_food", "share_water"
    ])

    @field_validator("available_tools")
    @classmethod
    def validate_available_tools(cls, value):
        allowed = {
            "move_to_food", "move_to_water", "collect_food", "collect_water",
            "eat", "drink", "rest", "share_food", "share_water"
        }
        if len(value) != len(set(value)) or not set(value).issubset(allowed):
            raise ValueError("available_tools contains duplicate or unsupported tools")
        return value

class SimulationConfig(BaseModel):
    environment: Literal["survival_island", "coordination_lab"] = "survival_island"
    agents: list[AgentProfileIn] | None = None
    food: int = Field(default=40, ge=0, le=10000)
    water: int = Field(default=40, ge=0, le=10000)

class ExperimentIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    environment: Literal["survival_island", "coordination_lab"] = "survival_island"
    tick_limit: int = Field(default=30, ge=1, le=250)
    trials: int = Field(default=3, ge=1, le=20)
    seed: int = 42
    food: int = Field(default=40, ge=0, le=10000)
    water: int = Field(default=40, ge=0, le=10000)
    agents: list[AgentProfileIn] = Field(min_length=1, max_length=8)

class CompareIn(BaseModel):
    ids: list[int] = Field(min_length=2, max_length=5)

class MessageIn(BaseModel):
    sender: str = Field(min_length=1, max_length=80)
    recipient: str = Field(default="all", max_length=80)
    content: str = Field(min_length=1, max_length=1000)
    message_type: str = Field(default="status", max_length=30)


def create_simulation(config: SimulationConfig | None = None):
    global world, simulation_status
    config = config or SimulationConfig()
    world = World("ORVIA Coordination Lab" if config.environment == "coordination_lab" else "ORVIA Survival Island", food=config.food, water=config.water)
    world.environment = config.environment
    if config.environment == "coordination_lab":
        world.map_nodes = {"food": {"x": 40, "y": 40}, "water": {"x": 60, "y": 60}}
        world.movement_speed = 12
        world.resource_radius = 12
    profiles = config.agents or [
        AgentProfileIn(name="Arav", goal="Survive and gather resources", decision_mode="llm", personality="adventurous"),
        AgentProfileIn(name="Navya", goal="Survive using available resources", decision_mode="llm", personality="cautious")
    ]
    for index, item in enumerate(profiles, start=1):
        agent = Agent(index, item.name, item.goal, item.decision_mode, item.model, item.personality, item.available_tools)
        agent.memory_enabled = item.memory_enabled
        world.add_agent(agent)
    simulation_status = "ready"
    return world

def serialize_agent(agent):
    return {"id": agent.agent_id, "name": agent.name, "goal": agent.goal, "decision_mode": agent.decision_mode, "model": agent.model, "personality": agent.personality, "memory_enabled": getattr(agent, "memory_enabled", True), "current_target": agent.current_target, "inventory": agent.inventory.copy(), "needs": agent.needs.copy(), "position": agent.position.copy(), "alive": agent.needs["health"] > 0, "last_action": agent.memory[-1]["action"] if agent.memory else None, "working_memory": agent.working_memory, "coordination_task": agent.coordination_task, "replanning_count": agent.replanning_count, "available_tools": agent.available_tools}

def serialize_world():
    if world is None:
        raise HTTPException(status_code=400, detail="No simulation has been initialized.")
    return {"name": world.name, "environment": getattr(world, "environment", "survival_island"), "tick": world.tick, "status": simulation_status, "resources": {"food": world.food, "water": world.water}, "map": {"width": 100, "height": 100, "nodes": world.map_nodes}, "agents": [serialize_agent(a) for a in world.agents], "messages": getattr(world, "messages", [])[-50:]}

def require_simulation():
    if world is None or simulation_status == "idle":
        raise HTTPException(status_code=400, detail="Initialize a simulation first.")

@app.get("/")
def home():
    return {"message": "Welcome to ORVIA — The Agent Intelligence Lab", "version": "1.0.0", "status": "online"}

@app.get("/health")
def health():
    return {"status": "healthy", "version": "1.0.0", "database": "configured", "simulation_status": simulation_status}

@app.post("/simulation/start")
def start_simulation(config: SimulationConfig | None = None):
    global world, simulation_status
    if not simulation_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Another simulation operation is in progress.")
    try:
        create_simulation(config)
        return {"message": "ORVIA simulation initialized.", "world": serialize_world()}
    finally:
        simulation_lock.release()

@app.post("/simulation/resume")
def resume_simulation():
    global simulation_status
    with simulation_lock:
        require_simulation()
        if simulation_status == "completed": raise HTTPException(status_code=400, detail="This simulation has completed.")
        simulation_status = "running"
        return {"message": "Simulation resumed.", "status": simulation_status}

@app.post("/simulation/pause")
def pause_simulation():
    global simulation_status
    with simulation_lock:
        require_simulation()
        if simulation_status == "running": simulation_status = "paused"
        return {"message": "Simulation paused.", "status": simulation_status}

@app.post("/simulation/tick")
def advance_tick():
    global simulation_status
    if not simulation_lock.acquire(blocking=False): raise HTTPException(status_code=409, detail="A simulation operation is already in progress.")
    try:
        require_simulation()
        if not any(a.needs["health"] > 0 for a in world.agents):
            simulation_status = "completed"
            raise HTTPException(status_code=409, detail="All agents are dead. Reset the simulation to continue.")
        previous_tick = world.tick
        world.run_tick()
        return {"message": f"Tick {world.tick} completed.", "previous_tick": previous_tick, "world": serialize_world(), "events": world.events[-len(world.agents):], "traces": world.traces[-len(world.agents):]}
    finally:
        simulation_lock.release()

@app.get("/simulation/state")
def get_simulation_state():
    with simulation_lock: return serialize_world()

@app.get("/simulation/logs")
def get_simulation_logs():
    with simulation_lock:
        require_simulation()
        return {"total_events": len(world.events), "logs": world.events.copy()}

@app.get("/simulation/traces")
def get_simulation_traces():
    with simulation_lock:
        require_simulation()
        traces = world.traces.copy()
        return {"total_traces": len(traces), "traces": traces, "latest_trace": traces[-1] if traces else None}

@app.post("/simulation/reset")
def reset_simulation(config: SimulationConfig | None = None):
    if not simulation_lock.acquire(blocking=False): raise HTTPException(status_code=409, detail="Cannot reset while another operation is running.")
    try:
        create_simulation(config)
        return {"message": "Simulation reset successfully.", "world": serialize_world()}
    finally: simulation_lock.release()

@app.get("/agents")
def list_agents(db: Session = Depends(get_db)):
    rows = db.query(AgentProfile).order_by(AgentProfile.id.desc()).all()
    return [{"id": r.id, "name": r.name, "goal": r.goal, "decision_mode": r.decision_mode, "model": r.model, "personality": r.personality, "memory_enabled": bool(r.memory_enabled), "available_tools": r.available_tools or [], "created_at": r.created_at} for r in rows]

@app.post("/agents", status_code=201)
def create_agent(payload: AgentProfileIn, db: Session = Depends(get_db)):
    row = AgentProfile(**payload.model_dump(exclude={"memory_enabled"}), memory_enabled=int(payload.memory_enabled))
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "name": row.name, "goal": row.goal, "decision_mode": row.decision_mode, "model": row.model, "personality": row.personality, "memory_enabled": bool(row.memory_enabled), "available_tools": row.available_tools or []}

@app.put("/agents/{agent_id}")
def update_agent(agent_id: int, payload: AgentProfileIn, db: Session = Depends(get_db)):
    row = db.get(AgentProfile, agent_id)
    if not row: raise HTTPException(status_code=404, detail="Agent profile not found.")
    for key, value in payload.model_dump(exclude={"memory_enabled"}).items():
        setattr(row, key, value)
    row.memory_enabled = int(payload.memory_enabled)
    db.commit(); db.refresh(row)
    return {"id": row.id, "name": row.name, "goal": row.goal, "decision_mode": row.decision_mode, "model": row.model, "personality": row.personality, "memory_enabled": bool(row.memory_enabled), "available_tools": row.available_tools or []}

@app.delete("/agents/{agent_id}")
def delete_agent(agent_id: int, db: Session = Depends(get_db)):
    row = db.get(AgentProfile, agent_id)
    if not row: raise HTTPException(status_code=404, detail="Agent profile not found.")
    db.delete(row); db.commit()
    return {"deleted": agent_id}

@app.post("/simulation/messages")
def send_message(payload: MessageIn):
    require_simulation()
    known = {a.name for a in world.agents}
    if payload.sender not in known: raise HTTPException(status_code=404, detail="Sender is not an active agent.")
    if payload.recipient != "all" and payload.recipient not in known: raise HTTPException(status_code=404, detail="Recipient is not an active agent.")
    item = {"tick": world.tick, "sender": payload.sender, "recipient": payload.recipient, "type": payload.message_type, "content": payload.content, "created_at": datetime.now(timezone.utc).isoformat()}
    world.messages.append(item); world.messages = world.messages[-200:]
    return {"message": "Message added to the shared agent blackboard.", "item": item}

@app.post("/experiments", status_code=201)
def create_experiment(payload: ExperimentIn, db: Session = Depends(get_db)):
    configs = [a.model_dump() for a in payload.agents]
    for cfg in configs:
        if cfg["personality"] not in PERSONALITIES or cfg["decision_mode"] not in MODES: raise HTTPException(status_code=422, detail="Unsupported agent configuration.")
    # LLM experiments are bounded to prevent accidental long-running local model calls.
    if any(a["decision_mode"] in {"llm", "hybrid"} for a in configs) and payload.tick_limit * payload.trials > 60:
        raise HTTPException(status_code=422, detail="For Ollama experiments, keep tick_limit × trials at or below 60. Use rules for larger benchmark batches.")
    experiment = Experiment(name=payload.name, environment=payload.environment, tick_limit=payload.tick_limit, trials_requested=payload.trials, config={"seed": payload.seed, "food": payload.food, "water": payload.water, "agents": configs}, status="running")
    db.add(experiment); db.commit(); db.refresh(experiment)
    try:
        for n in range(payload.trials):
            metrics, final_state = run_trial(payload.environment, configs, payload.tick_limit, payload.seed + n, payload.food, payload.water)
            db.add(ExperimentTrial(experiment_id=experiment.id, trial_number=n + 1, seed=payload.seed + n, metrics=metrics, final_state=final_state))
        experiment.status = "completed"
        db.commit(); db.refresh(experiment)
    except Exception as exc:
        db.rollback()
        failed = db.get(Experiment, experiment.id)
        if failed: failed.status = "failed"; db.commit()
        raise HTTPException(status_code=500, detail=f"Experiment failed: {type(exc).__name__}: {exc}")
    return experiment_detail(experiment)

def experiment_detail(experiment):
    trials = sorted(experiment.trials, key=lambda t: t.trial_number)
    metrics = [t.metrics for t in trials]
    keys = [
        "survival_rate", "goal_completion_rate", "mean_health",
        "decision_success_rate", "tool_execution_success_rate",
        "average_decision_latency_ms", "average_llm_latency_ms",
        "mean_energy", "resource_efficiency", "communication_count",
        "fallback_rate"
    ]
    summary = {}
    summary_stddev = {}
    for key in keys:
        values = [float(metric.get(key, 0)) for metric in metrics]
        summary[key] = round(mean(values), 3) if values else 0
        summary_stddev[key] = round(pstdev(values), 3) if len(values) > 1 else 0
    return {"id": experiment.id, "name": experiment.name, "environment": experiment.environment, "tick_limit": experiment.tick_limit, "trials_requested": experiment.trials_requested, "status": experiment.status, "config": experiment.config, "created_at": experiment.created_at, "summary": summary, "summary_stddev": summary_stddev, "trials": [{"id": t.id, "trial_number": t.trial_number, "seed": t.seed, "metrics": t.metrics, "final_state": t.final_state} for t in trials]}

@app.get("/experiments")
def list_experiments(db: Session = Depends(get_db)):
    rows = db.query(Experiment).order_by(Experiment.id.desc()).limit(100).all()
    return [{"id": r.id, "name": r.name, "environment": r.environment, "tick_limit": r.tick_limit, "trials_requested": r.trials_requested, "status": r.status, "created_at": r.created_at} for r in rows]

@app.get("/experiments/{experiment_id}")
def get_experiment(experiment_id: int, db: Session = Depends(get_db)):
    row = db.get(Experiment, experiment_id)
    if not row: raise HTTPException(status_code=404, detail="Experiment not found.")
    return experiment_detail(row)

@app.post("/experiments/compare")
def compare_experiments(payload: CompareIn, db: Session = Depends(get_db)):
    rows = [db.get(Experiment, item_id) for item_id in payload.ids]
    if any(row is None for row in rows):
        raise HTTPException(status_code=404, detail="One or more experiment IDs were not found.")
    if any(row.status != "completed" for row in rows):
        raise HTTPException(status_code=422, detail="Only completed experiments can be compared. Failed or running trials do not contain valid benchmark summaries.")
    details = [experiment_detail(row) for row in rows]
    metric_keys = ["survival_rate", "goal_completion_rate", "mean_health", "decision_success_rate", "tool_execution_success_rate", "average_decision_latency_ms", "average_llm_latency_ms", "mean_energy", "resource_efficiency", "communication_count", "fallback_rate"]
    return {"experiments": [{"id": item["id"], "name": item["name"], "summary": item["summary"]} for item in details], "metrics": [{"metric": key, "values": [{"experiment_id": item["id"], "experiment_name": item["name"], "value": item["summary"].get(key, 0), "stddev": item["summary_stddev"].get(key, 0)} for item in details]} for key in metric_keys]}

@app.delete("/experiments/{experiment_id}")
def delete_experiment(experiment_id: int, db: Session = Depends(get_db)):
    row = db.get(Experiment, experiment_id)
    if not row: raise HTTPException(status_code=404, detail="Experiment not found.")
    db.delete(row); db.commit()
    return {"deleted": experiment_id}

@app.get("/ollama/status")
def ollama_status():
    base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    try:
        request = urllib.request.Request(f"{base}/api/tags", method="GET")
        with urllib.request.urlopen(request, timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
        models = [{"name": item.get("name"), "size": item.get("size")} for item in payload.get("models", [])]
        return {"status": "connected", "base_url": base, "models": models}
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return {"status": "offline", "base_url": base, "models": [], "detail": type(exc).__name__}

@app.get("/platform/overview")
def platform_overview(db: Session = Depends(get_db)):
    return {"version": "1.0.0", "environments": [{"id": "survival_island", "name": "Survival Island", "status": "available"}, {"id": "coordination_lab", "name": "Coordination Lab", "status": "available"}], "saved_agents": db.query(AgentProfile).count(), "experiments": db.query(Experiment).count(), "capabilities": ["rule-based decisions", "Ollama LLM decisions", "hybrid policy", "per-agent tool allowlists", "working and episodic memory", "failure-triggered replanning", "decision observation and plan traces", "Coordination Lab task assignment", "resource transfer", "shared message blackboard", "repeatable experiment trials", "mean and standard-deviation summaries", "persistent experiment history"]}
