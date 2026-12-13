"""The symptom-recognition journey: questions, safety, prediction, guidance.

This is the core workflow of AyuCare AI and it deliberately keeps three
responsibilities separate:

* **Machine learning** decides which conditions are plausible
  (``backend.ml.predictor``).  It never writes prose and never claims
  certainty.
* **Safety screening** decides whether a routine assessment should happen at
  all (``backend.ml.safety_screen``).  It runs *before* prediction and can
  stop the flow outright.
* **The AI layer** only ever explains what those two produced.  It is called
  separately (see ``/api/symptom-assessments/<id>/explain``) and is never
  allowed to invent a condition, change a score, or turn a suggestion into a
  diagnosis.

Nothing in this module calls an LLM, so the whole flow works -- and is
testable -- when OpenRouter is unavailable.
"""

from __future__ import annotations

import threading
from typing import Any, Dict, List, Optional, Sequence

from backend.ml import safety_screen
from backend.ml.knowledge import (
    GENERAL_ESCALATION,
    MONITORING_ADVICE,
    get_knowledge,
)
from backend.ml.predictor import PredictionError, get_predictor

DISCLAIMER = (
    "This is general health information generated from a research model and "
    "reference datasets. It is not a diagnosis, not a prescription, and not a "
    "substitute for an examination by a qualified healthcare professional. "
    "Do not start, stop, or change any medicine based on what you read here."
)

AYURVEDIC_DISCLAIMER = (
    "Optional complementary information only. Ayurvedic herbs and routines "
    "have not been shown here to treat or cure any condition, and they can "
    "interact with prescription medicines. Discuss them with a doctor or "
    "qualified practitioner before use. Never stop a prescribed medicine."
)


# --------------------------------------------------------------------------- #
# Free text -> symptom keys
# --------------------------------------------------------------------------- #
_recognition_lock = threading.Lock()
_recognition_module: Optional[Any] = None
_recognition_failed = False


def _legacy_recognizer():
    """Lazily import the existing free-text recognizer from the root app.

    Importing the root module is relatively heavy (it loads datasets and the
    pickle), so it is only pulled in the first time somebody actually types a
    sentence.  If it cannot be imported -- wrong working directory, say -- we
    fall back to a simple label match rather than failing the whole request.
    """
    global _recognition_module, _recognition_failed
    if _recognition_failed:
        return None
    if _recognition_module is not None:
        return _recognition_module
    with _recognition_lock:
        if _recognition_module is not None or _recognition_failed:
            return _recognition_module
        try:
            from main import recognize_symptoms_api  # noqa: WPS433 (root app)
        except Exception:
            _recognition_failed = True
            return None
        _recognition_module = recognize_symptoms_api
        return _recognition_module


def recognize_free_text(text: str) -> Dict[str, Any]:
    """Turn a typed sentence into canonical symptom keys.

    Symptoms the person explicitly denies ("no fever") come back under
    ``negated`` and are never added to the feature vector -- reporting an
    absent symptom as present would invent health information.
    """
    empty = {"recognized": [], "negated": [], "unmatched": [],
             "symptom_keys": [], "negated_keys": [], "used_legacy": False}
    if not text or not text.strip():
        return empty

    recognizer = _legacy_recognizer()
    if recognizer is not None:
        try:
            raw = recognizer(text)
        except Exception:
            raw = None
        if raw is not None:
            predictor = get_predictor()
            keys: List[str] = []
            for entry in raw.get("recognized", []):
                key = predictor.resolve_symptom(entry.get("symptom", ""))
                if key and key not in keys:
                    keys.append(key)
            negated_keys: List[str] = []
            for entry in raw.get("negated", []):
                key = predictor.resolve_symptom(entry.get("symptom", ""))
                if key and key not in negated_keys:
                    negated_keys.append(key)
            return {
                "recognized": raw.get("recognized", []),
                "negated": raw.get("negated", []),
                "unmatched": raw.get("unmatched", []),
                "symptom_keys": keys,
                "negated_keys": negated_keys,
                "used_legacy": True,
            }

    # Fallback: match each whitespace-delimited phrase against the catalog.
    predictor = get_predictor()
    lowered = text.lower()
    keys = []
    for entry in predictor.catalog:
        label = entry["label"].lower().replace("-", " ")
        if label and label in lowered:
            if entry["key"] not in keys:
                keys.append(entry["key"])
    return {
        "recognized": [{"symptom": k, "matched_text": k, "match_type": "label"}
                       for k in keys],
        "negated": [],
        "unmatched": [],
        "symptom_keys": keys,
        "negated_keys": [],
        "used_legacy": False,
    }


# --------------------------------------------------------------------------- #
# Follow-up questions
# --------------------------------------------------------------------------- #
_DURATION_OPTIONS = [
    {"id": "today", "label": "Today"},
    {"id": "days_2_3", "label": "2-3 days"},
    {"id": "about_week", "label": "About a week"},
    {"id": "weeks_2_3", "label": "1-2 weeks"},
    {"id": "over_two_weeks", "label": "More than 2 weeks"},
    {"id": "months_on_off", "label": "Months, on and off"},
]

_SEVERITY_OPTIONS = [
    {"id": "mild", "label": "Mild", "hint": "Noticeable but I can carry on"},
    {"id": "moderate", "label": "Moderate", "hint": "It disrupts my day"},
    {"id": "severe", "label": "Severe", "hint": "I can't carry on as normal"},
]

_TRAJECTORY_OPTIONS = [
    {"id": "getting_better", "label": "Getting better"},
    {"id": "about_the_same", "label": "About the same"},
    {"id": "coming_and_going", "label": "Coming and going"},
    {"id": "getting_worse", "label": "Getting worse"},
]

_AGE_OPTIONS = [
    {"id": "under_18", "label": "Under 18"},
    {"id": "18_39", "label": "18-39"},
    {"id": "40_64", "label": "40-64"},
    {"id": "65_plus", "label": "65 or older"},
]

_HISTORY_OPTIONS = [
    {"id": "none", "label": "None of these"},
    {"id": "diabetes", "label": "Diabetes"},
    {"id": "heart_condition", "label": "Heart condition"},
    {"id": "hypertension", "label": "High blood pressure"},
    {"id": "asthma_lung", "label": "Asthma or lung condition"},
    {"id": "kidney_liver", "label": "Kidney or liver condition"},
    {"id": "immune_condition", "label": "Weakened immune system"},
    {"id": "pregnant", "label": "Pregnant or recently gave birth"},
]

_MEDICATION_OPTIONS = [
    {"id": "none", "label": "None"},
    {"id": "prescription", "label": "Prescription medicines"},
    {"id": "otc", "label": "Over-the-counter medicines"},
    {"id": "supplements", "label": "Herbal or ayurvedic supplements"},
]

_ALLERGY_OPTIONS = [
    {"id": "none", "label": "None known"},
    {"id": "medicines", "label": "Medicines"},
    {"id": "foods", "label": "Foods"},
    {"id": "other", "label": "Something else"},
]

# Symptom-specific questions, keyed by the category the symptom fell into.
_SYMPTOM_SPECIFIC = {
    "Fever & Infection": {
        "id": "measured_temp",
        "question": "Have you measured your temperature?",
        "options": [
            {"id": "no_fever", "label": "No fever"},
            {"id": "low_fever", "label": "Mild fever"},
            {"id": "38_39", "label": "38-39 °C (100-102 °F)"},
            {"id": "very_high", "label": "Over 39 °C (102 °F)"},
            {"id": "not_measured", "label": "Haven't measured"},
        ],
    },
    "Respiratory": {
        "id": "sputum",
        "question": "Is your cough producing anything?",
        "options": [
            {"id": "dry", "label": "Dry cough"},
            {"id": "clear", "label": "Clear or white phlegm"},
            {"id": "coloured", "label": "Coloured phlegm"},
            {"id": "blood", "label": "Blood in phlegm"},
        ],
    },
    "Digestive & Abdominal": {
        "id": "keep_fluids",
        "question": "Are you able to keep fluids down?",
        "options": [
            {"id": "yes", "label": "Yes, easily"},
            {"id": "some", "label": "Some, but not much"},
            {"id": "no", "label": "No - everything comes back up"},
        ],
    },
    "Skin & Hair": {
        "id": "rash_spread",
        "question": "Is the skin change spreading?",
        "options": [
            {"id": "no", "label": "No, staying put"},
            {"id": "slowly", "label": "Slowly"},
            {"id": "quickly", "label": "Quickly"},
            {"id": "not_sure", "label": "Not sure"},
        ],
    },
    "Neurological & Balance": {
        "id": "worst_headache",
        "question": "Is this the worst headache you have ever had?",
        "options": [
            {"id": "no", "label": "No"},
            {"id": "yes", "label": "Yes"},
            {"id": "not_sure", "label": "Not sure"},
        ],
    },
    "Urinary & Kidney": {
        "id": "urinary_blood",
        "question": "Have you noticed blood in your urine, or a fever with it?",
        "options": [
            {"id": "no", "label": "Neither"},
            {"id": "blood", "label": "Blood in urine"},
            {"id": "fever", "label": "Fever with it"},
            {"id": "blood_and_fever", "label": "Both"},
        ],
    },
}


def _categories_for(symptom_keys: Sequence[str]) -> List[str]:
    predictor = get_predictor()
    categories = []
    key_to_category = {entry["key"]: entry["category"] for entry in predictor.catalog}
    for key in symptom_keys:
        category = key_to_category.get(key)
        if category and category not in categories:
            categories.append(category)
    return categories


def build_followup_questions(symptom_keys: Sequence[str]) -> List[Dict[str, Any]]:
    """Question set depends on which symptoms were reported.

    Every question offers quick-select options so nobody has to type.  Free
    text stays available on each one via the notes field on submit.
    """
    questions: List[Dict[str, Any]] = [
        {
            "id": "duration",
            "group": "basics",
            "question": "How long have you had these symptoms?",
            "required": True,
            "type": "single",
            "options": _DURATION_OPTIONS,
        },
        {
            "id": "severity",
            "group": "basics",
            "question": "How severe are they right now?",
            "required": True,
            "type": "single",
            "options": _SEVERITY_OPTIONS,
        },
        {
            "id": "trajectory",
            "group": "basics",
            "question": "How are they changing over time?",
            "required": True,
            "type": "single",
            "options": _TRAJECTORY_OPTIONS,
        },
        {
            "id": "age_range",
            "group": "basics",
            "question": "Which age range are you in?",
            "required": False,
            "type": "single",
            "options": _AGE_OPTIONS,
        },
    ]

    for category in _categories_for(symptom_keys):
        template = _SYMPTOM_SPECIFIC.get(category)
        if template and not any(q["id"] == template["id"] for q in questions):
            questions.append({
                "id": template["id"],
                "group": "symptom_specific",
                "question": template["question"],
                "required": False,
                "type": "single",
                "options": template["options"],
                "because": category,
            })

    questions.extend([
        {
            "id": "medical_history",
            "group": "history",
            "question": "Do any of these apply to you?",
            "required": False,
            "type": "multi",
            "options": _HISTORY_OPTIONS,
            "help": "This changes what the same symptoms can mean. "
                    "'None of these' is a perfectly good answer.",
        },
        {
            "id": "medications",
            "group": "history",
            "question": "Are you taking anything regularly?",
            "required": False,
            "type": "multi",
            "options": _MEDICATION_OPTIONS,
            "help": "Some medicines cause the symptoms you are describing.",
        },
        {
            "id": "allergies",
            "group": "history",
            "question": "Do you have any allergies?",
            "required": False,
            "type": "multi",
            "options": _ALLERGY_OPTIONS,
            "help": "This only affects the safety of suggestions we make.",
        },
    ])
    return questions


# --------------------------------------------------------------------------- #
# Condition cards
# --------------------------------------------------------------------------- #
def _severity_considerations(safety: Dict[str, Any],
                             answers: Dict[str, Any]) -> Dict[str, Any]:
    severity = str(answers.get("severity") or "").lower()
    trajectory = str(answers.get("trajectory") or "").lower()
    duration = str(answers.get("duration") or "").lower()

    if severity == "severe":
        headline = "Severe symptoms warrant in-person assessment"
    elif severity == "moderate":
        headline = ("Moderate symptoms: monitor closely and arrange a review "
                    "if they persist")
    elif severity == "mild":
        headline = "Mild symptoms: home monitoring is usually reasonable first"
    else:
        headline = "Severity was not reported, so treat this as ungraded"

    if trajectory in ("getting_worse", "much_worse"):
        trend = "You said symptoms are getting worse, which shortens the time "
        trend += "you should wait before being seen."
    elif trajectory == "getting_better":
        trend = "You said symptoms are improving, which is reassuring but does "
        trend += "not rule anything out."
    else:
        trend = "Keep re-checking: unchanged or recurring symptoms that last "
        trend += "more than a couple of weeks should be assessed."

    if duration in ("over_two_weeks", "months_on_off"):
        duration_note = "Symptoms have been present for more than two weeks, " \
                        "which on its own is a reason to be evaluated."
    else:
        duration_note = "Symptoms started recently, so a short period of " \
                        "watchful waiting may be reasonable if they are mild."

    return {
        "headline": headline,
        "trend": trend,
        "duration_note": duration_note,
        "reported_severity": severity or None,
        "reported_trajectory": trajectory or None,
        "reported_duration": duration or None,
        "requires_immediate_attention": safety.get("decision") in
                                        ("emergency", "urgent"),
    }


def _next_steps_for(knowledge_payload: Dict[str, Any],
                    safety: Dict[str, Any]) -> List[str]:
    steps: List[str] = []
    for item in knowledge_payload.get("precautions", []):
        cleaned = str(item).strip()
        if cleaned:
            steps.append(cleaned[:1].upper() + cleaned[1:])
    if not steps:
        steps.append("Rest, drink fluids, and keep track of how symptoms change.")
    steps.append("Re-check your symptoms in 24-48 hours and note whether they "
                 "are improving.")
    if safety.get("decision") in ("emergency", "urgent"):
        steps.insert(0, "Arrange to be seen by a healthcare professional "
                        "promptly, rather than waiting for this to settle.")
    return steps[:6]


def _when_to_consult(safety: Dict[str, Any], answers: Dict[str, Any]) -> Dict[str, Any]:
    decision = safety.get("decision", "routine")
    severity = str(answers.get("severity") or "").lower()
    trajectory = str(answers.get("trajectory") or "").lower()
    duration = str(answers.get("duration") or "").lower()

    if decision == "emergency":
        return {
            "urgency": "emergency",
            "timeframe": "Now",
            "reason": "Safety screening flagged symptoms that can indicate a "
                      "serious condition.",
        }
    if decision == "urgent" or severity == "severe":
        return {
            "urgency": "urgent",
            "timeframe": "Today",
            "reason": "Either your symptoms are severe or screening raised "
                      "something that should be assessed without delay.",
        }
    if trajectory in ("getting_worse", "much_worse"):
        return {
            "urgency": "soon",
            "timeframe": "Within 1-2 days",
            "reason": "Symptoms are worsening rather than settling.",
        }
    if duration in ("over_two_weeks", "months_on_off"):
        return {
            "urgency": "soon",
            "timeframe": "Within 1-2 weeks",
            "reason": "Symptoms have lasted more than two weeks without "
                      "resolving.",
        }
    return {
        "urgency": "routine",
        "timeframe": "If not improving within 1-2 weeks, or sooner if "
                     "anything worsens",
        "reason": "Mild, recent, non-worsening symptoms are usually reasonable "
                  "to monitor first.",
    }


def build_condition_cards(prediction: Dict[str, Any],
                          answers: Dict[str, Any],
                          safety: Dict[str, Any]) -> List[Dict[str, Any]]:
    """One card per candidate condition, sized for a scan not a wall of text."""
    predictor = get_predictor()
    knowledge = get_knowledge()
    consultation = _when_to_consult(safety, answers)
    severity = _severity_considerations(safety, answers)
    # When the predictor declined to rank, these are conditions *consistent
    # with* the report, not a ranked result -- the wording must say so.
    sufficient = prediction.get("prediction_status") == "ok"

    cards = []
    for candidate in prediction["candidates"]:
        condition = candidate["condition"]
        payload = knowledge.condition_payload(condition)
        typical = predictor.typical_symptoms(condition)
        typical_labels = [predictor.symptom_label(k) for k in typical]
        supporting = candidate["supporting_labels"]
        unexplained = candidate.get("not_matching_labels") or []

        if supporting and sufficient:
            why = (
                f"The model matched {len(supporting)} of your symptoms with "
                f"the pattern typically recorded for {condition}: "
                + ", ".join(supporting) + "."
            )
        elif supporting:
            why = (
                f"{condition} is consistent with your symptoms because the "
                f"training data records it with: "
                + ", ".join(supporting)
                + ". It could not be separated from the other possibilities, "
                  "so it is not being presented as a ranked result."
            )
        else:
            why = (
                f"None of your reported symptoms appear in the typical "
                f"{condition} pattern, so this is a weaker suggestion."
            )
        if unexplained:
            why += (
                " Symptoms that do not fit this condition: "
                + ", ".join(unexplained) + "."
            )

        missing_note = (
            f"{candidate['missing_count']} symptom(s) commonly seen with this "
            "condition were not reported, so the picture is incomplete."
            if candidate["missing_count"] else
            "No typical symptoms of this condition are missing from what you "
            "reported."
        )

        cards.append({
            "rank": candidate["rank"],
            "condition": condition,
            "is_top_candidate": candidate["is_top_candidate"],
            "is_ranked": sufficient,
            "support": candidate.get("support"),
            "support_fraction": candidate.get("support_fraction"),
            "description": payload["description"],
            "common_symptoms": typical_labels,
            "why_considered": why,
            "supporting_symptoms": supporting,
            "not_matching_symptoms": candidate["not_matching_labels"],
            "missing_symptoms": candidate["missing_labels"],
            "missing_note": missing_note,
            "coverage": candidate["coverage"],
            "severity_considerations": severity,
            "next_steps": _next_steps_for(payload, safety),
            "when_to_consult": consultation,
            "reference_data_available": payload["has_reference_data"],
            "source_files": payload.get("source_files", []),
            # Row-level provenance: the exact page this card's wording was
            # taken from, its licence, and the publisher's own last-reviewed
            # date.  Empty for a condition with no reference row (Drug
            # Reaction), which is what distinguishes "no text" from "text
            # with no citation".
            "source": payload.get("source", {}),
        })
    return cards


# --------------------------------------------------------------------------- #
# Personalized care guidance
# --------------------------------------------------------------------------- #
def _unavailable_sections(reason: str) -> Dict[str, Any]:
    """The five sections in their honest empty state."""
    return {
        key: {"available": False, "items": [], "source": {}, "note": reason}
        for key in ("precautions", "diet", "ayurvedic", "medications",
                    "lifestyle")
    }


def build_care_guidance(prediction: Dict[str, Any],
                        answers: Dict[str, Any],
                        safety: Dict[str, Any]) -> Dict[str, Any]:
    """The separate guidance section shown after the condition cards.

    The five condition-specific sections (``precautions``, ``diet``,
    ``ayurvedic``, ``medications``, ``lifestyle``) come from
    ``datasets/reference/guidance.json`` as ``{available, items, source,
    note}`` objects so the page can show the source -- or say plainly that
    no open-licensed source covers the condition.  Nothing here is a
    prescription: the medicine section quotes what a source page says and
    carries ``never_a_prescription`` wording.
    """
    predictor = get_predictor()
    knowledge = get_knowledge()
    consultation = _when_to_consult(safety, answers)
    sufficient = prediction.get("prediction_status") == "ok"
    candidates = prediction.get("candidates") or []

    # The predictor may have declined to rank, or found nothing consistent
    # at all.  Guidance must stay useful and condition-agnostic in both
    # cases rather than pretending to be about a chosen condition.
    if candidates:
        condition = candidates[0]["condition"]
        payload = knowledge.condition_payload(condition)
        sections = knowledge.guidance_sections(condition)
    else:
        condition = None
        payload = {"description": "", "lifestyle": [], "diet": [],
                   "ayurvedic": [], "precautions": [],
                   "has_reference_data": False}
        sections = _unavailable_sections(
            "No condition was matched to the symptoms you reported, so no "
            "condition-specific guidance can be shown. The general advice "
            "in this block still applies.")

    general = []
    if payload["description"]:
        general.append(payload["description"])
    if condition and sufficient:
        general.append(
            f"{condition} is one of {len(candidates)} possibilities the model "
            "considered for the symptoms you reported. It is a possibility "
            "to discuss with a clinician, not a conclusion."
        )
    elif condition:
        general.append(
            f"{condition} is consistent with what you reported, but the "
            "training data could not separate it from the other "
            "possibilities, so it is not being presented as a result. It is "
            "one thing worth discussing with a clinician, not a conclusion."
        )
    else:
        general.append(
            "Your symptoms could not be matched to any condition in the "
            "training data, so this guidance is general rather than "
            "condition-specific. The safety advice below still applies."
        )

    sleep_activity = [
        "Prioritise sleep -- aim for a regular bed and wake time.",
        "Rest while symptoms are active; skip strenuous exercise for now.",
        "Gentle movement such as short walks is fine if it does not worsen "
        "symptoms.",
        "Return to normal activity gradually once symptoms have settled.",
    ]

    evaluation = {
        "recommended": consultation["urgency"] in ("emergency", "urgent", "soon"),
        "timeframe": consultation["timeframe"],
        "reason": consultation["reason"],
    }

    urgent_triggers = list(GENERAL_ESCALATION)
    if safety.get("alerts"):
        for alert in safety["alerts"]:
            if alert.get("action_required"):
                urgent_triggers.insert(0, f"{alert['title']}: "
                                          f"{alert['action_required']}")
    urgent_triggers = list(dict.fromkeys(urgent_triggers))[:7]

    precautions = dict(sections["precautions"])
    lifestyle = dict(sections["lifestyle"])
    diet = dict(sections["diet"])
    medications = dict(sections["medications"])
    ayurvedic = dict(sections["ayurvedic"])
    # The disclaimer is safety wording, not source text: it is attached
    # whenever the section is shown so a reader never meets herb names
    # without the warning that goes with them.
    ayurvedic["disclaimer"] = AYURVEDIC_DISCLAIMER

    return {
        "condition": condition,
        "general_information": general[:4],
        "precautions": precautions,
        "lifestyle": lifestyle,
        "diet": diet,
        "sleep_and_activity": sleep_activity,
        "monitoring": list(MONITORING_ADVICE)[:5],
        "medical_evaluation": evaluation,
        "urgent_care_triggers": urgent_triggers,
        "ayurvedic": ayurvedic,
        "medications": medications,
        "note": (
            "This guidance is generated from reference datasets plus your "
            "answers. It does not come from a clinician and does not replace "
            "one."
        ),
    }


# --------------------------------------------------------------------------- #
# Full run
# --------------------------------------------------------------------------- #
def run_assessment(symptoms: Sequence[str] = (),
                   free_text: str = "",
                   answers: Optional[Dict[str, Any]] = None,
                   notes: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Screen, predict, and build the result payload.

    Never raises for "the model is unsure" or "safety tripped" -- both are
    ordinary outcomes represented in the payload.  Raises ``PredictionError``
    only when there is genuinely nothing to predict from.
    """
    predictor = get_predictor()
    answers = answers or {}
    notes = notes or {}

    # 1. Resolve whatever the user gave us into canonical symptom keys.
    recognition = recognize_free_text(free_text) if free_text else {
        "recognized": [], "negated": [], "unmatched": [],
        "symptom_keys": [], "negated_keys": [], "used_legacy": False,
    }
    selected = [k for k in symptoms if k]
    merged = list(dict.fromkeys([*selected, *recognition["symptom_keys"]]))
    # Explicitly denied symptoms are never added to the vector.
    denied = set(recognition["negated_keys"])
    merged = [k for k in merged if k not in denied]

    known = [k for k in merged if k in set(predictor.feature_names)]
    unknown = [k for k in merged if k not in set(predictor.feature_names)]

    # 2. Safety screening -- before any wellness content is produced.
    safety = safety_screen.screen(
        symptom_keys=known,
        free_text=free_text or "",
        answers=answers,
    )

    questions = build_followup_questions(known)

    base = {
        "safety": safety,
        "questions": questions,
        "answers": answers,
        "notes": notes,
        "reported_symptoms": known,
        "reported_labels": [predictor.symptom_label(k) for k in known],
        "unknown_symptoms": unknown,
        "negated_symptoms": [predictor.symptom_label(k)
                             for k in recognition["negated_keys"]],
        "unmatched_text": recognition.get("unmatched", []),
        "free_text_used": bool(free_text),
        "disclaimer": DISCLAIMER,
        # Provenance for the text shown on this page, with review dates.
        "sources": get_knowledge().sources(),
    }

    # 3. Emergency => stop.  No wellness plan, no ranked conditions.
    if safety["blocked"]:
        base.update({
            "status": "escalated",
            "prediction": None,
            "condition_cards": [],
            "guidance": None,
            "insufficiency": None,
            "escalation": safety_screen.EMERGENCY_ESCALATION,
        })
        return base

    # 4. Run the model.
    if not known:
        raise PredictionError(
            "We could not match what you described to a symptom the model "
            "knows. Try picking from the symptom list, or describe it "
            "differently."
        )

    prediction = predictor.predict(known)

    # 5. Build the readable result.  "insufficient_information" is a real,
    #    deliberate outcome: we declined to rank rather than invent a top
    #    condition.  It still carries cards (as *consistent* conditions),
    #    guidance and the safety verdict.
    sufficient = prediction.get("prediction_status") == "ok"
    base.update({
        "status": "completed" if sufficient else "insufficient_information",
        "prediction": prediction,
        "condition_cards": build_condition_cards(prediction, answers, safety),
        "guidance": build_care_guidance(prediction, answers, safety),
        "insufficiency": prediction.get("insufficiency"),
        "escalation": None,
    })
    return base


def build_summary(result: Dict[str, Any]) -> Dict[str, Any]:
    """Compact row for history lists -- no need to ship the whole payload."""
    prediction = result.get("prediction") or {}
    cards = result.get("condition_cards") or []
    sufficient = result.get("status") == "completed"
    return {
        "status": result.get("status"),
        "symptom_count": len(result.get("reported_symptoms") or []),
        "reported_labels": result.get("reported_labels") or [],
        # Only a genuinely ranked result may be shown as "the top condition";
        # otherwise history would quietly turn an abstention into a finding.
        "top_condition": cards[0]["condition"] if (cards and sufficient) else None,
        "candidates": [c["condition"] for c in cards],
        "safety_decision": (result.get("safety") or {}).get("decision"),
        "information_level": (prediction.get("uncertainty") or {}).get(
            "information_level"),
        "insufficiency_reason": (
            (result.get("insufficiency") or {}).get("reason")
        ),
    }
