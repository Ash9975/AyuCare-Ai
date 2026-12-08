"""Preference schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class Language(str, Enum):
    ENGLISH = "en"
    HINDI = "hi"
    MARATHI = "mr"


class Theme(str, Enum):
    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"


class NotificationFrequency(str, Enum):
    REAL_TIME = "real_time"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    NEVER = "never"


class PreferenceUpdate(BaseModel):
    """Update preferences request."""
    language: Optional[Language] = None
    timezone: Optional[str] = None
    date_format: Optional[str] = None
    time_format: Optional[str] = Field(None, pattern="^(12h|24h)$")

    theme: Optional[Theme] = None
    compact_mode: Optional[bool] = None
    animations_enabled: Optional[bool] = None
    reduced_motion: Optional[bool] = None

    email_notifications: Optional[bool] = None
    push_notifications: Optional[bool] = None
    sms_notifications: Optional[bool] = None
    notification_frequency: Optional[NotificationFrequency] = None

    notify_assessment_reminders: Optional[bool] = None
    notify_daily_log_reminders: Optional[bool] = None
    notify_medication_reminders: Optional[bool] = None
    notify_appointment_reminders: Optional[bool] = None
    notify_progress_reports: Optional[bool] = None
    notify_new_recommendations: Optional[bool] = None
    notify_safety_alerts: Optional[bool] = None
    notify_community_updates: Optional[bool] = None

    quiet_hours_start: Optional[str] = Field(None, pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    quiet_hours_end: Optional[str] = Field(None, pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")

    data_sharing_consent: Optional[bool] = None
    analytics_consent: Optional[bool] = None
    marketing_consent: Optional[bool] = None
    profile_visibility: Optional[str] = Field(None, pattern="^(private|practitioners|public)$")

    preferred_practitioner_type: Optional[str] = None
    preferred_communication: Optional[str] = Field(None, pattern="^(chat|video|phone|email)$")
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    emergency_contact_relationship: Optional[str] = None

    ai_personality: Optional[str] = Field(None, pattern="^(supportive|direct|balanced)$")
    ai_detail_level: Optional[str] = Field(None, pattern="^(brief|moderate|detailed)$")
    ai_language_style: Optional[str] = Field(None, pattern="^(simple|technical|traditional)$")

    wellness_goals: Optional[List[Dict[str, Any]]] = None
    focus_areas: Optional[List[str]] = None
    custom_settings: Optional[Dict[str, Any]] = None


class PreferenceResponse(BaseModel):
    """Preferences response."""
    id: int
    user_id: int
    language: Language
    timezone: str
    date_format: str
    time_format: str
    theme: Theme
    compact_mode: bool
    animations_enabled: bool
    reduced_motion: bool
    email_notifications: bool
    push_notifications: bool
    sms_notifications: bool
    notification_frequency: NotificationFrequency
    notify_assessment_reminders: bool
    notify_daily_log_reminders: bool
    notify_medication_reminders: bool
    notify_appointment_reminders: bool
    notify_progress_reports: bool
    notify_new_recommendations: bool
    notify_safety_alerts: bool
    notify_community_updates: bool
    quiet_hours_start: str
    quiet_hours_end: str
    data_sharing_consent: bool
    analytics_consent: bool
    marketing_consent: bool
    profile_visibility: str
    preferred_practitioner_type: Optional[str]
    preferred_communication: str
    emergency_contact_name: Optional[str]
    emergency_contact_phone: Optional[str]
    emergency_contact_relationship: Optional[str]
    ai_personality: str
    ai_detail_level: str
    ai_language_style: str
    wellness_goals: Optional[List[Dict[str, Any]]]
    focus_areas: Optional[List[str]]
    custom_settings: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True