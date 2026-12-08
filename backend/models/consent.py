"""Consent and privacy model."""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Boolean, Text, Enum, Index
)
from sqlalchemy.orm import relationship
from backend.database import Base


class ConsentType(str, enum.Enum):
    """Types of consent."""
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


class ConsentStatus(str, enum.Enum):
    """Consent status."""
    GRANTED = "granted"
    DENIED = "denied"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"
    PENDING = "pending"


class Consent(Base):
    """User consent records for compliance."""
    __tablename__ = "consents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Consent details
    consent_type = Column(Enum(ConsentType), nullable=False, index=True)
    status = Column(Enum(ConsentStatus), default=ConsentStatus.PENDING, nullable=False, index=True)
    version = Column(String(20), nullable=False)  # Document version

    # Consent metadata
    granted_at = Column(DateTime, nullable=True)
    denied_at = Column(DateTime, nullable=True)
    withdrawn_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)

    # Context
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    referrer = Column(String(500), nullable=True)
    locale = Column(String(10), nullable=True)

    # Legal
    legal_basis = Column(String(100), nullable=True)  # GDPR legal basis
    witness = Column(String(255), nullable=True)  # For medical consents

    # Withdrawal
    withdrawal_reason = Column(Text, nullable=True)
    withdrawal_method = Column(String(50), nullable=True)  # ui, email, support

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="consents")

    __table_args__ = (
        Index("ix_consents_user_type", "user_id", "consent_type"),
        Index("ix_consents_user_status", "user_id", "status"),
    )

    def is_valid(self) -> bool:
        """Check if consent is currently valid."""
        if self.status != ConsentStatus.GRANTED:
            return False
        if self.expires_at and datetime.utcnow() > self.expires_at:
            return False
        return True

    def grant(self, ip_address: str = None, user_agent: str = None) -> None:
        """Grant consent."""
        self.status = ConsentStatus.GRANTED
        self.granted_at = datetime.utcnow()
        self.ip_address = ip_address
        self.user_agent = user_agent

    def deny(self) -> None:
        """Deny consent."""
        self.status = ConsentStatus.DENIED
        self.denied_at = datetime.utcnow()

    def withdraw(self, reason: str = None, method: str = None) -> None:
        """Withdraw consent."""
        self.status = ConsentStatus.WITHDRAWN
        self.withdrawn_at = datetime.utcnow()
        self.withdrawal_reason = reason
        self.withdrawal_method = method

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "consent_type": self.consent_type.value,
            "status": self.status.value,
            "version": self.version,
            "granted_at": self.granted_at.isoformat() if self.granted_at else None,
            "denied_at": self.denied_at.isoformat() if self.denied_at else None,
            "withdrawn_at": self.withdrawn_at.isoformat() if self.withdrawn_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "ip_address": self.ip_address,
            "locale": self.locale,
            "legal_basis": self.legal_basis,
            "withdrawal_reason": self.withdrawal_reason,
            "withdrawal_method": self.withdrawal_method,
            "is_valid": self.is_valid(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }