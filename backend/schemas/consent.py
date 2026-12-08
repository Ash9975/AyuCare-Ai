"""Consent schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


class ConsentType(str, Enum):
    TERMS_OF_SERVICE = "terms_of_service"
    PRIVACY_POLICY = "privacy_policy"
    MEDICAL_DISCLAIMER = "medical_disclaimer"
    DATA_PROCESSING = "data_processing"
    HEALTH_DATA_SHARING = "health_data_sharing"
    RESEARCH_PARTICIPATION = "research_participation"
    MARKETING_COMMUNICATIONS = "marketing_communications"
    AI_INTERACTION = "ai_interaction"
    TELEMEDICINE = "telemedicine"
    EMERGENCY_CONTACT = "emergency_contact"


class ConsentStatus(str, Enum):
    GRANTED = "granted"
    DENIED = "denied"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"
    PENDING = "pending"


class ConsentCreate(BaseModel):
    """Create consent request."""
    consent_type: ConsentType
    status: ConsentStatus = ConsentStatus.PENDING
    version: str = Field(..., min_length=1, max_length=20)
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    locale: Optional[str] = None
    legal_basis: Optional[str] = None


class ConsentUpdate(BaseModel):
    """Update consent request."""
    status: Optional[ConsentStatus] = None
    version: Optional[str] = Field(None, max_length=20)
    withdrawal_reason: Optional[str] = None
    withdrawal_method: Optional[str] = None


class ConsentResponse(BaseModel):
    """Consent response."""
    id: int
    user_id: int
    consent_type: ConsentType
    status: ConsentStatus
    version: str
    granted_at: Optional[datetime]
    denied_at: Optional[datetime]
    withdrawn_at: Optional[datetime]
    expires_at: Optional[datetime]
    ip_address: Optional[str]
    locale: Optional[str]
    legal_basis: Optional[str]
    withdrawal_reason: Optional[str]
    withdrawal_method: Optional[str]
    is_valid: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True