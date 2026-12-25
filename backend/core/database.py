import os
from dotenv import load_dotenv

load_dotenv()
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://orvia:orvia_dev_password@localhost:5432/orvia"
)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from core import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    # Lightweight additive migration for databases created by ORVIA 1.0.0.
    columns = {column["name"] for column in inspect(engine).get_columns("agent_profiles")}
    if "available_tools" not in columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE agent_profiles ADD COLUMN available_tools JSON"
            ))
            connection.execute(text(
                "UPDATE agent_profiles SET available_tools = '[]' WHERE available_tools IS NULL"
            ))
