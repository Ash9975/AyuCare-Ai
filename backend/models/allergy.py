"""Allergy model."""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Text, Enum, Index, Boolean
)
from sqlalchemy.orm import relationship
from backend.database import Base


class AllergySeverity(str, enum.Enum):
    """Allergy reaction severity."""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    ANAPHYLACTIC = "anaphylactic"


class AllergyType(str, enum.Enum):
    """Allergy type category."""
    FOOD = "food"
    DRUG = "drug"
    ENVIRONMENTAL = "environmental"
    CONTACT = "contact"
    HERB = "herb"
    OTHER = "other"


class Allergy(Base):
    """User allergy/intolerance."""
    __tablename__ = "allergies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Allergen details
    allergen = Column(String(255), nullable=False)
    allergen_type = Column(Enum(AllergyType), default=AllergyType.OTHER, nullable=False)
    severity = Column(Enum(AllergySeverity), default=AllergySeverity.MILD, nullable=False)

    # Reaction details
    reaction = Column(Text, nullable=True)  # Description of reaction
    symptoms = Column(Text, nullable=True)  # JSON array of symptoms
    onset_time = Column(String(50), nullable=True)  # immediate, delayed, etc.

    # Management
    management = Column(Text, nullable=True)  # Avoidance, medication, etc.
    epinephrine_prescribed = Column(Boolean, default=False, nullable=False)

    # Metadata
    diagnosed_date = Column(DateTime, nullable=True)
    diagnosed_by = Column(String(50), default="self", nullable=False)  # self, practitioner, test
    verified = Column(Boolean, default=False, nullable=False)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="allergies")

    __table_args__ = (
        Index("ix_allergies_user_allergen", "user_id", "allergen"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "allergen": self.allergen,
            "allergen_type": self.allergen_type.value,
            "severity": self.severity.value,
            "reaction": self.reaction,
            "symptoms": self.symptoms,
            "onset_time": self.onset_time,
            "management": self.management,
            "epinephrine_prescribed": self.epinephrine_prescribed,
            "diagnosed_date": self.diagnosed_date.isoformat() if self.diagnosed_date else None,
            "diagnosed_by": self.diagnosed_by,
            "verified": self.verified,
            "notes": self.notes,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }