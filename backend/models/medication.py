"""Medication model."""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Text, Enum, Index, Boolean, Float
)
from sqlalchemy.orm import relationship
from backend.database import Base


class MedicationRoute(str, enum.Enum):
    """Medication administration route."""
    ORAL = "oral"
    TOPICAL = "topical"
    INHALATION = "inhalation"
    INJECTION = "injection"
    SUBLINGUAL = "sublingual"
    RECTAL = "rectal"
    TRANSDERMAL = "transdermal"
    OPHTHALMIC = "ophthalmic"
    OTIC = "otic"
    NASAL = "nasal"
    OTHER = "other"


class MedicationFrequency(str, enum.Enum):
    """Medication frequency."""
    ONCE_DAILY = "once_daily"
    TWICE_DAILY = "twice_daily"
    THREE_TIMES_DAILY = "three_times_daily"
    FOUR_TIMES_DAILY = "four_times_daily"
    EVERY_6_HOURS = "every_6_hours"
    EVERY_8_HOURS = "every_8_hours"
    EVERY_12_HOURS = "every_12_hours"
    AS_NEEDED = "as_needed"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"


class Medication(Base):
    """User medication (prescription or supplement)."""
    __tablename__ = "medications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Medication details
    name = Column(String(255), nullable=False)
    generic_name = Column(String(255), nullable=True)
    brand_name = Column(String(255), nullable=True)
    strength = Column(String(100), nullable=True)  # e.g., "500mg", "10mg/ml"
    form = Column(String(50), nullable=True)  # tablet, capsule, syrup, cream, etc.

    # Dosage
    dosage_amount = Column(Float, nullable=True)
    dosage_unit = Column(String(20), nullable=True)  # mg, ml, g, IU, etc.
    frequency = Column(Enum(MedicationFrequency), default=MedicationFrequency.ONCE_DAILY, nullable=False)
    frequency_custom = Column(String(100), nullable=True)  # For custom frequencies
    route = Column(Enum(MedicationRoute), default=MedicationRoute.ORAL, nullable=False)

    # Timing
    timing = Column(String(50), nullable=True)  # before_food, after_food, with_food, empty_stomach, bedtime
    timing_specific = Column(String(100), nullable=True)  # Specific times

    # Purpose
    prescribed_for = Column(String(255), nullable=True)
    condition_id = Column(Integer, ForeignKey("conditions.id"), nullable=True)

    # Prescription details
    prescribed_by = Column(String(255), nullable=True)
    prescription_date = Column(DateTime, nullable=True)
    prescription_number = Column(String(100), nullable=True)
    refills_remaining = Column(Integer, default=0, nullable=False)

    # Duration
    started_date = Column(DateTime, nullable=True)
    ended_date = Column(DateTime, nullable=True)
    duration_days = Column(Integer, nullable=True)
    is_ongoing = Column(Boolean, default=True, nullable=False)

    # Instructions
    instructions = Column(Text, nullable=True)
    special_instructions = Column(Text, nullable=True)

    # Metadata
    is_supplement = Column(Boolean, default=False, nullable=False)  # Herb, vitamin, etc.
    is_ayurvedic = Column(Boolean, default=False, nullable=False)
    source = Column(String(50), default="self", nullable=False)  # self, practitioner, pharmacy
    verified = Column(Boolean, default=False, nullable=False)

    # Adherence
    doses_per_day = Column(Integer, default=1, nullable=False)
    missed_doses = Column(Integer, default=0, nullable=False)

    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="medications")
    condition = relationship("Condition")

    __table_args__ = (
        Index("ix_medications_user_ongoing", "user_id", "is_ongoing"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "generic_name": self.generic_name,
            "brand_name": self.brand_name,
            "strength": self.strength,
            "form": self.form,
            "dosage_amount": self.dosage_amount,
            "dosage_unit": self.dosage_unit,
            "frequency": self.frequency.value,
            "frequency_custom": self.frequency_custom,
            "route": self.route.value,
            "timing": self.timing,
            "timing_specific": self.timing_specific,
            "prescribed_for": self.prescribed_for,
            "condition_id": self.condition_id,
            "prescribed_by": self.prescribed_by,
            "prescription_date": self.prescription_date.isoformat() if self.prescription_date else None,
            "prescription_number": self.prescription_number,
            "refills_remaining": self.refills_remaining,
            "started_date": self.started_date.isoformat() if self.started_date else None,
            "ended_date": self.ended_date.isoformat() if self.ended_date else None,
            "duration_days": self.duration_days,
            "is_ongoing": self.is_ongoing,
            "instructions": self.instructions,
            "special_instructions": self.special_instructions,
            "is_supplement": self.is_supplement,
            "is_ayurvedic": self.is_ayurvedic,
            "source": self.source,
            "verified": self.verified,
            "doses_per_day": self.doses_per_day,
            "missed_doses": self.missed_doses,
            "notes": self.notes,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }