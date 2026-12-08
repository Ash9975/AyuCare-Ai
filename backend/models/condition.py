"""Medical conditions model."""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Text, Enum, Index, Boolean
)
from sqlalchemy.orm import relationship
from backend.database import Base


class ConditionStatus(str, enum.Enum):
    """Condition status."""
    ACTIVE = "active"
    RESOLVED = "resolved"
    MANAGED = "managed"
    INACTIVE = "inactive"


class ConditionSeverity(str, enum.Enum):
    """Condition severity."""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    CRITICAL = "critical"


class Condition(Base):
    """User medical condition."""
    __tablename__ = "conditions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Condition details
    name = Column(String(255), nullable=False)
    icd10_code = Column(String(20), nullable=True)
    icd10_description = Column(String(500), nullable=True)
    status = Column(Enum(ConditionStatus), default=ConditionStatus.ACTIVE, nullable=False)
    severity = Column(Enum(ConditionSeverity), default=ConditionSeverity.MILD, nullable=False)

    # Dates
    diagnosed_date = Column(DateTime, nullable=True)
    resolved_date = Column(DateTime, nullable=True)
    onset_date = Column(DateTime, nullable=True)

    # Additional info
    notes = Column(Text, nullable=True)
    treating_practitioner = Column(String(255), nullable=True)
    medications_prescribed = Column(Text, nullable=True)  # JSON array of medication names

    # Metadata
    source = Column(String(50), default="self", nullable=False)  # self, practitioner, import
    verified = Column(Boolean, default=False, nullable=False)
    verified_by = Column(String(255), nullable=True)
    verified_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="conditions")

    __table_args__ = (
        Index("ix_conditions_user_status", "user_id", "status"),
        Index("ix_conditions_user_name", "user_id", "name"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "icd10_code": self.icd10_code,
            "icd10_description": self.icd10_description,
            "status": self.status.value,
            "severity": self.severity.value,
            "diagnosed_date": self.diagnosed_date.isoformat() if self.diagnosed_date else None,
            "resolved_date": self.resolved_date.isoformat() if self.resolved_date else None,
            "onset_date": self.onset_date.isoformat() if self.onset_date else None,
            "notes": self.notes,
            "treating_practitioner": self.treating_practitioner,
            "medications_prescribed": self.medications_prescribed,
            "source": self.source,
            "verified": self.verified,
            "verified_by": self.verified_by,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }