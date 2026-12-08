"""Recommendation schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class RecommendationType(str, Enum):
    FORMULATION = "formulation"
    HERB = "herb"
    DIET = "diet"
    LIFESTYLE = "lifestyle"
    EXERCISE = "exercise"
    SLEEP = "sleep"
    HYDRATION = "hydration"
    STRESS_MANAGEMENT = "stress_management"
    ROUTINE = "routine"
    PANCHAKARMA = "panchakarma"
    FOLLOWUP = "followup"
    REFERRAL = "referral"
    SAFETY_ALERT = "safety_alert"


class RecommendationStatus(str, Enum):
    ACTIVE = "active"
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    COMPLETED = "completed"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"


class EvidenceGrade(str, Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    TRADITIONAL = "traditional"


class RecommendationPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RecommendationResponse(BaseModel):
    """Recommendation response."""
    id: int
    user_id: int
    type: RecommendationType
    title: str
    description: str
    detailed_instructions: Optional[str]
    status: RecommendationStatus
    priority: RecommendationPriority
    evidence_grade: EvidenceGrade
    source: str
    generated_by: Optional[str]
    conversation_id: Optional[int]
    condition_ids: Optional[List[int]]
    symptom_names: Optional[List[str]]
    contraindications: Optional[List[str]]
    interactions: Optional[List[str]]
    dosage: Optional[str]
    frequency: Optional[str]
    timing: Optional[str]
    duration_days: Optional[int]
    duration_weeks: Optional[int]
    food_items: Optional[List[str]]
    foods_to_avoid: Optional[List[str]]
    lifestyle_changes: Optional[List[str]]
    exercise_details: Optional[Dict[str, Any]]
    adherence_target: Optional[str]
    tracking_metrics: Optional[List[str]]
    starts_at: datetime
    expires_at: Optional[datetime]
    completed_at: Optional[datetime]
    review_at: Optional[datetime]
    reviewed_at: Optional[datetime]
    reviewed_by: Optional[str]
    review_notes: Optional[str]
    confidence_score: Optional[float]
    reasoning: Optional[str]
    references: Optional[List[str]]
    tags: Optional[List[str]]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RecommendationFeedbackCreate(BaseModel):
    """Create recommendation feedback."""
    recommendation_id: int
    rating: int = Field(..., ge=1, le=5)
    helpful: Optional[bool] = None
    comment: Optional[str] = None
    tried: bool = False
    adherence_duration_days: Optional[int] = Field(None, ge=0)
    perceived_effectiveness: Optional[int] = Field(None, ge=1, le=10)
    side_effects: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


class RecommendationFeedbackResponse(BaseModel):
    """Recommendation feedback response."""
    id: int
    recommendation_id: int
    user_id: int
    rating: int
    helpful: Optional[bool]
    comment: Optional[str]
    tried: bool
    adherence_duration_days: Optional[int]
    perceived_effectiveness: Optional[int]
    side_effects: Optional[str]
    context: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True