"""Symptom tracking log model."""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, Date, ForeignKey, Float, Text, Enum, Index, Boolean, JSON
)
from sqlalchemy.orm import relationship
from backend.database import Base


class SymptomSeverity(str, enum.Enum):
    """Symptom severity levels."""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    VERY_SEVERE = "very_severe"


class SymptomLog(Base):
    """Individual symptom occurrence log."""
    __tablename__ = "symptom_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Symptom identification
    symptom_name = Column(String(255), nullable=False, index=True)
    symptom_id = Column(String(100), nullable=True, index=True)  # Reference to symptom dictionary
    symptom_category = Column(String(50), nullable=True)  # digestive, respiratory, etc.

    # Occurrence details
    occurred_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    duration_minutes = Column(Integer, nullable=True)
    duration_hours = Column(Float, nullable=True)

    # Severity & Impact
    severity = Column(Enum(SymptomSeverity), default=SymptomSeverity.MILD, nullable=False)
    impact_level = Column(Integer, nullable=True)  # 1-10 scale: how much it affected daily activities
    pain_scale = Column(Integer, nullable=True)  # 1-10 pain scale if applicable

    # Context
    triggers = Column(JSON, nullable=True)  # Array of triggers: food, stress, weather, activity
    relieving_factors = Column(JSON, nullable=True)  # What helped
    aggravating_factors = Column(JSON, nullable=True)  # What made it worse

    # Associated symptoms
    associated_symptoms = Column(JSON, nullable=True)  # Array of symptom names/IDs

    # Location
    location = Column(String(100), nullable=True)  # Body location
    laterality = Column(String(20), nullable=True)  # left, right, bilateral, central

    # Treatment
    medications_taken = Column(JSON, nullable=True)  # Medications taken for this symptom
    treatments_tried = Column(JSON, nullable=True)  # Other treatments tried
    effectiveness = Column(Integer, nullable=True)  # 1-10 effectiveness of treatment

    # Notes
    notes = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)

    # Metadata
    source = Column(String(50), default="manual", nullable=False)  # manual, ai_extracted, imported
    ai_confidence = Column(Float, nullable=True)  # If AI-extracted

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="symptom_logs")

    __table_args__ = (
        Index("ix_symptom_logs_user_date", "user_id", "occurred_at"),
        Index("ix_symptom_logs_user_symptom", "user_id", "symptom_name"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "symptom_name": self.symptom_name,
            "symptom_id": self.symptom_id,
            "symptom_category": self.symptom_category,
            "occurred_at": self.occurred_at.isoformat() if self.occurred_at else None,
            "duration_minutes": self.duration_minutes,
            "duration_hours": self.duration_hours,
            "severity": self.severity.value,
            "impact_level": self.impact_level,
            "pain_scale": self.pain_scale,
            "triggers": self.triggers,
            "relieving_factors": self.relieving_factors,
            "aggravating_factors": self.aggravating_factors,
            "associated_symptoms": self.associated_symptoms,
            "location": self.location,
            "laterality": self.laterality,
            "medications_taken": self.medications_taken,
            "treatments_tried": self.treatments_tried,
            "effectiveness": self.effectiveness,
            "notes": self.notes,
            "tags": self.tags,
            "source": self.source,
            "ai_confidence": self.ai_confidence,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }