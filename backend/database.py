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