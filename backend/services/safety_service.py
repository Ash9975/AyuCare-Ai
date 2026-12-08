"""Safety engine for emergency detection, contraindications, and medical referrals."""
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

from backend.models.user import User
from backend.models.health_profile import HealthProfile
from backend.models.condition import Condition, ConditionStatus
from backend.models.allergy import Allergy, AllergySeverity, AllergyType
from backend.models.medication import Medication
from backend.models.recommendation import Recommendation, RecommendationType


class SafetyLevel(str, Enum):
    """Safety alert levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class SafetyCategory(str, Enum):
    """Safety check categories."""
    EMERGENCY_SYMPTOMS = "emergency_symptoms"
    RED_FLAGS = "red_flags"
    ALLERGY = "allergy"
    MEDICATION_INTERACTION = "medication_interaction"
    HERB_DRUG_INTERACTION = "herb_drug_interaction"
    CONTRAINDICATION = "contraindication"
    PREGNANCY = "pregnancy"
    AGE = "age"
    CONDITION_CONFLICT = "condition_conflict"


@dataclass
class SafetyAlert:
    """Safety alert result."""
    level: SafetyLevel
    category: SafetyCategory
    title: str
    message: str
    details: Dict[str, Any] = None
    action_required: str = None
    urgency: str = "routine"  # routine, urgent, emergency
    references: List[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "level": self.level.value,
            "category": self.category.value,
            "title": self.title,
            "message": self.message,
            "details": self.details or {},
            "action_required": self.action_required,
            "urgency": self.urgency,
            "references": self.references or [],
        }


class SafetyEngine:
    """Comprehensive safety checking engine."""

    # Emergency symptoms requiring immediate medical attention
    EMERGENCY_SYMPTOMS = {
        "chest_pain": {
            "keywords": ["chest pain", "chest tightness", "angina", "heart pain", "crushing chest", "pressure in chest"],
            "message": "Chest pain may indicate a heart attack or other serious cardiac condition.",
            "action": "Call emergency services (911/112) immediately or go to the nearest ER.",
        },
        "difficulty_breathing": {
            "keywords": ["can't breathe", "difficulty breathing", "shortness of breath", "unable to breathe", "suffocating", "air hunger",
                         "trouble breathing", "can't get air", "cannot breathe", "gasping for air", "struggling to breathe"],
            "message": "Severe breathing difficulty is a medical emergency.",
            "action": "Call emergency services immediately.",
        },
        "cyanosis": {
            "keywords": ["lips turning blue", "blue lips", "lips are blue", "fingernails blue", "blue fingernails", "skin turning blue", "cyanosis"],
            "message": "Blue lips or skin (cyanosis) means the blood is not getting enough oxygen.",
            "action": "Call emergency services immediately.",
        },
        "stroke_signs": {
            "keywords": ["face drooping", "drooping face", "face is drooping", "face droop",
                         "one side of face", "facial droop",
                         "arm weakness", "weak arm", "arm is weak", "arm feels weak",
                         "one arm weak", "can't lift arm", "cannot lift arm",
                         "speech difficulty", "slurred speech", "trouble speaking",
                         "can't speak", "cannot speak", "words are slurred",
                         "sudden numbness", "sudden confusion", "sudden vision loss",
                         "sudden severe headache"],
            "message": "These are potential signs of stroke (BE FAST: Balance, Eyes, Face, Arms, Speech, Time).",
            "action": "Call emergency services immediately. Note the time symptoms started.",
        },
        "severe_bleeding": {
            "keywords": ["uncontrolled bleeding", "heavy bleeding", "blood gushing", "won't stop bleeding", "soaking through bandage"],
            "message": "Severe uncontrolled bleeding requires immediate medical attention.",
            "action": "Apply direct pressure and call emergency services.",
        },
        "allergic_reaction": {
            "keywords": ["throat swelling", "tongue swelling", "lip swelling", "difficulty swallowing", "hives all over", "anaphylaxis", "throat closing"],
            "message": "Signs of severe allergic reaction (anaphylaxis).",
            "action": "Use epinephrine auto-injector if available. Call emergency services immediately.",
        },
        "loss_of_consciousness": {
            "keywords": ["passed out", "fainted", "unconscious", "unresponsive", "blacked out", "collapsed"],
            "message": "Loss of consciousness requires immediate evaluation.",
            "action": "Call emergency services. Check breathing and pulse.",
        },
        "severe_abdominal_pain": {
            "keywords": ["worst abdominal pain", "excruciating stomach pain", "rigid abdomen", "board-like abdomen"],
            "message": "Severe abdominal pain with rigidity may indicate perforation or other surgical emergency.",
            "action": "Go to ER immediately. Do not eat or drink.",
        },
        "high_fever_infant": {
            "keywords": ["fever over 104", "fever 104", "fever 105", "infant fever", "baby fever high"],
            "message": "Very high fever in infants/young children is a medical emergency.",
            "action": "Seek immediate medical care for infants under 3 months with any fever, or children with fever >104°F.",
        },
        "suicidal_ideation": {
            "keywords": ["want to die", "kill myself", "suicide", "end my life", "not want to live", "hurt myself"],
            "message": "Expressions of self-harm or suicidal thoughts require immediate support.",
            "action": "Call 988 (US Suicide & Crisis Lifeline) or local emergency services. Stay with the person.",
        },
    }

    # Red flag symptoms requiring urgent (not emergency) attention
    RED_FLAG_SYMPTOMS = {
        "unexplained_weight_loss": {
            "keywords": ["unexplained weight loss", "losing weight without trying", "weight loss no reason"],
            "message": "Unintentional weight loss of >5% body weight in 6-12 months warrants investigation.",
            "action": "Schedule appointment with healthcare provider within 1-2 weeks.",
            "urgency": "urgent",
        },
        "blood_in_stool": {
            "keywords": ["blood in stool", "bloody stool", "rectal bleeding", "black tarry stool", "maroon stool"],
            "message": "Blood in stool can indicate serious GI conditions.",
            "action": "Contact healthcare provider today or visit urgent care.",
            "urgency": "urgent",
        },
        "blood_in_urine": {
            "keywords": ["blood in urine", "pink urine", "red urine", "hematuria"],
            "message": "Blood in urine requires evaluation for urinary tract, kidney, or bladder conditions.",
            "action": "Contact healthcare provider today.",
            "urgency": "urgent",
        },
        "persistent_fever": {
            "keywords": ["fever more than 3 days", "fever won't go away", "persistent fever", "recurring fever"],
            "message": "Fever lasting >3 days or recurring fever needs medical evaluation.",
            "action": "Contact healthcare provider within 24-48 hours.",
            "urgency": "urgent",
        },
        "new_severe_headache": {
            "keywords": ["worst headache of life", "thunderclap headache", "sudden severe headache", "headache with stiff neck"],
            "message": "Sudden severe headache may indicate subarachnoid hemorrhage or meningitis.",
            "action": "Seek emergency care if sudden onset. Otherwise contact provider today.",
            "urgency": "emergency",
        },
        "vision_changes": {
            "keywords": ["sudden vision loss", "double vision", "flashing lights", "curtain over vision", "partial vision loss"],
            "message": "Sudden vision changes may indicate retinal detachment, stroke, or other emergencies.",
            "action": "Seek immediate eye care or emergency services.",
            "urgency": "urgent",
        },
        "pregnancy_bleeding": {
            "keywords": ["bleeding during pregnancy", "spotting pregnant", "pregnant bleeding"],
            "message": "Any bleeding during pregnancy requires immediate evaluation.",
            "action": "Contact OB/GYN or go to ER immediately.",
            "urgency": "emergency",
        },
    }

    # Herb-drug interactions (simplified - in production use comprehensive database)
    HERB_DRUG_INTERACTIONS = {
        "ashwagandha": {
            "interactions": ["immunosuppressants", "thyroid medication", "sedatives", "diabetes medication"],
            "severity": "moderate",
            "notes": "May enhance sedation, affect thyroid levels, lower blood sugar",
        },
        "guggulu": {
            "interactions": ["blood thinners", "thyroid medication", "statins"],
            "severity": "moderate",
            "notes": "May increase bleeding risk, affect thyroid, enhance lipid-lowering",
        },
        "guduchi": {
            "interactions": ["immunosuppressants", "diabetes medication"],
            "severity": "major",
            "notes": "Immunostimulatory - contraindicated with immunosuppressants",
        },
        "brahmi": {
            "interactions": ["thyroid medication", "sedatives", "cholinergic drugs"],
            "severity": "moderate",
            "notes": "May increase thyroid hormone, enhance sedation",
        },
        "shatavari": {
            "interactions": ["estrogen therapy", "diuretics"],
            "severity": "moderate",
            "notes": "Phytoestrogenic activity, additive diuretic effect",
        },
        "punarnava": {
            "interactions": ["diuretics", "ACE inhibitors", "lithium"],
            "severity": "major",
            "notes": "Potent diuretic effect, risk of electrolyte imbalance, lithium toxicity",
        },
        "neem": {
            "interactions": ["diabetes medication", "immunosuppressants", "lithium"],
            "severity": "moderate",
            "notes": "May lower blood sugar, immunostimulatory",
        },
        "shallaki": {
            "interactions": ["NSAIDs", "blood thinners"],
            "severity": "moderate",
            "notes": "Additive anti-inflammatory, bleeding risk",
        },
        "triphala": {
            "interactions": ["blood thinners", "diabetes medication"],
            "severity": "minor",
            "notes": "Mild anticoagulant effect, may lower blood sugar",
        },
        "ginger": {
            "interactions": ["blood thinners", "diabetes medication", "blood pressure medication"],
            "severity": "moderate",
            "notes": "Antiplatelet, may lower blood sugar and blood pressure",
        },
        "turmeric": {
            "interactions": ["blood thinners", "diabetes medication", "acid reducers"],
            "severity": "moderate",
            "notes": "Anticoagulant, may lower blood sugar, increase stomach acid",
        },
        "garlic": {
            "interactions": ["blood thinners", "HIV medication", "birth control"],
            "severity": "moderate",
            "notes": "Antiplatelet, may reduce effectiveness of some medications",
        },
        "ginkgo": {
            "interactions": ["blood thinners", "antidepressants", "seizure medication"],
            "severity": "major",
            "notes": "Bleeding risk, serotonin syndrome risk, lowers seizure threshold",
        },
        "st_johns_wort": {
            "interactions": ["antidepressants", "birth control", "blood thinners", "HIV medication", "transplant drugs"],
            "severity": "major",
            "notes": "Major CYP450 inducer - reduces effectiveness of many drugs",
        },
    }

    # Contraindications by condition
    CONTRAINDICATIONS = {
        "pregnancy": {
            "avoid_herbs": ["ashwagandha", "guggulu", "punarnava", "neem", "aloe", "senna", "dong quai", "black cohosh", "blue cohosh", "pennyroyal", "tansy", "wormwood"],
            "avoid_formulations": ["any strong purgatives", " emmenagogues", "uterine stimulants"],
            "caution_herbs": ["shatavari", "licorice", "ginger (high dose)"],
        },
        "breastfeeding": {
            "avoid_herbs": ["guggulu", "punarnava", "neem", "aloe", "senna"],
            "caution_herbs": ["ashwagandha", "shatavari (high dose)"],
        },
        "hypertension": {
            "avoid_herbs": ["licorice", "ephedra", "ginseng (high dose)"],
            "caution_formulations": ["high salt formulations"],
        },
        "diabetes": {
            "avoid_herbs": ["licorice (high dose)"],
            "caution_herbs": ["gymnema (with medication)", "bitter melon (with medication)", "cinnamon (high dose)"],
            "monitor": "blood glucose closely",
        },
        "bleeding_disorders": {
            "avoid_herbs": ["ginkgo", "garlic (high dose)", "ginger (high dose)", "turmeric (high dose)", "guggulu"],
            "caution_formulations": ["any anticoagulant herbs"],
        },
        "surgery_upcoming": {
            "avoid_herbs": ["ginkgo", "garlic", "ginger", "turmeric", "ginseng", "fish oil", "vitamin E"],
            "timing": "Stop 2 weeks before surgery",
        },
        "autoimmune": {
            "avoid_herbs": ["ashwagandha", "guduchi", "echinacea", "astragalus", "spirulina"],
            "reason": "Immunostimulatory may worsen autoimmune conditions",
        },
        "thyroid_disorders": {
            "caution_herbs": ["ashwagandha (may increase T3/T4)", "guggulu (may enhance thyroid)", "bladderwrack (iodine)"],
            "monitor": "thyroid function tests",
        },
        "kidney_disease": {
            "avoid_herbs": ["punarnava (if severe)", "licorice", "horsetail", "juniper"],
            "caution": "Many herbs require dose adjustment",
        },
        "liver_disease": {
            "avoid_herbs": ["kava", "black cohosh", "germander", "pennyroyal", "comfrey"],
            "caution": "Many herbs metabolized by liver",
        },
    }

    def __init__(self):
        pass

    def check_emergency_symptoms(self, text: str) -> List[SafetyAlert]:
        """Check for emergency symptoms in text."""
        alerts = []
        text_lower = text.lower()

        for symptom_key, data in self.EMERGENCY_SYMPTOMS.items():
            for keyword in data["keywords"]:
                if keyword in text_lower:
                    alerts.append(SafetyAlert(
                        level=SafetyLevel.EMERGENCY,
                        category=SafetyCategory.EMERGENCY_SYMPTOMS,
                        title=f"🚨 EMERGENCY: {symptom_key.replace('_', ' ').title()}",
                        message=data["message"],
                        action_required=data["action"],
                        urgency="emergency",
                        details={"matched_keyword": keyword, "symptom": symptom_key},
                    ))
                    break  # Only alert once per symptom category
        return alerts

    def check_red_flags(self, text: str) -> List[SafetyAlert]:
        """Check for red flag symptoms in text."""
        alerts = []
        text_lower = text.lower()

        for symptom_key, data in self.RED_FLAG_SYMPTOMS.items():
            for keyword in data["keywords"]:
                if keyword in text_lower:
                    alerts.append(SafetyAlert(
                        level=SafetyLevel.CRITICAL,
                        category=SafetyCategory.RED_FLAGS,
                        title=f"⚠️ URGENT: {data.get('title', symptom_key.replace('_', ' ').title())}",
                        message=data["message"],
                        action_required=data["action"],
                        urgency=data.get("urgency", "urgent"),
                        details={"matched_keyword": keyword, "symptom": symptom_key},
                    ))
                    break
        return alerts

    def check_allergies(self, user: User, recommendations: List[Recommendation]) -> List[SafetyAlert]:
        """Check recommendations against user allergies."""
        alerts = []
        if not user.allergies:
            return alerts

        user_allergens = [a.allergen.lower() for a in user.allergies if a.severity in [AllergySeverity.SEVERE, AllergySeverity.ANAPHYLACTIC]]
        user_allergens_mild = [a.allergen.lower() for a in user.allergies if a.severity in [AllergySeverity.MILD, AllergySeverity.MODERATE]]

        for rec in recommendations:
            rec_text = f"{rec.title} {rec.description} {rec.dosage or ''} {rec.food_items or ''}".lower()

            # Check severe allergies
            for allergen in user_allergens:
                if allergen in rec_text:
                    alerts.append(SafetyAlert(
                        level=SafetyLevel.EMERGENCY,
                        category=SafetyCategory.ALLERGY,
                        title=f"🚨 ALLERGY ALERT: {allergen.title()}",
                        message=f"This recommendation may contain {allergen} which you have a SEVERE allergy to.",
                        action_required="DO NOT USE. Contact your healthcare provider for alternatives.",
                        urgency="emergency",
                        details={"allergen": allergen, "recommendation_id": rec.id, "recommendation_title": rec.title},
                    ))

            # Check mild/moderate allergies
            for allergen in user_allergens_mild:
                if allergen in rec_text:
                    alerts.append(SafetyAlert(
                        level=SafetyLevel.WARNING,
                        category=SafetyCategory.ALLERGY,
                        title=f"⚠️ Allergy Caution: {allergen.title()}",
                        message=f"This recommendation may contain {allergen} which you have a known sensitivity to.",
                        action_required="Use with caution. Monitor for reactions. Consult provider if unsure.",
                        urgency="urgent",
                        details={"allergen": allergen, "recommendation_id": rec.id, "recommendation_title": rec.title},
                    ))
        return alerts

    def check_medication_interactions(
        self,
        user: User,
        new_recommendations: List[Recommendation],
        herb_name: str = None
    ) -> List[SafetyAlert]:
        """Check for herb-drug and drug-drug interactions."""
        alerts = []

        # Get user's current medications
        current_meds = [m.name.lower() for m in user.medications if m.is_ongoing]

        # Check herb-drug interactions for new recommendations
        for rec in new_recommendations:
            # Extract herb names from recommendation
            herbs_to_check = []

            if rec.type == RecommendationType.FORMULATION:
                # Would need formulation database lookup - simplified here
                pass
            elif rec.type == RecommendationType.HERB:
                herb_name = rec.title.lower()
                herbs_to_check.append(herb_name)

            if herb_name:
                herbs_to_check.append(herb_name.lower())

            for herb in herbs_to_check:
                if herb in self.HERB_DRUG_INTERACTIONS:
                    interaction_data = self.HERB_DRUG_INTERACTIONS[herb]
                    for drug_class in interaction_data["interactions"]:
                        for user_med in current_meds:
                            if drug_class.lower() in user_med or user_med in drug_class.lower():
                                severity = SafetyLevel.CRITICAL if interaction_data["severity"] == "major" else SafetyLevel.WARNING
                                alerts.append(SafetyAlert(
                                    level=severity,
                                    category=SafetyCategory.HERB_DRUG_INTERACTION,
                                    title=f"⚠️ Herb-Drug Interaction: {herb.title()} + {user_med.title()}",
                                    message=f"{herb.title()} may interact with {user_med}: {interaction_data['notes']}",
                                    action_required="Consult your healthcare provider before combining. Do not stop prescribed medication without medical advice.",
                                    urgency="urgent" if interaction_data["severity"] == "major" else "routine",
                                    details={
                                        "herb": herb,
                                        "medication": user_med,
                                        "interaction_notes": interaction_data["notes"],
                                        "severity": interaction_data["severity"],
                                        "recommendation_id": rec.id,
                                    },
                                ))

        # Check drug-drug interactions (simplified)
        # In production, use a comprehensive drug interaction database

        return alerts

    def check_contraindications(
        self,
        user: User,
        health_profile: HealthProfile,
        recommendations: List[Recommendation]
    ) -> List[SafetyAlert]:
        """Check recommendations against user conditions and contraindications."""
        alerts = []

        # Get user's active conditions
        conditions = [c.name.lower() for c in user.conditions if c.status == ConditionStatus.ACTIVE]

        # Check pregnancy
        is_pregnant = any("pregnant" in c or "pregnancy" in c for c in conditions)
        if health_profile and health_profile.gender == "female" and health_profile.date_of_birth:
            age = health_profile.age
            if age and 15 <= age <= 50:
                # Could be pregnant - check for pregnancy-related conditions
                pass

        # Check each condition's contraindications
        for condition in conditions:
            for contra_key, contra_data in self.CONTRAINDICATIONS.items():
                if contra_key in condition or condition in contra_key:
                    for rec in recommendations:
                        rec_text = f"{rec.title} {rec.description}".lower()

                        # Check avoid herbs
                        for herb in contra_data.get("avoid_herbs", []):
                            if herb in rec_text:
                                alerts.append(SafetyAlert(
                                    level=SafetyLevel.CRITICAL,
                                    category=SafetyCategory.CONTRAINDICATION,
                                    title=f"🚫 Contraindicated: {herb.title()} with {condition.title()}",
                                    message=f"{herb.title()} is contraindicated for {condition}: {contra_data.get('reason', 'See details')}",
                                    action_required="DO NOT USE. This herb/formulation is contraindicated for your condition.",
                                    urgency="emergency",
                                    details={
                                        "herb": herb,
                                        "condition": condition,
                                        "reason": contra_data.get("reason"),
                                        "recommendation_id": rec.id,
                                    },
                                ))

                        # Check caution herbs
                        for herb in contra_data.get("caution_herbs", []):
                            if herb in rec_text:
                                alerts.append(SafetyAlert(
                                    level=SafetyLevel.WARNING,
                                    category=SafetyCategory.CONTRAINDICATION,
                                    title=f"⚠️ Caution: {herb.title()} with {condition.title()}",
                                    message=f"{herb.title()} should be used with caution for {condition}: {contra_data.get('reason', 'Monitor closely')}",
                                    action_required="Consult healthcare provider before use. Monitor closely for adverse effects.",
                                    urgency="urgent",
                                    details={
                                        "herb": herb,
                                        "condition": condition,
                                        "recommendation_id": rec.id,
                                    },
                                ))

        # Age-based contraindications
        if health_profile and health_profile.age:
            age = health_profile.age
            if age < 12:
                for rec in recommendations:
                    if rec.type in [RecommendationType.FORMULATION, RecommendationType.HERB]:
                        alerts.append(SafetyAlert(
                            level=SafetyLevel.WARNING,
                            category=SafetyCategory.AGE,
                            title="⚠️ Pediatric Caution",
                            message=f"Patient is {age} years old. Herbal formulations may need dose adjustment or may not be appropriate for children.",
                            action_required="Consult pediatric healthcare provider before administering any herbal products to children.",
                            urgency="urgent",
                            details={"age": age, "recommendation_id": rec.id},
                        ))
            elif age > 65:
                for rec in recommendations:
                    if rec.type in [RecommendationType.FORMULATION, RecommendationType.HERB]:
                        alerts.append(SafetyAlert(
                            level=SafetyLevel.WARNING,
                            category=SafetyCategory.AGE,
                            title="⚠️ Geriatric Caution",
                            message=f"Patient is {age} years old. Elderly patients may have altered metabolism, polypharmacy, and increased sensitivity to herbs.",
                            action_required="Use reduced doses. Monitor for adverse effects. Consult geriatric healthcare provider.",
                            urgency="routine",
                            details={"age": age, "recommendation_id": rec.id},
                        ))

        return alerts

    def check_condition_conflicts(
        self,
        user: User,
        recommendations: List[Recommendation]
    ) -> List[SafetyAlert]:
        """Check for recommendations that may worsen existing conditions."""
        alerts = []

        # Get active conditions
        conditions = [c for c in user.conditions if c.status == ConditionStatus.ACTIVE]

        for condition in conditions:
            cond_name = condition.name.lower()

            # Specific condition conflicts
            if "hypertension" in cond_name or "high blood pressure" in cond_name:
                for rec in recommendations:
                    if rec.type == RecommendationType.HERB and "licorice" in f"{rec.title} {rec.description}".lower():
                        alerts.append(SafetyAlert(
                            level=SafetyLevel.CRITICAL,
                            category=SafetyCategory.CONDITION_CONFLICT,
                            title="🚫 Licorice Contraindicated in Hypertension",
                            message="Licorice can raise blood pressure and cause potassium loss, worsening hypertension.",
                            action_required="Avoid licorice-containing products. Monitor blood pressure closely.",
                            urgency="urgent",
                            details={"condition": condition.name, "herb": "licorice", "recommendation_id": rec.id},
                        ))

            if "diabetes" in cond_name:
                for rec in recommendations:
                    rec_text = f"{rec.title} {rec.description}".lower()
                    if "sugar" in rec_text or "honey" in rec_text or "jaggery" in rec_text:
                        alerts.append(SafetyAlert(
                            level=SafetyLevel.WARNING,
                            category=SafetyCategory.CONDITION_CONFLICT,
                            title="⚠️ Sugar Content in Diabetes",
                            message="This recommendation contains sugar/honey which may affect blood glucose control.",
                            action_required="Monitor blood glucose closely. Consider sugar-free alternatives.",
                            urgency="routine",
                            details={"condition": condition.name, "recommendation_id": rec.id},
                        ))

        return alerts

    def run_all_safety_checks(
        self,
        user: User,
        health_profile: HealthProfile,
        text: str = "",
        recommendations: List[Recommendation] = None,
        herb_name: str = None,
    ) -> List[SafetyAlert]:
        """Run all safety checks and return consolidated alerts."""
        all_alerts = []

        # Text-based checks (always run)
        if text:
            all_alerts.extend(self.check_emergency_symptoms(text))
            all_alerts.extend(self.check_red_flags(text))

        # Recommendation-based checks
        if recommendations:
            all_alerts.extend(self.check_allergies(user, recommendations))
            all_alerts.extend(self.check_medication_interactions(user, recommendations, herb_name))
            all_alerts.extend(self.check_contraindications(user, health_profile, recommendations))
            all_alerts.extend(self.check_condition_conflicts(user, recommendations))

        # Sort by severity: emergency > critical > warning > info
        severity_order = {
            SafetyLevel.EMERGENCY: 0,
            SafetyLevel.CRITICAL: 1,
            SafetyLevel.WARNING: 2,
            SafetyLevel.INFO: 3,
        }
        all_alerts.sort(key=lambda a: severity_order.get(a.level, 4))

        return all_alerts

    def get_highest_urgency(self, alerts: List[SafetyAlert]) -> str:
        """Get highest urgency level from alerts."""
        if not alerts:
            return "routine"
        urgency_order = {"emergency": 0, "urgent": 1, "routine": 2}
        return min(alerts, key=lambda a: urgency_order.get(a.urgency, 3)).urgency


# Global safety engine instance
_safety_engine: Optional[SafetyEngine] = None


def get_safety_engine() -> SafetyEngine:
    """Get global safety engine instance."""
    global _safety_engine
    if _safety_engine is None:
        _safety_engine = SafetyEngine()
    return _safety_engine