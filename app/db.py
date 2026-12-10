"""Database engine and session helpers."""
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.config import DATABASE_URL

class Base(DeclarativeBase):
    """Base for ORM models."""

_kwargs = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

def init_db() -> None:
    """Create all application tables."""
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    if "questions" in inspect(engine).get_table_names():
        columns = {column["name"] for column in inspect(engine).get_columns("questions")}
        if "kind" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE questions ADD COLUMN kind VARCHAR(20) NOT NULL DEFAULT 'practice'"))
        additions = {"correctness": "FLOAT", "depth": "FLOAT", "clarity": "FLOAT", "misconceptions_json": "JSON"}
        columns = {column["name"] for column in inspect(engine).get_columns("questions")}
        with engine.begin() as connection:
            for name, sql_type in additions.items():
                if name not in columns:
                    connection.execute(text(f"ALTER TABLE questions ADD COLUMN {name} {sql_type}"))
    if "sessions" in inspect(engine).get_table_names():
        columns = {column["name"] for column in inspect(engine).get_columns("sessions")}
        if "intake_confidence" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE sessions ADD COLUMN intake_confidence FLOAT NOT NULL DEFAULT 0.0"))
