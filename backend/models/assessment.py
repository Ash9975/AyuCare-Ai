"""Assessment model - stores the questionnaire answers and their scored result.

Unlike ``health_profiles`` (which keeps only the latest aggregate percentages),
this table keeps the full answer set and the deterministic score snapshot, so
a user can revisit any past assessment, see which answers produced which
numbers, and retake or edit it later.
"""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Text, Enum, Index, JSON
)
from sqlalchemy.orm import relationship
from backend.database import Base


class AssessmentStatus(str, enum.Enum):
    """Lifecycle of one assessment attempt."""
    DRAFT = "draft"
    COMPLETED = "completed"


class Assessment(Base):
    """One attempt at the Prakriti/Vikriti questionnaire."""

    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"),
                     nullable=False, index=True)

    status = Column(Enum(AssessmentStatus), default=AssessmentStatus.DRAFT,
                    nullable=False, index=True)

    # {"1": "a", "101": "yes", ...}  and optional per-question free text
    answers = Column(JSON, nullable=False, default=dict)
    notes = Column(JSON, nullable=True)

    # Full output of assessment_service.score_assessment()
    result = Column(JSON, nullable=True)

    # Snapshot of the generated wellness plan at completion time
    plan = Column(JSON, nullable=True)

    # "preliminary" when too many required questions were left blank
    completeness = Column(String(20), nullable=True)

    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow, nullable=False)

    user = relationship("User")

    __table_args__ = (
        Index("ix_assessments_user_status", "user_id", "status"),
        Index("ix_assessments_user_updated", "user_id", "updated_at"),
    )

    @property
    def is_complete(self) -> bool:
        return self.status == AssessmentStatus.COMPLETED

    def to_dict(self, include_result: bool = True) -> dict:
        out = {
            "id": self.id,
            "user_id": self.user_id,
            "status": self.status.value,
            "answers": self.answers or {},
            "notes": self.notes or {},
            "completeness": self.completeness,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_result:
            out["result"] = self.result
            out["plan"] = self.plan
        return out
