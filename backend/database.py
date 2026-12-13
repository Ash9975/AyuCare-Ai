"""Database configuration and session management."""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import StaticPool

# Database URL - SQLite for development, PostgreSQL for production
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./ayucare.db"
)

# Render (and Heroku-style platforms) hand out `postgres://user:pass@host/db`.
# Two things break on that string without help:
#
#   * SQLAlchemy 2.x does not recognise the legacy `postgres://` scheme at all
#     and raises `ArgumentError: Could not parse SQLAlchemy URL`.
#   * the bare `postgresql://` scheme resolves to the psycopg (v3) driver,
#     while this application ships psycopg2-binary -- the first request would
#     then die with `ModuleNotFoundError: No module named 'psycopg'`.
#
# So both are rewritten to the explicit psycopg2 driver here, which keeps the
# same code path working for a local SQLite file and a managed Postgres URL.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len("postgres://"):]
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len("postgresql://"):]

# Engine configuration
if DATABASE_URL.startswith("sqlite"):
    # StaticPool keeps ONE shared connection, which is required for in-memory
    # SQLite but unsafe for file-backed SQLite: concurrent requests would
    # interleave transactions on the same connection and corrupt each other.
    engine_kwargs = {"connect_args": {"check_same_thread": False}}
    if DATABASE_URL in ("sqlite://", "sqlite:///:memory:"):
        engine_kwargs["poolclass"] = StaticPool
    engine = create_engine(
        DATABASE_URL,
        echo=os.getenv("SQL_ECHO", "false").lower() == "true",
        **engine_kwargs
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        echo=os.getenv("SQL_ECHO", "false").lower() == "true"
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency for FastAPI/Flask to get DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database - create all tables."""
    # Import all models to register them
    from backend.models import (  # noqa: F401
        User,
        UserSession,
        HealthProfile,
        Condition,
        Allergy,
        Medication,
        Preference,
        Consent,
        DailyLog,
        SymptomLog,
        AdherenceLog,
        Conversation,
        Message,
        Recommendation,
        RecommendationFeedback,
        Assessment,
        SymptomAssessment,
    )
    Base.metadata.create_all(bind=engine)


def drop_db():
    """Drop all tables (use with caution)."""
    Base.metadata.drop_all(bind=engine)