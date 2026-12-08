"""Daily wellness log model."""
import enum
from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, DateTime, Date, ForeignKey, Float, Text, Enum, Index, Boolean, JSON
)
from sqlalchemy.orm import relationship
from backend.database import Base


class SleepQuality(str, enum.Enum):
    POOR = "poor"
    FAIR = "fair"
    GOOD = "good"
    EXCELLENT = "excellent"


class MoodLevel(str, enum.Enum):
    VERY_LOW = "very_low"
    LOW = "low"
    NEUTRAL = "neutral"
    GOOD = "good"
    VERY_GOOD = "very_good"


class EnergyLevel(str, enum.Enum):
    VERY_LOW = "very_low"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"


class DailyLog(Base):
    """Daily wellness tracking log."""
    __tablename__ = "daily_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    log_date = Column(Date, nullable=False, index=True)

    # Sleep
    sleep_hours = Column(Float, nullable=True)
    sleep_quality = Column(Enum(SleepQuality), nullable=True)
    sleep_wake_time = Column(String(5), nullable=True)  # HH:MM
    sleep_bed_time = Column(String(5), nullable=True)  # HH:MM
    sleep_interruptions = Column(Integer, default=0, nullable=False)
    sleep_notes = Column(Text, nullable=True)

    # Hydration
    hydration_ml = Column(Integer, nullable=True)
    hydration_glasses = Column(Integer, nullable=True)
    hydration_types = Column(JSON, nullable=True)  # water, tea, juice, etc.

    # Exercise
    exercise_minutes = Column(Integer, nullable=True)
    exercise_type = Column(String(100), nullable=True)
    exercise_intensity = Column(String(20), nullable=True)  # light, moderate, vigorous
    exercise_types = Column(JSON, nullable=True)  # Multiple exercises
    exercise_notes = Column(Text, nullable=True)

    # Mood & Energy
    mood = Column(Enum(MoodLevel), nullable=True)
    mood_notes = Column(Text, nullable=True)
    energy_level = Column(Enum(EnergyLevel), nullable=True)
    stress_level = Column(Integer, nullable=True)  # 1-10 scale

    # Nutrition
    meals_count = Column(Integer, nullable=True)
    nutrition_quality = Column(String(20), nullable=True)  # poor, fair, good, excellent
    calories_estimate = Column(Integer, nullable=True)
    diet_adherence = Column(String(20), nullable=True)  # poor, fair, good, excellent

    # Digestion
    bowel_movements = Column(Integer, nullable=True)
    digestion_quality = Column(String(20), nullable=True)  # poor, fair, good, excellent
    bloating = Column(Boolean, default=False, nullable=False)
    appetite = Column(String(20), nullable=True)  # low, normal, high

    # Vitals
    weight_kg = Column(Float, nullable=True)
    bp_systolic = Column(Integer, nullable=True)
    bp_diastolic = Column(Integer, nullable=True)
    pulse_rate = Column(Integer, nullable=True)
    temperature_c = Column(Float, nullable=True)

    # Medications & Supplements
    medications_taken = Column(JSON, nullable=True)  # Array of medication IDs
    supplements_taken = Column(JSON, nullable=True)  # Array of supplement IDs
    missed_medications = Column(JSON, nullable=True)

    # Overall
    overall_rating = Column(Integer, nullable=True)  # 1-10
    notes = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)  # Custom tags

    # Metadata
    is_complete = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="daily_logs")

    __table_args__ = (
        Index("ix_daily_logs_user_date", "user_id", "log_date", unique=True),
        Index("ix_daily_logs_date", "log_date"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "log_date": self.log_date.isoformat() if self.log_date else None,
            "sleep": {
                "hours": self.sleep_hours,
                "quality": self.sleep_quality.value if self.sleep_quality else None,
                "wake_time": self.sleep_wake_time,
                "bed_time": self.sleep_bed_time,
                "interruptions": self.sleep_interruptions,
                "notes": self.sleep_notes,
            },
            "hydration": {
                "ml": self.hydration_ml,
                "glasses": self.hydration_glasses,
                "types": self.hydration_types,
            },
            "exercise": {
                "minutes": self.exercise_minutes,
                "type": self.exercise_type,
                "intensity": self.exercise_intensity,
                "types": self.exercise_types,
                "notes": self.exercise_notes,
            },
            "mood": self.mood.value if self.mood else None,
            "mood_notes": self.mood_notes,
            "energy_level": self.energy_level.value if self.energy_level else None,
            "stress_level": self.stress_level,
            "nutrition": {
                "meals_count": self.meals_count,
                "quality": self.nutrition_quality,
                "calories_estimate": self.calories_estimate,
                "adherence": self.diet_adherence,
            },
            "digestion": {
                "bowel_movements": self.bowel_movements,
                "quality": self.digestion_quality,
                "bloating": self.bloating,
                "appetite": self.appetite,
            },
            "vitals": {
                "weight_kg": self.weight_kg,
                "bp_systolic": self.bp_systolic,
                "bp_diastolic": self.bp_diastolic,
                "pulse_rate": self.pulse_rate,
                "temperature_c": self.temperature_c,
            },
            "medications": {
                "taken": self.medications_taken,
                "supplements_taken": self.supplements_taken,
                "missed": self.missed_medications,
            },
            "overall_rating": self.overall_rating,
            "notes": self.notes,
            "tags": self.tags,
            "is_complete": self.is_complete,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }