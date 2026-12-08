"""Condition schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class ConditionStatus(str, Enum):
    ACTIVE = "active"
    RESOLVED = "resolved"
    MANAGED = "managed"
    INACTIVE = "inactive"


class ConditionSeverity(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    CRITICAL = "critical"


class ConditionCreate(BaseModel):
    """Create condition request."""
    name: str = Field(..., min_length=1, max_length=255)
    icd10_code: Optional[str] = Field(None, max_length=20)
    icd10_description: Optional[str] = Field(None, max_length=500)
    status: ConditionStatus = ConditionStatus.ACTIVE
    severity: ConditionSeverity = ConditionSeverity.MILD
    diagnosed_date: Optional[datetime] = None
    onset_date: Optional[datetime] = None
    notes: Optional[str] = None
    treating_practitioner: Optional[str] = Field(None, max_length=255)
    medications_prescribed: Optional[List[str]] = None
    source: str = Field(default="self", pattern="^(self|practitioner|import)$")


class ConditionUpdate(BaseModel):
    """Update condition request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    icd10_code: Optional[str] = Field(None, max_length=20)
    icd10_description: Optional[str] = Field(None, max_length=500)
    status: Optional[ConditionStatus] = None
    severity: Optional[ConditionSeverity] = None
    diagnosed_date: Optional[datetime] = None
    resolved_date: Optional[datetime] = None
    onset_date: Optional[datetime] = None
    notes: Optional[str] = None
    treating_practitioner: Optional[str] = Field(None, max_length=255)
    medications_prescribed: Optional[List[str]] = None


class ConditionResponse(BaseModel):
    """Condition response."""
    id: int
    user_id: int
    name: str
    icd10_code: Optional[str]
    icd10_description: Optional[str]
    status: ConditionStatus
    severity: ConditionSeverity
    diagnosed_date: Optional[datetime]
    resolved_date: Optional[datetime]
    onset_date: Optional[datetime]
    notes: Optional[str]
    treating_practitioner: Optional[str]
    medications_prescribed: Optional[List[str]]
    source: str
    verified: bool
    verified_by: Optional[str]
    verified_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True