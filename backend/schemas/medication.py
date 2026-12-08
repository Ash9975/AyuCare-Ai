"""Medication schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class MedicationRoute(str, Enum):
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


class MedicationFrequency(str, Enum):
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


class MedicationCreate(BaseModel):
    """Create medication request."""
    name: str = Field(..., min_length=1, max_length=255)
    generic_name: Optional[str] = Field(None, max_length=255)
    brand_name: Optional[str] = Field(None, max_length=255)
    strength: Optional[str] = Field(None, max_length=100)
    form: Optional[str] = Field(None, max_length=50)
    dosage_amount: Optional[float] = Field(None, gt=0)
    dosage_unit: Optional[str] = Field(None, max_length=20)
    frequency: MedicationFrequency = MedicationFrequency.ONCE_DAILY
    frequency_custom: Optional[str] = Field(None, max_length=100)
    route: MedicationRoute = MedicationRoute.ORAL
    timing: Optional[str] = Field(None, max_length=50)
    timing_specific: Optional[str] = Field(None, max_length=100)
    prescribed_for: Optional[str] = Field(None, max_length=255)
    condition_id: Optional[int] = None
    prescribed_by: Optional[str] = Field(None, max_length=255)
    prescription_date: Optional[datetime] = None
    prescription_number: Optional[str] = Field(None, max_length=100)
    refills_remaining: int = 0
    started_date: Optional[datetime] = None
    duration_days: Optional[int] = Field(None, gt=0)
    is_ongoing: bool = True
    instructions: Optional[str] = None
    special_instructions: Optional[str] = None
    is_supplement: bool = False
    is_ayurvedic: bool = False
    source: str = Field(default="self", pattern="^(self|practitioner|pharmacy)$")
    doses_per_day: int = Field(default=1, gt=0)


class MedicationUpdate(BaseModel):
    """Update medication request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    generic_name: Optional[str] = Field(None, max_length=255)
    brand_name: Optional[str] = Field(None, max_length=255)
    strength: Optional[str] = Field(None, max_length=100)
    form: Optional[str] = Field(None, max_length=50)
    dosage_amount: Optional[float] = Field(None, gt=0)
    dosage_unit: Optional[str] = Field(None, max_length=20)
    frequency: Optional[MedicationFrequency] = None
    frequency_custom: Optional[str] = Field(None, max_length=100)
    route: Optional[MedicationRoute] = None
    timing: Optional[str] = Field(None, max_length=50)
    timing_specific: Optional[str] = Field(None, max_length=100)
    prescribed_for: Optional[str] = Field(None, max_length=255)
    condition_id: Optional[int] = None
    refills_remaining: Optional[int] = Field(None, ge=0)
    duration_days: Optional[int] = Field(None, gt=0)
    is_ongoing: Optional[bool] = None
    ended_date: Optional[datetime] = None
    instructions: Optional[str] = None
    special_instructions: Optional[str] = None
    is_supplement: Optional[bool] = None
    is_ayurvedic: Optional[bool] = None
    doses_per_day: Optional[int] = Field(None, gt=0)
    missed_doses: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = None


class MedicationResponse(BaseModel):
    """Medication response."""
    id: int
    user_id: int
    name: str
    generic_name: Optional[str]
    brand_name: Optional[str]
    strength: Optional[str]
    form: Optional[str]
    dosage_amount: Optional[float]
    dosage_unit: Optional[str]
    frequency: MedicationFrequency
    frequency_custom: Optional[str]
    route: MedicationRoute
    timing: Optional[str]
    timing_specific: Optional[str]
    prescribed_for: Optional[str]
    condition_id: Optional[int]
    prescribed_by: Optional[str]
    prescription_date: Optional[datetime]
    prescription_number: Optional[str]
    refills_remaining: int
    started_date: Optional[datetime]
    ended_date: Optional[datetime]
    duration_days: Optional[int]
    is_ongoing: bool
    instructions: Optional[str]
    special_instructions: Optional[str]
    is_supplement: bool
    is_ayurvedic: bool
    source: str
    verified: bool
    doses_per_day: int
    missed_doses: int
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True