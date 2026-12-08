"""Tracking schemas for daily logs, symptoms, and adherence."""
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class SleepQuality(str, Enum):
    POOR = "poor"
    FAIR = "fair"
    GOOD = "good"
    EXCELLENT = "excellent"


class MoodLevel(str, Enum):
    VERY_LOW = "very_low"
    LOW = "low"
    NEUTRAL = "neutral"
    GOOD = "good"
    VERY_GOOD = "very_good"


class EnergyLevel(str, Enum):
    VERY_LOW = "very_low"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"


class DailyLogBase(BaseModel):
    """Base daily log fields."""
    log_date: date

    # Sleep
    sleep_hours: Optional[float] = Field(None, ge=0, le=24)
    sleep_quality: Optional[SleepQuality] = None
    sleep_wake_time: Optional[str] = Field(None, pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    sleep_bed_time: Optional[str] = Field(None, pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    sleep_interruptions: Optional[int] = Field(None, ge=0)
    sleep_notes: Optional[str] = None

    # Hydration
    hydration_ml: Optional[int] = Field(None, ge=0)
    hydration_glasses: Optional[int] = Field(None, ge=0)
    hydration_types: Optional[List[str]] = None

    # Exercise
    exercise_minutes: Optional[int] = Field(None, ge=0)
    exercise_type: Optional[str] = None
    exercise_intensity: Optional[str] = Field(None, pattern="^(light|moderate|vigorous)$")
    exercise_types: Optional[List[str]] = None
    exercise_notes: Optional[str] = None

    # Mood & Energy
    mood: Optional[MoodLevel] = None
    mood_notes: Optional[str] = None
    energy_level: Optional[EnergyLevel] = None
    stress_level: Optional[int] = Field(None, ge=1, le=10)

    # Nutrition
    meals_count: Optional[int] = Field(None, ge=0)
    nutrition_quality: Optional[str] = Field(None, pattern="^(poor|fair|good|excellent)$")
    calories_estimate: Optional[int] = Field(None, ge=0)
    diet_adherence: Optional[str] = Field(None, pattern="^(poor|fair|good|excellent)$")

    # Digestion
    bowel_movements: Optional[int] = Field(None, ge=0)
    digestion_quality: Optional[str] = Field(None, pattern="^(poor|fair|good|excellent)$")
    bloating: Optional[bool] = None
    appetite: Optional[str] = Field(None, pattern="^(low|normal|high)$")

    # Vitals
    weight_kg: Optional[float] = Field(None, gt=0)
    bp_systolic: Optional[int] = Field(None, gt=0)
    bp_diastolic: Optional[int] = Field(None, gt=0)
    pulse_rate: Optional[int] = Field(None, gt=0)
    temperature_c: Optional[float] = None

    # Medications
    medications_taken: Optional[List[int]] = None
    supplements_taken: Optional[List[int]] = None
    missed_medications: Optional[List[int]] = None

    # Overall
    overall_rating: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class DailyLogCreate(DailyLogBase):
    """Create daily log request."""
    pass


class DailyLogUpdate(DailyLogBase):
    """Update daily log request."""
    log_date: Optional[date] = None
    is_complete: Optional[bool] = None


class DailyLogResponse(DailyLogBase):
    """Daily log response."""
    id: int
    user_id: int
    is_complete: bool
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SymptomSeverity(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    VERY_SEVERE = "very_severe"


class SymptomLogBase(BaseModel):
    """Base symptom log fields."""
    symptom_name: str = Field(..., min_length=1, max_length=255)
    symptom_id: Optional[str] = None
    symptom_category: Optional[str] = None
    occurred_at: datetime = Field(default_factory=datetime.utcnow)
    duration_minutes: Optional[int] = Field(None, ge=0)
    duration_hours: Optional[float] = Field(None, ge=0)
    severity: SymptomSeverity = SymptomSeverity.MILD
    impact_level: Optional[int] = Field(None, ge=1, le=10)
    pain_scale: Optional[int] = Field(None, ge=1, le=10)
    triggers: Optional[List[str]] = None
    relieving_factors: Optional[List[str]] = None
    aggravating_factors: Optional[List[str]] = None
    associated_symptoms: Optional[List[str]] = None
    location: Optional[str] = None
    laterality: Optional[str] = Field(None, pattern="^(left|right|bilateral|central)$")
    medications_taken: Optional[List[str]] = None
    treatments_tried: Optional[List[str]] = None
    effectiveness: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class SymptomLogCreate(SymptomLogBase):
    """Create symptom log request."""
    pass


class SymptomLogUpdate(BaseModel):
    """Update symptom log request."""
    symptom_name: Optional[str] = Field(None, min_length=1, max_length=255)
    symptom_id: Optional[str] = None
    symptom_category: Optional[str] = None
    occurred_at: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=0)
    duration_hours: Optional[float] = Field(None, ge=0)
    severity: Optional[SymptomSeverity] = None
    impact_level: Optional[int] = Field(None, ge=1, le=10)
    pain_scale: Optional[int] = Field(None, ge=1, le=10)
    triggers: Optional[List[str]] = None
    relieving_factors: Optional[List[str]] = None
    aggravating_factors: Optional[List[str]] = None
    associated_symptoms: Optional[List[str]] = None
    location: Optional[str] = None
    laterality: Optional[str] = Field(None, pattern="^(left|right|bilateral|central)$")
    medications_taken: Optional[List[str]] = None
    treatments_tried: Optional[List[str]] = None
    effectiveness: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class SymptomLogResponse(SymptomLogBase):
    """Symptom log response."""
    id: int
    user_id: int
    source: str
    ai_confidence: Optional[float]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AdherenceStatus(str, Enum):
    TAKEN = "taken"
    MISSED = "missed"
    PARTIAL = "partial"
    SKIPPED = "skipped"
    DELAYED = "delayed"


class AdherenceLogBase(BaseModel):
    """Base adherence log fields."""
    item_type: str = Field(..., pattern="^(medication|supplement|formulation|exercise|routine|diet)$")
    item_id: Optional[int] = None
    item_name: str = Field(..., min_length=1, max_length=255)
    scheduled_date: date
    scheduled_time: Optional[str] = Field(None, pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    timezone: str = "UTC"
    status: AdherenceStatus = AdherenceStatus.MISSED
    taken_at: Optional[datetime] = None
    taken_time: Optional[str] = Field(None, pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    scheduled_dosage: Optional[str] = None
    actual_dosage: Optional[str] = None
    dosage_unit: Optional[str] = None
    reason: Optional[str] = None
    reason_details: Optional[str] = None
    notes: Optional[str] = None
    location: Optional[str] = None
    with_food: Optional[bool] = None


class AdherenceLogCreate(AdherenceLogBase):
    """Create adherence log request."""
    pass


class AdherenceLogUpdate(BaseModel):
    """Update adherence log request."""
    item_type: Optional[str] = Field(None, pattern="^(medication|supplement|formulation|exercise|routine|diet)$")
    item_id: Optional[int] = None
    item_name: Optional[str] = Field(None, min_length=1, max_length=255)
    scheduled_date: Optional[date] = None
    scheduled_time: Optional[str] = Field(None, pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    timezone: Optional[str] = None
    status: Optional[AdherenceStatus] = None
    taken_at: Optional[datetime] = None
    taken_time: Optional[str] = Field(None, pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    scheduled_dosage: Optional[str] = None
    actual_dosage: Optional[str] = None
    dosage_unit: Optional[str] = None
    reason: Optional[str] = None
    reason_details: Optional[str] = None
    notes: Optional[str] = None
    location: Optional[str] = None
    with_food: Optional[bool] = None


class AdherenceLogResponse(AdherenceLogBase):
    """Adherence log response."""
    id: int
    user_id: int
    source: str
    reminder_sent: bool
    reminder_sent_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True