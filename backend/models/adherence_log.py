"""Adherence tracking log model."""
import enum
from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, DateTime, Date, ForeignKey, Float, Text, Enum, Index, Boolean, JSON
)
from sqlalchemy.orm import relationship
from backend.database import Base


class AdherenceStatus(str, enum.Enum):
    """Adherence status for a recommendation/medication."""
    TAKEN = "taken"
    MISSED = "missed"
    PARTIAL = "partial"
    SKIPPED = "skipped"
    DELAYED = "delayed"


class AdherenceLog(Base):
    """Track adherence to recommendations, medications, and routines."""
    __tablename__ = "adherence_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # What is being tracked
    item_type = Column(String(50), nullable=False, index=True)  # medication, supplement, formulation, exercise, routine, diet
    item_id = Column(Integer, nullable=True, index=True)  # Reference ID (medication_id, recommendation_id, etc.)
    item_name = Column(String(255), nullable=False)

    # Schedule
    scheduled_date = Column(Date, nullable=False, index=True)
    scheduled_time = Column(String(5), nullable=True)  # HH:MM
    timezone = Column(String(50), default="UTC", nullable=False)

    # Actual adherence
    status = Column(Enum(AdherenceStatus), default=AdherenceStatus.MISSED, nullable=False)
    taken_at = Column(DateTime, nullable=True)
    taken_time = Column(String(5), nullable=True)  # HH:MM actual

    # Dosage details (for medications/supplements)
    scheduled_dosage = Column(String(100), nullable=True)
    actual_dosage = Column(String(100), nullable=True)
    dosage_unit = Column(String(20), nullable=True)

    # Reason for non-adherence
    reason = Column(String(100), nullable=True)  # forgot, side_effects, cost, access, feeling_better, etc.
    reason_details = Column(Text, nullable=True)

    # Context
    notes = Column(Text, nullable=True)
    location = Column(String(100), nullable=True)
    with_food = Column(Boolean, nullable=True)

    # Metadata
    source = Column(String(50), default="manual", nullable=False)  # manual, reminder, pharmacy, practitioner
    reminder_sent = Column(Boolean, default=False, nullable=False)
    reminder_sent_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="adherence_logs")

    __table_args__ = (
        Index("ix_adherence_logs_user_date", "user_id", "scheduled_date"),
        Index("ix_adherence_logs_user_item", "user_id", "item_type", "item_id"),
        Index("ix_adherence_logs_status", "status"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "item_type": self.item_type,
            "item_id": self.item_id,
            "item_name": self.item_name,
            "scheduled_date": self.scheduled_date.isoformat() if self.scheduled_date else None,
            "scheduled_time": self.scheduled_time,
            "timezone": self.timezone,
            "status": self.status.value,
            "taken_at": self.taken_at.isoformat() if self.taken_at else None,
            "taken_time": self.taken_time,
            "scheduled_dosage": self.scheduled_dosage,
            "actual_dosage": self.actual_dosage,
            "dosage_unit": self.dosage_unit,
            "reason": self.reason,
            "reason_details": self.reason_details,
            "notes": self.notes,
            "location": self.location,
            "with_food": self.with_food,
            "source": self.source,
            "reminder_sent": self.reminder_sent,
            "reminder_sent_at": self.reminder_sent_at.isoformat() if self.reminder_sent_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }