"""Request schemas for the symptom-assessment endpoints.

Kept intentionally small: the response side is assembled by
``symptom_assessment_service`` and returned as plain dicts, because it mixes
model output, safety screening, and reference data that Pydantic models would
only mirror.
"""
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, validator


class SymptomPreviewRequest(BaseModel):
    """Step 2 of the journey: given symptoms, what should we ask next?"""

    symptoms: List[str] = Field(default_factory=list)
    free_text: str = Field("", max_length=4000)

    @validator("free_text", pre=True, always=True)
    def _strip_free_text(cls, value):
        return (value or "").strip()

    @validator("symptoms", pre=True, always=True)
    def _strip_symptoms(cls, value):
        if not value:
            return []
        return [str(item).strip() for item in value if str(item).strip()]


class SymptomAssessmentCreate(SymptomPreviewRequest):
    """Full run: screening + prediction + guidance, saved for the user."""

    answers: Dict[str, Any] = Field(default_factory=dict)
    notes: Dict[str, str] = Field(default_factory=dict)

    @validator("notes", pre=True, always=True)
    def _limit_notes(cls, value):
        if not value:
            return {}
        cleaned = {}
        for key, note in dict(value).items():
            text = str(note or "").strip()
            if text:
                cleaned[str(key)] = text[:1000]
        return cleaned

    @validator("answers", pre=True, always=True)
    def _limit_answers(cls, value):
        if not value:
            return {}
        return {str(k): str(v) for k, v in dict(value).items()}


class SymptomFollowupUpdate(BaseModel):
    """How did the symptoms actually go?  Added to a saved assessment."""

    outcome: Literal["improved", "worsened", "same", "flared_up"]
    notes: Optional[str] = Field(None, max_length=4000)

    @validator("notes", pre=True, always=True)
    def _strip(cls, value):
        return (value or "").strip() or None


class ExplainRequest(BaseModel):
    """Optional steer for the AI explanation layer."""

    focus: Optional[str] = Field(None, max_length=500)

    @validator("focus", pre=True, always=True)
    def _strip(cls, value):
        return (value or "").strip() or None
