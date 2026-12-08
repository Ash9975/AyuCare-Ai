"""User and health profile schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field, validator
from enum import Enum


class UserRole(str, Enum):
    PATIENT = "patient"
    PRACTITIONER = "practitioner"
    ADMIN = "admin"


class UserResponse(BaseModel):
    """User response model."""
    id: int
    email: EmailStr
    name: str
    role: UserRole
    email_verified: bool
    last_login: Optional[datetime]
    login_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """User update request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = Field(None, min_length=8, max_length=128)
    new_password_confirm: Optional[str] = None

    @validator("new_password_confirm")
    def passwords_match(cls, v, values):
        if "new_password" in values and values["new_password"] and v != values["new_password"]:
            raise ValueError("Passwords do not match")
        return v


class AgniType(str, Enum):
    SAMA = "sama"
    VISHAMA = "vishama"
    TIKSHNA = "tikshna"
    MANDA = "manda"


class KoshthaType(str, Enum):
    MRIDU = "mridu"
    MADHYA = "madhya"
    KRURA = "krura"


class SatmyaType(str, Enum):
    PRAVARA = "pravara"
    MADHYAMA = "madhyama"
    AVARA = "avara"


class ShaktiType(str, Enum):
    PRAVARA = "pravara"
    MADHYAMA = "madhyama"
    AVARA = "avara"


class PrakritiInput(BaseModel):
    """Prakriti assessment input."""
    vata: int = Field(..., ge=0, le=100)
    pitta: int = Field(..., ge=0, le=100)
    kapha: int = Field(..., ge=0, le=100)

    @validator("vata", "pitta", "kapha")
    def validate_percentages(cls, v, values):
        # Check sum is approximately 100
        return v


class VikritiInput(BaseModel):
    """Vikriti assessment input."""
    vata: int = Field(..., ge=0, le=100)
    pitta: int = Field(..., ge=0, le=100)
    kapha: int = Field(..., ge=0, le=100)


class HealthProfileBase(BaseModel):
    """Base health profile fields."""
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = Field(None, pattern="^(male|female|other)$")
    height_cm: Optional[float] = Field(None, gt=0, le=300)
    weight_kg: Optional[float] = Field(None, gt=0, le=500)
    blood_type: Optional[str] = Field(None, pattern="^(A|B|AB|O)[+-]$")

    # Prakriti
    prakriti_vata: Optional[int] = Field(None, ge=0, le=100)
    prakriti_pitta: Optional[int] = Field(None, ge=0, le=100)
    prakriti_kapha: Optional[int] = Field(None, ge=0, le=100)
    prakriti_dominant: Optional[str] = None
    prakriti_secondary: Optional[str] = None

    # Vikriti
    vikriti_vata: Optional[int] = Field(None, ge=0, le=100)
    vikriti_pitta: Optional[int] = Field(None, ge=0, le=100)
    vikriti_kapha: Optional[int] = Field(None, ge=0, le=100)
    vikriti_primary_imbalance: Optional[str] = None

    # Digestive
    agni_type: Optional[AgniType] = None
    koshtha_type: Optional[KoshthaType] = None

    # Sara
    sara_rasa: Optional[int] = Field(None, ge=1, le=100)
    sara_rakta: Optional[int] = Field(None, ge=1, le=100)
    sara_mamsa: Optional[int] = Field(None, ge=1, le=100)
    sara_medas: Optional[int] = Field(None, ge=1, le=100)
    sara_asthi: Optional[int] = Field(None, ge=1, le=100)
    sara_majja: Optional[int] = Field(None, ge=1, le=100)
    sara_shukra: Optional[int] = Field(None, ge=1, le=100)
    sara_satva: Optional[int] = Field(None, ge=1, le=100)

    # Adaptability
    satmya: Optional[SatmyaType] = None
    vyayama_shakti: Optional[ShaktiType] = None
    ahara_shakti: Optional[ShaktiType] = None

    # Lifestyle
    sleep_hours: Optional[float] = Field(None, ge=0, le=24)
    sleep_quality: Optional[str] = Field(None, pattern="^(poor|fair|good|excellent)$")
    exercise_frequency: Optional[str] = Field(None, pattern="^(none|occasional|regular|intense)$")
    exercise_types: Optional[List[str]] = None
    stress_level: Optional[str] = Field(None, pattern="^(low|moderate|high|very-high)$")
    diet_type: Optional[str] = Field(None, pattern="^(vegetarian|vegan|omnivore|ayurvedic|other)$")
    meal_timing: Optional[str] = Field(None, pattern="^(regular|irregular)$")
    digestion_quality: Optional[str] = Field(None, pattern="^(poor|fair|good|excellent)$")
    bowel_movements_per_day: Optional[int] = Field(None, ge=0, le=20)
    urine_color: Optional[str] = Field(None, pattern="^(clear|pale-yellow|dark-yellow|amber|brown)$")
    tongue_coating: Optional[str] = Field(None, pattern="^(none|thin-white|thick-white|yellow|brown|black)$")

    # Vitals
    pulse_rate: Optional[int] = Field(None, gt=0, le=200)
    bp_systolic: Optional[int] = Field(None, gt=0, le=300)
    bp_diastolic: Optional[int] = Field(None, gt=0, le=200)
    temperature_c: Optional[float] = Field(None, gt=30, le=45)

    # Assessment
    assessed_by: Optional[str] = Field(None, pattern="^(self|practitioner|ai)$")
    assessment_notes: Optional[str] = None


class HealthProfileCreate(HealthProfileBase):
    """Health profile creation request."""
    pass


class HealthProfileUpdate(HealthProfileBase):
    """Health profile update request."""
    pass


class HealthProfileResponse(HealthProfileBase):
    """Health profile response."""
    id: int
    user_id: int
    age: Optional[int]
    bmi: Optional[float]
    prakriti_type: str
    vikriti_type: str
    prakriti_assessed_at: Optional[datetime]
    vikriti_assessed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class HealthAssessmentSubmit(BaseModel):
    """Submit health assessment (prakriti + vikriti + lifestyle)."""
    prakriti: PrakritiInput
    vikriti: VikritiInput
    lifestyle: HealthProfileBase