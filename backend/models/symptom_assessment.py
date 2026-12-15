"""One completed symptom assessment.

This is the record behind "View Previous Assessments" and "Track Your Health
Progress": the symptoms as reported, the follow-up answers, what safety
screening found, and what the model actually output.

Two things it deliberately is *not*:

* It is **not** a diagnosis.  ``result["prediction"]`` holds candidate
  conditions with uncertainty attached, and ``status`` distinguishes a routine
  ``completed`` run from an ``escalated`` one where safety screening stopped
  the flow before any prediction was made.
* It does not store a follow-up as a confirmed outcome.  ``outcome`` is what
  the person later reported about their symptoms; it never rewrites or
  validates the original prediction.
"""
from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from backend.database import Base


class SymptomAssessmentStatus(str):
    """Values used in the ``status`` column (plain strings, not an enum type,
    so SQLite keeps them readable and adding a status later needs no
    migration)."""
    COMPLETED = "completed"
    ESCALATED = "escalated"


# What the person later reported about how the symptoms went.
OUTCOME_CHOICES = ("improved", "worsened", "same", "flared_up")


class SymptomAssessment(Base):
    """A single symptom-recognition run for one user."""

    __tablename__ = "symptom_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"),
                     nullable=False, index=True)

    # --- input -------------------------------------------------------------
    symptoms = Column(JSON, nullable=False, default=list)
    free_text = Column(Text, nullable=True)
    answers = Column(JSON, nullable=False, default=dict)
    notes = Column(JSON, nullable=True)

    # --- screening + model output -----------------------------------------
    # String(40), not String(20): "insufficient_information" is 24
    # characters. SQLite does not enforce VARCHAR lengths, so a too-narrow
    # column only ever failed on PostgreSQL, at INSERT time, with
    # psycopg2 StringDataRightTruncation -- i.e. only in production.
    status = Column(String(40), nullable=False,
                    default=SymptomAssessmentStatus.COMPLETED, index=True)
    safety = Column(JSON, nullable=False, default=dict)
    result = Column(JSON, nullable=True)

    # --- follow-up (added later, never overwrites ``result``) --------------
    outcome = Column(String(20), nullable=True)
    outcome_notes = Column(Text, nullable=True)
    outcome_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow, nullable=False)

    user = relationship("User")

    __table_args__ = (
        Index("ix_symptom_assessments_user_created", "user_id", "created_at"),
        Index("ix_symptom_assessments_user_status", "user_id", "status"),
    )

    # ------------------------------------------------------------------ views
    @property
    def is_escalated(self) -> bool:
        return self.status == SymptomAssessmentStatus.ESCALATED

    def summary(self) -> dict:
        """Small row for history lists -- no need to ship the whole payload."""
        result = self.result or {}
        safety = self.safety or {}
        cards = result.get("condition_cards") or []
        prediction = result.get("prediction") or {}
        return {
            "id": self.id,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.created_at.isoformat() if self.created_at else None,
            "symptom_count": len(result.get("reported_symptoms")
                                 or self.symptoms or []),
            "reported_labels": result.get("reported_labels") or [],
            "top_condition": cards[0]["condition"] if cards else None,
            "candidates": [card["condition"] for card in cards[:3]],
            "safety_decision": safety.get("decision"),
            "information_level": (prediction.get("uncertainty") or {}).get(
                "information_level"),
            "outcome": self.outcome,
            "outcome_at": self.outcome_at.isoformat() if self.outcome_at else None,
        }

    def to_dict(self, include_detail: bool = True) -> dict:
        payload = {
            "id": self.id,
            "user_id": self.user_id,
            "status": self.status,
            "symptoms": self.symptoms or [],
            "free_text": self.free_text,
            "answers": self.answers or {},
            "notes": self.notes or {},
            "safety": self.safety or {},
            "outcome": self.outcome,
            "outcome_notes": self.outcome_notes,
            "outcome_at": self.outcome_at.isoformat() if self.outcome_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_detail:
            payload["result"] = self.result
        return payload
