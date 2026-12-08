"""Authentication schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, validator


class UserRegister(BaseModel):
    """User registration request."""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=8, max_length=128, description="Password (min 8 chars)")
    password_confirm: str = Field(..., description="Password confirmation")
    name: str = Field(..., min_length=1, max_length=255, description="Full name")
    consent_terms: bool = Field(..., description="Accept terms of service")
    consent_privacy: bool = Field(..., description="Accept privacy policy")
    consent_medical: bool = Field(..., description="Accept medical disclaimer")
    consent_data_processing: bool = Field(..., description="Accept data processing")
    language: Optional[str] = Field(default="en", description="Preferred language")

    @validator("password_confirm")
    def passwords_match(cls, v, values):
        if "password" in values and v != values["password"]:
            raise ValueError("Passwords do not match")
        return v

    @validator("consent_terms", "consent_privacy", "consent_medical", "consent_data_processing")
    def consent_required(cls, v):
        if not v:
            raise ValueError("Consent is required")
        return v


class UserLogin(BaseModel):
    """User login request."""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="Password")
    remember_me: bool = Field(default=False, description="Extend session expiry")


class TokenResponse(BaseModel):
    """Token response."""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiry in seconds")
    user: dict = Field(..., description="User info")


class TokenRefresh(BaseModel):
    """Token refresh request."""
    refresh_token: str = Field(..., description="Refresh token")


class PasswordResetRequest(BaseModel):
    """Password reset request."""
    email: EmailStr = Field(..., description="User email address")


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation."""
    token: str = Field(..., description="Reset token")
    password: str = Field(..., min_length=8, max_length=128, description="New password")
    password_confirm: str = Field(..., description="Password confirmation")

    @validator("password_confirm")
    def passwords_match(cls, v, values):
        if "password" in values and v != values["password"]:
            raise ValueError("Passwords do not match")
        return v


class EmailVerification(BaseModel):
    """Email verification request."""
    token: str = Field(..., description="Verification token")


class AuthErrorResponse(BaseModel):
    """Auth error response."""
    error: str = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[dict] = Field(default=None, description="Additional error details")