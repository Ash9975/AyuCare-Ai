"""User service for profile and health management."""
from datetime import datetime
from typing import Optional, List
from sqlalchemy.orm import Session

from backend.models.user import User
from backend.models.health_profile import HealthProfile
from backend.models.condition import Condition, ConditionStatus, ConditionSeverity
from backend.models.allergy import Allergy, AllergySeverity, AllergyType
from backend.models.medication import Medication, MedicationRoute, MedicationFrequency
from backend.models.preference import Preference, Language, Theme, NotificationFrequency
from backend.models.consent import Consent, ConsentType, ConsentStatus
from backend.schemas.user import (
    UserUpdate, HealthProfileCreate, HealthProfileUpdate, HealthProfileResponse,
    HealthAssessmentSubmit, PrakritiInput, VikritiInput
)
from backend.schemas.condition import ConditionCreate, ConditionUpdate, ConditionResponse
from backend.schemas.allergy import AllergyCreate, AllergyUpdate, AllergyResponse
from backend.schemas.medication import MedicationCreate, MedicationUpdate, MedicationResponse
from backend.schemas.preference import PreferenceUpdate, PreferenceResponse
from backend.schemas.consent import ConsentCreate, ConsentUpdate, ConsentResponse


class UserService:
    """User profile and health management service."""

    def __init__(self, db: Session):
        self.db = db

    # ==================== User Profile ====================

    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return self.db.query(User).filter(User.id == user_id).first()

    def update_user(self, user_id: int, data: UserUpdate) -> User:
        """Update user profile."""
        user = self.get_user(user_id)
        if not user:
            raise ValueError("User not found")

        # Check email uniqueness if changing
        if data.email and data.email != user.email:
            existing = self.db.query(User).filter(User.email == data.email).first()
            if existing:
                raise ValueError("Email already in use")
            user.email = data.email
            user.email_verified = False

        if data.name:
            user.name = data.name

        # Handle password change
        if data.current_password and data.new_password:
            if not user.verify_password(data.current_password):
                raise ValueError("Current password is incorrect")
            user.set_password(data.new_password)

        self.db.commit()
        self.db.refresh(user)
        return user

    def deactivate_user(self, user_id: int) -> bool:
        """Deactivate user account."""
        user = self.get_user(user_id)
        if not user:
            return False
        user.is_active = False
        # Revoke all sessions
        from backend.models.user import UserSession
        sessions = self.db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.revoked == False,
        ).all()
        for session in sessions:
            session.revoke()
        self.db.commit()
        return True

    # ==================== Health Profile ====================

    def get_health_profile(self, user_id: int) -> Optional[HealthProfile]:
        """Get user's health profile."""
        return self.db.query(HealthProfile).filter(HealthProfile.user_id == user_id).first()

    def create_health_profile(self, user_id: int, data: HealthProfileCreate) -> HealthProfile:
        """Create health profile."""
        existing = self.get_health_profile(user_id)
        if existing:
            raise ValueError("Health profile already exists")

        profile = HealthProfile(user_id=user_id)
        self._update_health_profile(profile, data)
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def update_health_profile(self, user_id: int, data: HealthProfileUpdate) -> HealthProfile:
        """Update health profile."""
        profile = self.get_health_profile(user_id)
        if not profile:
            raise ValueError("Health profile not found")

        self._update_health_profile(profile, data)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def _update_health_profile(self, profile: HealthProfile, data: HealthProfileCreate) -> None:
        """Update health profile fields."""
        # Demographics
        if data.date_of_birth is not None:
            profile.date_of_birth = data.date_of_birth
        if data.gender is not None:
            profile.gender = data.gender
        if data.height_cm is not None:
            profile.height_cm = data.height_cm
        if data.weight_kg is not None:
            profile.weight_kg = data.weight_kg
        if data.blood_type is not None:
            profile.blood_type = data.blood_type

        # Prakriti
        if data.prakriti_vata is not None:
            profile.prakriti_vata = data.prakriti_vata
        if data.prakriti_pitta is not None:
            profile.prakriti_pitta = data.prakriti_pitta
        if data.prakriti_kapha is not None:
            profile.prakriti_kapha = data.prakriti_kapha
        if data.prakriti_dominant is not None:
            profile.prakriti_dominant = data.prakriti_dominant
        if data.prakriti_secondary is not None:
            profile.prakriti_secondary = data.prakriti_secondary

        # Vikriti
        if data.vikriti_vata is not None:
            profile.vikriti_vata = data.vikriti_vata
        if data.vikriti_pitta is not None:
            profile.vikriti_pitta = data.vikriti_pitta
        if data.vikriti_kapha is not None:
            profile.vikriti_kapha = data.vikriti_kapha
        if data.vikriti_primary_imbalance is not None:
            profile.vikriti_primary_imbalance = data.vikriti_primary_imbalance

        # Digestive
        if data.agni_type is not None:
            profile.agni_type = data.agni_type
        if data.koshtha_type is not None:
            profile.koshtha_type = data.koshtha_type

        # Sara
        if data.sara_rasa is not None:
            profile.sara_rasa = data.sara_rasa
        if data.sara_rakta is not None:
            profile.sara_rakta = data.sara_rakta
        if data.sara_mamsa is not None:
            profile.sara_mamsa = data.sara_mamsa
        if data.sara_medas is not None:
            profile.sara_medas = data.sara_medas
        if data.sara_asthi is not None:
            profile.sara_asthi = data.sara_asthi
        if data.sara_majja is not None:
            profile.sara_majja = data.sara_majja
        if data.sara_shukra is not None:
            profile.sara_shukra = data.sara_shukra
        if data.sara_satva is not None:
            profile.sara_satva = data.sara_satva

        # Adaptability
        if data.satmya is not None:
            profile.satmya = data.satmya
        if data.vyayama_shakti is not None:
            profile.vyayama_shakti = data.vyayama_shakti
        if data.ahara_shakti is not None:
            profile.ahara_shakti = data.ahara_shakti

        # Lifestyle
        if data.sleep_hours is not None:
            profile.sleep_hours = data.sleep_hours
        if data.sleep_quality is not None:
            profile.sleep_quality = data.sleep_quality
        if data.exercise_frequency is not None:
            profile.exercise_frequency = data.exercise_frequency
        if data.exercise_types is not None:
            profile.exercise_types = data.exercise_types
        if data.stress_level is not None:
            profile.stress_level = data.stress_level
        if data.diet_type is not None:
            profile.diet_type = data.diet_type
        if data.meal_timing is not None:
            profile.meal_timing = data.meal_timing
        if data.digestion_quality is not None:
            profile.digestion_quality = data.digestion_quality
        if data.bowel_movements_per_day is not None:
            profile.bowel_movements_per_day = data.bowel_movements_per_day
        if data.urine_color is not None:
            profile.urine_color = data.urine_color
        if data.tongue_coating is not None:
            profile.tongue_coating = data.tongue_coating

        # Vitals
        if data.pulse_rate is not None:
            profile.pulse_rate = data.pulse_rate
        if data.bp_systolic is not None:
            profile.bp_systolic = data.bp_systolic
        if data.bp_diastolic is not None:
            profile.bp_diastolic = data.bp_diastolic
        if data.temperature_c is not None:
            profile.temperature_c = data.temperature_c

        # Assessment
        if data.assessed_by is not None:
            profile.assessed_by = data.assessed_by
        if data.assessment_notes is not None:
            profile.assessment_notes = data.assessment_notes

        profile.updated_at = datetime.utcnow()

    def submit_health_assessment(self, user_id: int, data: HealthAssessmentSubmit) -> HealthProfile:
        """Submit complete health assessment (prakriti + vikriti + lifestyle)."""
        profile = self.get_health_profile(user_id)
        if not profile:
            profile = HealthProfile(user_id=user_id)
            self.db.add(profile)

        # Prakriti
        total = data.prakriti.vata + data.prakriti.pitta + data.prakriti.kapha
        if total > 0:
            profile.prakriti_vata = round(data.prakriti.vata / total * 100)
            profile.prakriti_pitta = round(data.prakriti.pitta / total * 100)
            profile.prakriti_kapha = round(data.prakriti.kapha / total * 100)
        else:
            # A zero total means "not answered".  Writing 33/33/34 here would
            # present an invented balanced constitution as a real result, so the
            # scores stay at zero and no dominant dosha is claimed below.
            profile.prakriti_vata = 0
            profile.prakriti_pitta = 0
            profile.prakriti_kapha = 0

        # Determine dominant
        scores = {"vata": profile.prakriti_vata, "pitta": profile.prakriti_pitta, "kapha": profile.prakriti_kapha}
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        if total > 0 and sorted_scores[0][1] > 0:
            profile.prakriti_dominant = sorted_scores[0][0]
            profile.prakriti_secondary = (
                sorted_scores[1][0] if sorted_scores[1][1] >= 30 else None
            )
        else:
            profile.prakriti_dominant = None
            profile.prakriti_secondary = None

        # Vikriti - normalised the same way so both halves stay consistent
        vtotal = data.vikriti.vata + data.vikriti.pitta + data.vikriti.kapha
        if vtotal > 0:
            profile.vikriti_vata = round(data.vikriti.vata / vtotal * 100)
            profile.vikriti_pitta = round(data.vikriti.pitta / vtotal * 100)
            profile.vikriti_kapha = round(data.vikriti.kapha / vtotal * 100)
            vikriti_scores = {
                "vata": profile.vikriti_vata,
                "pitta": profile.vikriti_pitta,
                "kapha": profile.vikriti_kapha,
            }
            profile.vikriti_primary_imbalance = max(vikriti_scores, key=vikriti_scores.get)
        else:
            # No current aggravation reported -> say so instead of naming a
            # dosha that the answers never pointed at.
            profile.vikriti_vata = 0
            profile.vikriti_pitta = 0
            profile.vikriti_kapha = 0
            profile.vikriti_primary_imbalance = None

        # Lifestyle (use HealthProfileCreate logic)
        self._update_health_profile(profile, data.lifestyle)

        profile.prakriti_assessed_at = datetime.utcnow()
        profile.vikriti_assessed_at = datetime.utcnow()
        profile.assessed_by = "self"

        self.db.commit()
        self.db.refresh(profile)
        return profile

    # ==================== Conditions ====================

    def get_conditions(self, user_id: int, status: Optional[ConditionStatus] = None) -> List[Condition]:
        """Get user's conditions."""
        query = self.db.query(Condition).filter(Condition.user_id == user_id)
        if status:
            query = query.filter(Condition.status == status)
        return query.order_by(Condition.created_at.desc()).all()

    def get_condition(self, user_id: int, condition_id: int) -> Optional[Condition]:
        """Get specific condition."""
        return self.db.query(Condition).filter(
            Condition.id == condition_id,
            Condition.user_id == user_id,
        ).first()

    def create_condition(self, user_id: int, data: ConditionCreate) -> Condition:
        """Create condition."""
        condition = Condition(user_id=user_id, **data.dict())
        self.db.add(condition)
        self.db.commit()
        self.db.refresh(condition)
        return condition

    def update_condition(self, user_id: int, condition_id: int, data: ConditionUpdate) -> Condition:
        """Update condition."""
        condition = self.get_condition(user_id, condition_id)
        if not condition:
            raise ValueError("Condition not found")

        update_data = data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(condition, key, value)

        # Auto-set resolved_date if status changes to resolved
        if data.status == ConditionStatus.RESOLVED and not condition.resolved_date:
            condition.resolved_date = datetime.utcnow()

        self.db.commit()
        self.db.refresh(condition)
        return condition

    def delete_condition(self, user_id: int, condition_id: int) -> bool:
        """Delete condition."""
        condition = self.get_condition(user_id, condition_id)
        if not condition:
            return False
        self.db.delete(condition)
        self.db.commit()
        return True

    # ==================== Allergies ====================

    def get_allergies(self, user_id: int) -> List[Allergy]:
        """Get user's allergies."""
        return self.db.query(Allergy).filter(Allergy.user_id == user_id).order_by(Allergy.created_at.desc()).all()

    def get_allergy(self, user_id: int, allergy_id: int) -> Optional[Allergy]:
        """Get specific allergy."""
        return self.db.query(Allergy).filter(
            Allergy.id == allergy_id,
            Allergy.user_id == user_id,
        ).first()

    def create_allergy(self, user_id: int, data: AllergyCreate) -> Allergy:
        """Create allergy."""
        allergy = Allergy(user_id=user_id, **data.dict())
        self.db.add(allergy)
        self.db.commit()
        self.db.refresh(allergy)
        return allergy

    def update_allergy(self, user_id: int, allergy_id: int, data: AllergyUpdate) -> Allergy:
        """Update allergy."""
        allergy = self.get_allergy(user_id, allergy_id)
        if not allergy:
            raise ValueError("Allergy not found")

        update_data = data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(allergy, key, value)

        self.db.commit()
        self.db.refresh(allergy)
        return allergy

    def delete_allergy(self, user_id: int, allergy_id: int) -> bool:
        """Delete allergy."""
        allergy = self.get_allergy(user_id, allergy_id)
        if not allergy:
            return False
        self.db.delete(allergy)
        self.db.commit()
        return True

    # ==================== Medications ====================

    def get_medications(self, user_id: int, ongoing_only: bool = False) -> List[Medication]:
        """Get user's medications."""
        query = self.db.query(Medication).filter(Medication.user_id == user_id)
        if ongoing_only:
            query = query.filter(Medication.is_ongoing == True)
        return query.order_by(Medication.created_at.desc()).all()

    def get_medication(self, user_id: int, medication_id: int) -> Optional[Medication]:
        """Get specific medication."""
        return self.db.query(Medication).filter(
            Medication.id == medication_id,
            Medication.user_id == user_id,
        ).first()

    def create_medication(self, user_id: int, data: MedicationCreate) -> Medication:
        """Create medication."""
        medication = Medication(user_id=user_id, **data.dict())
        self.db.add(medication)
        self.db.commit()
        self.db.refresh(medication)
        return medication

    def update_medication(self, user_id: int, medication_id: int, data: MedicationUpdate) -> Medication:
        """Update medication."""
        medication = self.get_medication(user_id, medication_id)
        if not medication:
            raise ValueError("Medication not found")

        update_data = data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(medication, key, value)

        # Auto-set ended_date if is_ongoing becomes False
        if data.is_ongoing is False and not medication.ended_date:
            medication.ended_date = datetime.utcnow()

        self.db.commit()
        self.db.refresh(medication)
        return medication

    def delete_medication(self, user_id: int, medication_id: int) -> bool:
        """Delete medication."""
        medication = self.get_medication(user_id, medication_id)
        if not medication:
            return False
        self.db.delete(medication)
        self.db.commit()
        return True

    # ==================== Preferences ====================

    def get_preferences(self, user_id: int) -> Optional[Preference]:
        """Get user preferences."""
        return self.db.query(Preference).filter(Preference.user_id == user_id).first()

    def update_preferences(self, user_id: int, data: PreferenceUpdate) -> Preference:
        """Update user preferences."""
        preferences = self.get_preferences(user_id)
        if not preferences:
            preferences = Preference(user_id=user_id)
            self.db.add(preferences)

        update_data = data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(preferences, key, value)

        self.db.commit()
        self.db.refresh(preferences)
        return preferences

    # ==================== Consents ====================

    def get_consents(self, user_id: int) -> List[Consent]:
        """Get user consents."""
        return self.db.query(Consent).filter(Consent.user_id == user_id).order_by(Consent.created_at.desc()).all()

    def get_consent(self, user_id: int, consent_type: ConsentType) -> Optional[Consent]:
        """Get specific consent."""
        return self.db.query(Consent).filter(
            Consent.user_id == user_id,
            Consent.consent_type == consent_type,
        ).first()

    def create_consent(self, user_id: int, data: ConsentCreate) -> Consent:
        """Create or update consent."""
        consent = self.get_consent(user_id, data.consent_type)
        if consent:
            consent.status = data.status
            consent.version = data.version
            if data.status == ConsentStatus.GRANTED:
                consent.grant(data.ip_address, data.user_agent)
            elif data.status == ConsentStatus.DENIED:
                consent.deny()
        else:
            consent = Consent(user_id=user_id, **data.dict())
            if data.status == ConsentStatus.GRANTED:
                consent.grant(data.ip_address, data.user_agent)
            self.db.add(consent)

        self.db.commit()
        self.db.refresh(consent)
        return consent

    def update_consent(self, user_id: int, consent_type: ConsentType, data: ConsentUpdate) -> Consent:
        """Update consent."""
        consent = self.get_consent(user_id, consent_type)
        if not consent:
            raise ValueError("Consent not found")

        if data.status == ConsentStatus.GRANTED and consent.status != ConsentStatus.GRANTED:
            consent.grant()
        elif data.status == ConsentStatus.DENIED:
            consent.deny()
        elif data.status == ConsentStatus.WITHDRAWN:
            consent.withdraw(data.withdrawal_reason, data.withdrawal_method)

        if data.version:
            consent.version = data.version

        self.db.commit()
        self.db.refresh(consent)
        return consent