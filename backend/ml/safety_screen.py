"""Safety screening for the symptom-assessment journey.

Three inputs are screened, in this order, before any routine wellness
recommendation is produced:

1. **Reported model symptoms** -- the 132 features the classifier understands.
   A handful of them (``chest_pain``, ``breathlessness``, ``coma`` ...) are
   emergency presentations in their own right, so they are mapped onto explicit
   flags here rather than relying on substring matching against snake_case.
2. **Free text** -- routed through the existing ``SafetyEngine`` so the
   emergency and red-flag keyword lists stay in one place.
3. **Follow-up answers** -- a *severe* rating or a long-running, worsening
   illness raises urgency even when no single symptom is alarming.

The output is a single decision: ``emergency`` blocks the routine assessment
and returns escalation guidance instead of a wellness plan; ``urgent`` lets the
prediction through but pins a prominent warning to the top of the results.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from backend.services.safety_service import get_safety_engine

# Model symptom -> emergency presentation.  Keys must match
# models/symptom_catalog.json exactly.
_EMERGENCY_SYMPTOM_FLAGS: Dict[str, Dict[str, str]] = {
    "chest_pain": {
        "code": "chest_pain",
        "title": "Chest pain",
        "message": "Chest pain can be a sign of a heart attack or another "
                   "serious cardiac condition.",
        "action": "Call emergency services now, or go to the nearest emergency "
                  "department. Do not drive yourself.",
    },
    "breathlessness": {
        "code": "difficulty_breathing",
        "title": "Breathlessness",
        "message": "Severe difficulty breathing is a medical emergency.",
        "action": "Call emergency services immediately.",
    },
    "coma": {
        "code": "loss_of_consciousness",
        "title": "Unresponsiveness",
        "message": "Unresponsiveness or fainting requires immediate "
                   "evaluation.",
        "action": "Call emergency services immediately. Check breathing and "
                  "pulse.",
    },
    "altered_sensorium": {
        "code": "altered_consciousness",
        "title": "Confusion or altered consciousness",
        "message": "New confusion or altered consciousness can indicate a "
                   "serious underlying condition.",
        "action": "Call emergency services immediately.",
    },
    "weakness_of_one_body_side": {
        "code": "stroke_signs",
        "title": "Weakness on one side",
        "message": "Sudden one-sided weakness is a potential sign of stroke "
                   "(BE FAST: Balance, Eyes, Face, Arms, Speech, Time).",
        "action": "Call emergency services immediately and note the time "
                  "symptoms started.",
    },
    "slurred_speech": {
        "code": "stroke_signs",
        "title": "Slurred speech",
        "message": "Slurred speech is a potential sign of stroke.",
        "action": "Call emergency services immediately and note the time "
                  "symptoms started.",
    },
    "acute_liver_failure": {
        "code": "acute_liver_failure",
        "title": "Acute liver failure",
        "message": "Acute liver failure is a life-threatening emergency.",
        "action": "Call emergency services or go to the nearest emergency "
                  "department now.",
    },
}

# Model symptom -> urgent (same/next day) presentation.
_URGENT_SYMPTOM_FLAGS: Dict[str, Dict[str, str]] = {
    "bloody_stool": {
        "code": "blood_in_stool",
        "title": "Blood in stool",
        "message": "Blood in the stool can indicate a serious digestive "
                   "condition and needs to be assessed.",
        "action": "Contact a healthcare provider today, or visit urgent care.",
    },
    "stomach_bleeding": {
        "code": "stomach_bleeding",
        "title": "Stomach bleeding",
        "message": "Bleeding from the stomach is never normal and needs "
                   "prompt assessment.",
        "action": "Contact a healthcare provider today. If bleeding is heavy "
                  "or you feel faint, go to emergency care.",
    },
    "blood_in_sputum": {
        "code": "blood_in_sputum",
        "title": "Blood in sputum",
        "message": "Coughing up blood should be assessed promptly.",
        "action": "Contact a healthcare provider today.",
    },
    "weight_loss": {
        "code": "unexplained_weight_loss",
        "title": "Unintentional weight loss",
        "message": "Losing weight without trying can be a sign of an "
                   "underlying condition that needs investigation.",
        "action": "Schedule an appointment with a healthcare provider within "
                  "1-2 weeks.",
    },
    "yellowing_of_eyes": {
        "code": "jaundice",
        "title": "Yellowing of the eyes",
        "message": "Yellowing of the eyes or skin (jaundice) can signal a "
                   "liver or bile duct problem.",
        "action": "Contact a healthcare provider today for an assessment.",
    },
    "yellowish_skin": {
        "code": "jaundice",
        "title": "Yellowish skin",
        "message": "Yellowish skin can signal a liver or bile duct problem.",
        "action": "Contact a healthcare provider today for an assessment.",
    },
    "irregular_sugar_level": {
        "code": "blood_sugar",
        "title": "Irregular blood sugar levels",
        "message": "Very low or very high blood sugar can become dangerous "
                   "quickly, especially with diabetes medicines.",
        "action": "Check your blood sugar if you can. Contact a healthcare "
                  "provider today; seek emergency care if you are confused, "
                  "drowsy, or unable to drink.",
    },
    "unresponsiveness": {
        "code": "loss_of_consciousness",
        "title": "Unresponsiveness",
        "message": "Unresponsiveness requires immediate evaluation.",
        "action": "Call emergency services immediately.",
    },
}

# Follow-up answers that raise urgency on their own.
_SEVERE_ANSWER_IDS = {"severe"}
_WORSENING_ANSWER_IDS = {"getting_worse", "much_worse"}

# Conditional follow-up answers -> flag.  These come from symptom-specific
# questions (see symptom_assessment_service.build_followup_questions), so only
# people who were asked them can trigger them.
_ANSWER_FLAGS: Dict[tuple, Dict[str, str]] = {
    ("worst_headache", "yes"): {
        "level": "critical",
        "urgency": "emergency",
        "code": "thunderclap_headache",
        "title": "The worst headache of your life",
        "message": "A sudden, extremely severe headache can be caused by "
                   "bleeding around the brain and needs immediate assessment.",
        "action": "Go to an emergency department now, or call emergency "
                  "services.",
    },
    ("urinary_blood", "blood"): {
        "level": "critical",
        "urgency": "urgent",
        "code": "blood_in_urine",
        "title": "Blood in urine",
        "message": "Blood in the urine needs assessment of the urinary tract, "
                   "kidneys, or bladder.",
        "action": "Contact a healthcare provider today.",
    },
    ("urinary_blood", "blood_and_fever"): {
        "level": "critical",
        "urgency": "urgent",
        "code": "blood_in_urine",
        "title": "Blood in urine with fever",
        "message": "Blood in the urine together with a fever can indicate a "
                   "kidney infection.",
        "action": "Contact a healthcare provider today. If you also have "
                  "back pain, vomiting, or confusion, seek urgent care.",
    },
    ("sputum", "blood"): {
        "level": "critical",
        "urgency": "urgent",
        "code": "blood_in_sputum",
        "title": "Blood in phlegm",
        "message": "Coughing up blood should be assessed promptly.",
        "action": "Contact a healthcare provider today.",
    },
    ("keep_fluids", "no"): {
        "level": "critical",
        "urgency": "urgent",
        "code": "cannot_keep_fluids_down",
        "title": "Unable to keep fluids down",
        "message": "Being unable to drink leads to dehydration quickly and "
                   "often needs medical treatment.",
        "action": "Contact a healthcare provider today. If you are dizzy, "
                  "confused, or passing very little urine, seek urgent care.",
    },
    ("measured_temp", "very_high"): {
        "level": "critical",
        "urgency": "urgent",
        "code": "high_fever",
        "title": "High measured temperature",
        "message": "A high fever, particularly with other symptoms, should be "
                   "assessed rather than left alone.",
        "action": "Contact a healthcare provider today.",
    },
    ("rash_spread", "quickly"): {
        "level": "warning",
        "urgency": "urgent",
        "code": "rapidly_spreading_rash",
        "title": "Rapidly spreading rash",
        "message": "A rash that spreads quickly, especially with fever or "
                   "facial swelling, should be assessed urgently.",
        "action": "Contact a healthcare provider today. If you also have "
                  "facial swelling or trouble breathing, call emergency "
                  "services.",
    },
}


def _dedupe(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Drop repeated flags (e.g. chest_pain raised twice by different routes)."""
    seen = set()
    unique: List[Dict[str, Any]] = []
    for alert in alerts:
        code = alert.get("code") or alert.get("title")
        if code in seen:
            continue
        seen.add(code)
        unique.append(alert)
    return unique


def screen_symptom_keys(symptom_keys: Sequence[str]) -> List[Dict[str, Any]]:
    """Map reported model symptoms onto emergency / urgent flags."""
    alerts: List[Dict[str, Any]] = []
    reported = set(symptom_keys)

    for key, flag in _EMERGENCY_SYMPTOM_FLAGS.items():
        if key in reported:
            alerts.append({
                "level": "emergency",
                "urgency": "emergency",
                "code": flag["code"],
                "title": flag["title"],
                "message": flag["message"],
                "action_required": flag["action"],
                "source": "reported_symptom",
            })

    for key, flag in _URGENT_SYMPTOM_FLAGS.items():
        if key in reported:
            alerts.append({
                "level": "critical",
                "urgency": "urgent",
                "code": flag["code"],
                "title": flag["title"],
                "message": flag["message"],
                "action_required": flag["action"],
                "source": "reported_symptom",
            })

    return _dedupe(alerts)


def screen_free_text(text: str) -> List[Dict[str, Any]]:
    """Run the existing keyword safety engine over whatever the user typed."""
    if not text or not text.strip():
        return []
    engine = get_safety_engine()
    alerts: List[Dict[str, Any]] = []
    for alert in engine.check_emergency_symptoms(text) + engine.check_red_flags(text):
        details = alert.details or {}
        alerts.append({
            "level": alert.level.value,
            "urgency": alert.urgency,
            "code": details.get("symptom") or alert.category.value,
            "title": alert.title,
            "message": alert.message,
            "action_required": alert.action_required,
            "source": "free_text",
        })
    return _dedupe(alerts)


def screen_answers(answers: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Raise urgency from the follow-up answers alone."""
    if not answers:
        return []
    alerts: List[Dict[str, Any]] = []

    severity = str(answers.get("severity") or "").lower()
    if severity in _SEVERE_ANSWER_IDS:
        alerts.append({
            "level": "critical",
            "urgency": "urgent",
            "code": "reported_severe",
            "title": "You rated your symptoms as severe",
            "message": "Severe symptoms should be assessed by a healthcare "
                       "professional rather than managed from general advice.",
            "action_required": "Contact a healthcare provider today. If "
                               "symptoms are rapidly worsening, seek urgent "
                               "care.",
            "source": "followup_answer",
        })

    trajectory = str(answers.get("trajectory") or "").lower()
    if trajectory in _WORSENING_ANSWER_IDS:
        alerts.append({
            "level": "warning",
            "urgency": "urgent",
            "code": "worsening",
            "title": "Symptoms are getting worse",
            "message": "Worsening symptoms are a reason to be seen sooner "
                       "rather than later.",
            "action_required": "Arrange a medical review, and seek urgent care "
                               "if they continue to decline.",
            "source": "followup_answer",
        })

    # Symptom-specific follow-up answers (only asked when relevant).
    for (answer_key, option_id), flag in _ANSWER_FLAGS.items():
        if str(answers.get(answer_key) or "").lower() != option_id:
            continue
        alerts.append({
            "level": flag["level"],
            "urgency": flag["urgency"],
            "code": flag["code"],
            "title": flag["title"],
            "message": flag["message"],
            "action_required": flag["action"],
            "source": "followup_answer",
        })

    return _dedupe(alerts)


def screen(symptom_keys: Sequence[str] = (),
           free_text: str = "",
           answers: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Consolidated screen used by the assessment service."""
    alerts = _dedupe(
        screen_symptom_keys(symptom_keys)
        + screen_free_text(free_text)
        + screen_answers(answers)
    )

    levels = {alert["level"] for alert in alerts}
    if "emergency" in levels:
        decision = "emergency"
    elif "critical" in levels:
        decision = "urgent"
    elif "warning" in levels:
        decision = "elevated"
    else:
        decision = "routine"

    return {
        "decision": decision,
        "blocked": decision == "emergency",
        "alerts": alerts,
        "emergency_count": sum(1 for a in alerts if a["level"] == "emergency"),
        "urgent_count": sum(1 for a in alerts if a["level"] == "critical"),
    }


# Escalation copy used when the routine assessment is blocked.  Deliberately
# short: the person needs an instruction, not a wall of text.
EMERGENCY_ESCALATION = {
    "headline": "Please seek urgent medical care now",
    "message": (
        "Based on what you told us, some of your symptoms can be signs of a "
        "serious condition that needs to be assessed in person. We have not "
        "run a routine wellness assessment, because that would be the wrong "
        "thing to focus on right now."
    ),
    "actions": [
        "Call your local emergency number, or go to the nearest emergency "
        "department.",
        "If you can, ask someone to stay with you and drive you.",
        "Bring a list of your medicines and any known allergies.",
        "Do not wait to see whether the symptoms settle on their own.",
    ],
    "note": (
        "This guidance comes from symptom safety screening rules, not from a "
        "diagnosis. Only a clinician who can examine you can determine what is "
        "wrong."
    ),
}
