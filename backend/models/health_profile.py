"""Health profile model with Ayurvedic constitution."""
import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, Enum, JSON, Index
)
from sqlalchemy.orm import relationship
from backend.database import Base


class AgniType(str, enum.Enum):
    """Digestive fire types."""
    SAMA = "sama"
    VISHAMA = "vishama"
    TIKSHNA = "tikshna"
    MANDA = "manda"


class KoshthaType(str, enum.Enum):
    """Bowel nature types."""
    MRIDU = "mridu"
    MADHYA = "madhya"
    KRURA = "krura"


class SatmyaType(str, enum.Enum):
    """Suitability/adaptation types."""
    PRAVARA = "pravara"
    MADHYAMA = "madhyama"
    AVARA = "avara"


class ShaktiType(str, enum.Enum):
    """Strength types."""
    PRAVARA = "pravara"
    MADHYAMA = "madhyama"
    AVARA = "avara"


class HealthProfile(Base):
    """Comprehensive health profile with Ayurvedic constitution."""
    __tablename__ = "health_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # Demographics
    date_of_birth = Column(DateTime, nullable=True)
    gender = Column(String(20), nullable=True)  # male, female, other
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    blood_type = Column(String(5), nullable=True)

    # Ayurvedic Constitution (Prakriti) - percentages summing to 100
    prakriti_vata = Column(Integer, default=33, nullable=False)
    prakriti_pitta = Column(Integer, default=33, nullable=False)
    prakriti_kapha = Column(Integer, default=34, nullable=False)
    prakriti_dominant = Column(String(20), nullable=True)  # vata, pitta, kapha, or dual
    prakriti_secondary = Column(String(20), nullable=True)
    prakriti_assessed_at = Column(DateTime, nullable=True)
    prakriti_assessment_method = Column(String(50), nullable=True)  # questionnaire, practitioner, self

    # Current Imbalance (Vikriti)
    vikriti_vata = Column(Integer, default=33, nullable=False)
    vikriti_pitta = Column(Integer, default=33, nullable=False)
    vikriti_kapha = Column(Integer, default=34, nullable=False)
    vikriti_primary_imbalance = Column(String(20), nullable=True)
    vikriti_assessed_at = Column(DateTime, nullable=True)

    # Digestive & Metabolic
    agni_type = Column(Enum(AgniType), default=AgniType.SAMA, nullable=False)
    koshtha_type = Column(Enum(KoshthaType), default=KoshthaType.MADHYA, nullable=False)

    # Tissue Quality (Sara) - 1-100 scale
    sara_rasa = Column(Integer, nullable=True)
    sara_rakta = Column(Integer, nullable=True)
    sara_mamsa = Column(Integer, nullable=True)
    sara_medas = Column(Integer, nullable=True)
    sara_asthi = Column(Integer, nullable=True)
    sara_majja = Column(Integer, nullable=True)
    sara_shukra = Column(Integer, nullable=True)
    sara_satva = Column(Integer, nullable=True)

    # Adaptability & Strength
    satmya = Column(Enum(SatmyaType), default=SatmyaType.MADHYAMA, nullable=False)
    vyayama_shakti = Column(Enum(ShaktiType), default=ShaktiType.MADHYAMA, nullable=False)
    ahara_shakti = Column(Enum(ShaktiType), default=ShaktiType.MADHYAMA, nullable=False)

    # Lifestyle Factors
    sleep_hours = Column(Float, nullable=True)
    sleep_quality = Column(String(20), nullable=True)  # poor, fair, good, excellent
    exercise_frequency = Column(String(20), nullable=True)  # none, occasional, regular, intense
    exercise_types = Column(JSON, nullable=True)  # list of exercise types
    stress_level = Column(String(20), nullable=True)  # low, moderate, high, very-high
    diet_type = Column(String(30), nullable=True)  # vegetarian, vegan, omnivore, ayurvedic, other
    meal_timing = Column(String(20), nullable=True)  # regular, irregular
    digestion_quality = Column(String(20), nullable=True)  # poor, fair, good, excellent
    bowel_movements_per_day = Column(Integer, nullable=True)
    urine_color = Column(String(20), nullable=True)  # clear, pale-yellow, dark-yellow, amber, brown
    tongue_coating = Column(String(20), nullable=True)  # none, thin-white, thick-white, yellow, brown, black

    # Vitals
    pulse_rate = Column(Integer, nullable=True)
    bp_systolic = Column(Integer, nullable=True)
    bp_diastolic = Column(Integer, nullable=True)
    temperature_c = Column(Float, nullable=True)

    # Assessment metadata
    assessed_by = Column(String(50), nullable=True)  # self, practitioner, ai
    assessment_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="health_profile")

    __table_args__ = (
        Index("ix_health_profiles_user", "user_id"),
    )

    @property
    def age(self) -> Optional[int]:
        """Calculate age from date of birth."""
        if not self.date_of_birth:
            return None
        today = datetime.utcnow().date()
        dob = self.date_of_birth.date()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    @property
    def bmi(self) -> Optional[float]:
        """Calculate BMI."""
        if not self.height_cm or not self.weight_kg:
            return None
        height_m = self.height_cm / 100
        return round(self.weight_kg / (height_m ** 2), 1)

    @property
    def prakriti_type(self) -> str:
        """Get dominant prakriti type."""
        scores = {
            "vata": self.prakriti_vata,
            "pitta": self.prakriti_pitta,
            "kapha": self.prakriti_kapha,
        }
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        if not any(scores.values()):
            # Never assessed: "tridoshic" would be a claim we have no answers for.
            return "none"
        if sorted_scores[0][1] >= 50:
            return sorted_scores[0][0]
        elif sorted_scores[1][1] >= 30:
            return f"{sorted_scores[0][0]}-{sorted_scores[1][0]}"
        return "tridoshic"

    @property
    def vikriti_type(self) -> str:
        """Get primary vikriti imbalance (``none`` when nothing is aggravated)."""
        scores = {
            "vata": self.vikriti_vata,
            "pitta": self.vikriti_pitta,
            "kapha": self.vikriti_kapha,
        }
        if not any(scores.values()):
            return "none"
        return max(scores, key=scores.get)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            "gender": self.gender,
            "height_cm": self.height_cm,
            "weight_kg": self.weight_kg,
            "blood_type": self.blood_type,
            "age": self.age,
            "bmi": self.bmi,
            "prakriti": {
                "vata": self.prakriti_vata,
                "pitta": self.prakriti_pitta,
                "kapha": self.prakriti_kapha,
                "dominant": self.prakriti_dominant or self.prakriti_type,
                "secondary": self.prakriti_secondary,
                "type": self.prakriti_type,
            },
            "vikriti": {
                "vata": self.vikriti_vata,
                "pitta": self.vikriti_pitta,
                "kapha": self.vikriti_kapha,
                "primary_imbalance": self.vikriti_primary_imbalance or self.vikriti_type,
            },
            "agni_type": self.agni_type.value,
            "koshtha_type": self.koshtha_type.value,
            "sara": {
                "rasa": self.sara_rasa,
                "rakta": self.sara_rakta,
                "mamsa": self.sara_mamsa,
                "medas": self.sara_medas,
                "asthi": self.sara_asthi,
                "majja": self.sara_majja,
                "shukra": self.sara_shukra,
                "satva": self.sara_satva,
            },
            "satmya": self.satmya.value,
            "vyayama_shakti": self.vyayama_shakti.value,
            "ahara_shakti": self.ahara_shakti.value,
            "lifestyle": {
                "sleep_hours": self.sleep_hours,
                "sleep_quality": self.sleep_quality,
                "exercise_frequency": self.exercise_frequency,
                "exercise_types": self.exercise_types,
                "stress_level": self.stress_level,
                "diet_type": self.diet_type,
                "meal_timing": self.meal_timing,
                "digestion_quality": self.digestion_quality,
                "bowel_movements_per_day": self.bowel_movements_per_day,
                "urine_color": self.urine_color,
                "tongue_coating": self.tongue_coating,
            },
            "vitals": {
                "pulse_rate": self.pulse_rate,
                "bp_systolic": self.bp_systolic,
                "bp_diastolic": self.bp_diastolic,
                "temperature_c": self.temperature_c,
            },
            "assessment": {
                "assessed_by": self.assessed_by,
                "notes": self.assessment_notes,
                "prakriti_assessed_at": self.prakriti_assessed_at.isoformat() if self.prakriti_assessed_at else None,
                "vikriti_assessed_at": self.vikriti_assessed_at.isoformat() if self.vikriti_assessed_at else None,
            },
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }