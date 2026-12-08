"""Allergy schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class AllergySeverity(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    ANAPHYLACTIC = "anaphylactic"


class AllergyType(str, Enum):
    FOOD = "food"
    DRUG = "drug"
    ENVIRONMENTAL = "environmental"
    CONTACT = "contact"
    HERB = "herb"
    OTHER = "other"


class AllergyCreate(BaseModel):
    """Create allergy request."""
    allergen: str = Field(..., min_length=1, max_length=255)
    allergen_type: AllergyType = AllergyType.OTHER
    severity: AllergySeverity = AllergySeverity.MILD
    reaction: Optional[str] = None
    symptoms: Optional[List[str]] = None
    onset_time: Optional[str] = None
    management: Optional[str] = None
    epinephrine_prescribed: bool = False
    diagnosed_date: Optional[datetime] = None
    diagnosed_by: str = Field(default="self", pattern="^(self|practitioner|test)$")
    notes: Optional[str] = None


class AllergyUpdate(BaseModel):
    """Update allergy request."""
    allergen: Optional[str] = Field(None, min_length=1, max_length=255)
    allergen_type: Optional[AllergyType] = None
    severity: Optional[AllergySeverity] = None
    reaction: Optional[str] = None
    symptoms: Optional[List[str]] = None
    onset_time: Optional[str] = None
    management: Optional[str] = None
    epinephrine_prescribed: Optional[bool] = None
    diagnosed_date: Optional[datetime] = None
    diagnosed_by: Optional[str] = Field(None, pattern="^(self|practitioner|test)$")
    verified: Optional[bool] = None
    notes: Optional[str] = None


class AllergyResponse(BaseModel):
    """Allergy response."""
    id: int
    user_id: int
    allergen: str
    allergen_type: AllergyType
    severity: AllergySeverity
    reaction: Optional[str]
    symptoms: Optional[List[str]]
    onset_time: Optional[str]
    management: Optional[str]
    epinephrine_prescribed: bool
    diagnosed_date: Optional[datetime]
    diagnosed_by: str
    verified: bool
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True