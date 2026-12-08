"""User preferences model."""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Boolean, JSON, Text, Enum
)
from sqlalchemy.orm import relationship
from backend.database import Base


class Language(str, enum.Enum):
    """Supported languages."""
    ENGLISH = "en"
    HINDI = "hi"
    MARATHI = "mr"


class Theme(str, enum.Enum):
    """UI theme options."""
    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"


class NotificationFrequency(str, enum.Enum):
    """Notification frequency preferences."""
    REAL_TIME = "real_time"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    NEVER = "never"


class Preference(Base):
    """User preferences and settings."""
    __tablename__ = "preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # Language & Localization
    language = Column(Enum(Language), default=Language.ENGLISH, nullable=False)
    timezone = Column(String(50), default="UTC", nullable=False)
    date_format = Column(String(20), default="YYYY-MM-DD", nullable=False)
    time_format = Column(String(10), default="24h", nullable=False)  # 12h, 24h

    # UI Preferences
    theme = Column(Enum(Theme), default=Theme.SYSTEM, nullable=False)
    compact_mode = Column(Boolean, default=False, nullable=False)
    animations_enabled = Column(Boolean, default=True, nullable=False)
    reduced_motion = Column(Boolean, default=False, nullable=False)

    # Notification Preferences
    email_notifications = Column(Boolean, default=True, nullable=False)
    push_notifications = Column(Boolean, default=True, nullable=False)
    sms_notifications = Column(Boolean, default=False, nullable=False)

    notification_frequency = Column(Enum(NotificationFrequency), default=NotificationFrequency.DAILY, nullable=False)

    # Specific notification types
    notify_assessment_reminders = Column(Boolean, default=True, nullable=False)
    notify_daily_log_reminders = Column(Boolean, default=True, nullable=False)
    notify_medication_reminders = Column(Boolean, default=True, nullable=False)
    notify_appointment_reminders = Column(Boolean, default=True, nullable=False)
    notify_progress_reports = Column(Boolean, default=True, nullable=False)
    notify_new_recommendations = Column(Boolean, default=True, nullable=False)
    notify_safety_alerts = Column(Boolean, default=True, nullable=False)
    notify_community_updates = Column(Boolean, default=False, nullable=False)

    # Quiet hours
    quiet_hours_start = Column(String(5), default="22:00", nullable=False)
    quiet_hours_end = Column(String(5), default="07:00", nullable=False)

    # Privacy & Data
    data_sharing_consent = Column(Boolean, default=False, nullable=False)
    analytics_consent = Column(Boolean, default=True, nullable=False)
    marketing_consent = Column(Boolean, default=False, nullable=False)
    profile_visibility = Column(String(20), default="private", nullable=False)  # private, practitioners, public

    # Health Preferences
    preferred_practitioner_type = Column(String(50), nullable=True)  # ayurvedic, allopathic, integrative
    preferred_communication = Column(String(20), default="chat", nullable=False)  # chat, video, phone, email
    emergency_contact_name = Column(String(255), nullable=True)
    emergency_contact_phone = Column(String(50), nullable=True)
    emergency_contact_relationship = Column(String(50), nullable=True)

    # AI Preferences
    ai_personality = Column(String(20), default="balanced", nullable=False)  # supportive, direct, balanced
    ai_detail_level = Column(String(20), default="moderate", nullable=False)  # brief, moderate, detailed
    ai_language_style = Column(String(20), default="simple", nullable=False)  # simple, technical, traditional

    # Wellness Goals
    wellness_goals = Column(JSON, nullable=True)  # Array of goal objects
    focus_areas = Column(JSON, nullable=True)  # Array: sleep, nutrition, exercise, stress, etc.

    # Custom Settings (extensible)
    custom_settings = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="preferences")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "language": self.language.value,
            "timezone": self.timezone,
            "date_format": self.date_format,
            "time_format": self.time_format,
            "theme": self.theme.value,
            "compact_mode": self.compact_mode,
            "animations_enabled": self.animations_enabled,
            "reduced_motion": self.reduced_motion,
            "notifications": {
                "email": self.email_notifications,
                "push": self.push_notifications,
                "sms": self.sms_notifications,
                "frequency": self.notification_frequency.value,
                "types": {
                    "assessment_reminders": self.notify_assessment_reminders,
                    "daily_log_reminders": self.notify_daily_log_reminders,
                    "medication_reminders": self.notify_medication_reminders,
                    "appointment_reminders": self.notify_appointment_reminders,
                    "progress_reports": self.notify_progress_reports,
                    "new_recommendations": self.notify_new_recommendations,
                    "safety_alerts": self.notify_safety_alerts,
                    "community_updates": self.notify_community_updates,
                },
                "quiet_hours": {
                    "start": self.quiet_hours_start,
                    "end": self.quiet_hours_end,
                },
            },
            "privacy": {
                "data_sharing": self.data_sharing_consent,
                "analytics": self.analytics_consent,
                "marketing": self.marketing_consent,
                "profile_visibility": self.profile_visibility,
            },
            "health": {
                "preferred_practitioner_type": self.preferred_practitioner_type,
                "preferred_communication": self.preferred_communication,
                "emergency_contact": {
                    "name": self.emergency_contact_name,
                    "phone": self.emergency_contact_phone,
                    "relationship": self.emergency_contact_relationship,
                },
            },
            "ai": {
                "personality": self.ai_personality,
                "detail_level": self.ai_detail_level,
                "language_style": self.ai_language_style,
            },
            "wellness": {
                "goals": self.wellness_goals,
                "focus_areas": self.focus_areas,
            },
            "custom": self.custom_settings,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }