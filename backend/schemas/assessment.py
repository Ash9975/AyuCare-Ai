"""Schemas for the guided Prakriti/Vikriti assessment."""
from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field


class AssessmentSaveRequest(BaseModel):
    """Save an in-progress or completed assessment.

    ``answers`` is a flat map of question id -> option id, e.g.
    ``{"1": "a", "101": "yes"}``.  Prakriti ids are 1-12, Vikriti ids are
    101-130, so the two phases can never collide.
    """

    answers: Dict[str, Any] = Field(default_factory=dict)
    notes: Dict[str, str] = Field(default_factory=dict)
    status: Literal["draft", "completed"] = "draft"
    assessment_id: Optional[int] = None


class AssessmentScoreRequest(BaseModel):
    """Score a set of answers without saving anything (live preview)."""

    answers: Dict[str, Any] = Field(default_factory=dict)
    notes: Dict[str, str] = Field(default_factory=dict)
