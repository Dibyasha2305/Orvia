from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import relationship
from core.database import Base

class AgentProfile(Base):
    __tablename__ = "agent_profiles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), nullable=False)
    goal = Column(Text, nullable=False, default="Survive and gather resources")
    decision_mode = Column(String(20), nullable=False, default="rules")
    model = Column(String(80), nullable=False, default="qwen3:4b")
    personality = Column(String(30), nullable=False, default="balanced")
    memory_enabled = Column(Integer, nullable=False, default=1)
    available_tools = Column(JSON, nullable=False, default=lambda: [
        "move_to_food", "move_to_water", "collect_food", "collect_water",
        "eat", "drink", "rest", "share_food", "share_water"
    ])
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Experiment(Base):
    __tablename__ = "experiments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    environment = Column(String(40), nullable=False, default="survival_island")
    tick_limit = Column(Integer, nullable=False)
    trials_requested = Column(Integer, nullable=False)
    config = Column(JSON, nullable=False)
    status = Column(String(20), nullable=False, default="completed")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    trials = relationship("ExperimentTrial", back_populates="experiment", cascade="all, delete-orphan")

class ExperimentTrial(Base):
    __tablename__ = "experiment_trials"
    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False)
    trial_number = Column(Integer, nullable=False)
    seed = Column(Integer, nullable=False)
    metrics = Column(JSON, nullable=False)
    final_state = Column(JSON, nullable=False)
    experiment = relationship("Experiment", back_populates="trials")
