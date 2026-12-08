"""Guided Prakriti/Vikriti assessment: question bank, scoring and plans.

This module is the single source of truth for

* the questionnaire (``PRAKRITI_QUESTIONS`` / ``VIKRITI_QUESTIONS``),
* the *deterministic* scoring rules (``score_assessment``),
* the rule-based personal wellness plan (``generate_plan``).

Nothing in here calls an LLM.  The AI may *explain* a result in chat, but it
can never change a score, because the numbers come from this file only.

Scoring framework (documented on purpose -- see ``METHODOLOGY``)
---------------------------------------------------------------
Prakriti (lifelong constitution)
    Every option carries explicit ``weights`` that always sum to 3 points
    spread across Vata/Pitta/Kapha, e.g. ``{"vata": 3, "pitta": 0, "kapha": 0}``
    for a strongly Vata trait and ``{"vata": 1, "pitta": 1, "kapha": 1}`` for a
    balanced/mixed trait.  Answered questions only, so skipping never silently
    inflates a dosha.  Raw points are converted to percentages that always sum
    to exactly 100 (largest-remainder rounding).

Vikriti (current state, last few weeks)
    A "Yes" adds its ``severity`` weight (mild 1 / moderate 2 / severe 3) to the
    dosha that question belongs to; a "No" adds nothing but still counts towards
    completeness.  If every answer is "No" the result is reported as "no
    imbalance detected" instead of a fake 33/33/34 split.

Sufficiency
    ``sufficient`` is True only when enough of the *essential* questions were
    answered (75% of Prakriti, 60% of Vikriti).  Below that the result is
    flagged ``preliminary`` and the unanswered questions are returned so the UI
    can show "areas needing more info" instead of a confident answer.

Limitations (surfaced verbatim to the user)
    These are traditional self-reported wellness estimates, not a clinical
    diagnosis, not a validated medical instrument, and not a disease prediction.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

DOSHAS = ("vata", "pitta", "kapha")

SEVERITY_WEIGHTS = {"mild": 1, "moderate": 2, "severe": 3}

#: Percentage of *essential* questions that must be answered for a result to
#: be reported as confident rather than preliminary.
PRAKRITI_MIN_COMPLETION = 0.75
VIKRITI_MIN_COMPLETION = 0.60

#: Gap (percentage points) between the top two doshas below which the
#: constitution is described as balanced/dual instead of clearly dominant.
BALANCED_MARGIN = 10

DISCLAIMER = (
    "These scores are traditional Ayurvedic wellness estimates built from your "
    "own answers. They are not a clinical diagnosis, not a validated medical "
    "test, and never rule a disease in or out. See a qualified clinician for "
    "medical symptoms."
)

METHODOLOGY = {
    "prakriti": (
        "Each answer contributes points that are fixed by the option you chose "
        "(a trait always scores 3 points, split across the three doshas). "
        "Percentages are the share of all points you earned, rounded so they "
        "always total 100%."
    ),
    "vikriti": (
        "Every 'Yes' adds the question's severity weight (mild 1, moderate 2, "
        "severe 3) to that symptom's dosha. 'No' adds nothing but still counts "
        "toward how complete your answers are."
    ),
    "confidence": (
        "Confidence combines how much of the questionnaire you answered with "
        "how clearly one dosha leads the others. Low confidence means: answer "
        "more questions rather than trust the ranking."
    ),
    "sufficiency": (
        f"A result is only called final when {int(PRAKRITI_MIN_COMPLETION * 100)}% "
        f"of Prakriti and {int(VIKRITI_MIN_COMPLETION * 100)}% of Vikriti questions "
        "are answered. Otherwise it is marked preliminary."
    ),
    "limitations": (
        "Self-reported, traditional framework only. It is not clinically "
        "validated, does not diagnose or predict disease, and the AI can "
        "explain these numbers but never change them."
    ),
}


# ---------------------------------------------------------------------------
# Question bank
# ---------------------------------------------------------------------------
def _p(
    qid: int,
    domain: str,
    question: str,
    purpose: str,
    vata: str,
    pitta: str,
    kapha: str,
    *,
    essential: bool = True,
) -> Dict[str, Any]:
    """Build one Prakriti question with a domain-appropriate 4-option set."""
    return {
        "id": qid,
        "phase": "prakriti",
        "domain": domain,
        "question": question,
        "purpose": purpose,
        "essential": essential,
        "essential_for_completion": essential,
        "options": [
            {"id": "a", "text": vata, "dosha": "vata",
             "weights": {"vata": 3, "pitta": 0, "kapha": 0}},
            {"id": "b", "text": pitta, "dosha": "pitta",
             "weights": {"vata": 0, "pitta": 3, "kapha": 0}},
            {"id": "c", "text": kapha, "dosha": "kapha",
             "weights": {"vata": 0, "pitta": 0, "kapha": 3}},
            {"id": "d", "text": "A mix of these — none of them fully describes me",
             "dosha": "balanced",
             "weights": {"vata": 1, "pitta": 1, "kapha": 1}},
        ],
    }


PRAKRITI_QUESTIONS: List[Dict[str, Any]] = [
    _p(
        1, "frame", "How would you describe your body frame and build?",
        "Lifelong body structure is one of the classic signs of constitution.",
        "Thin, light build with prominent joints; I gain weight slowly",
        "Medium, athletic build with noticeable muscle definition",
        "Solid, broad, sturdy build; I gain weight easily",
    ),
    _p(
        2, "skin", "How would you describe your skin?",
        "Skin quality is set early in life and is a primary constitution marker.",
        "Dry, cool, thin skin that can crack, flake or feel rough",
        "Warm, sensitive skin that reddens, tans or breaks out easily",
        "Thick, smooth, oily, cool skin that rarely gets irritated",
    ),
    _p(
        3, "hair", "How would you describe your hair?",
        "Hair texture and how it changes with age reflect your base dosha.",
        "Dry, fine or brittle, dark and often curly or frizzy; may thin early",
        "Mostly straight and soft, with early greying or thinning",
        "Thick, lustrous, wavy; greys and falls out later than most",
    ),
    _p(
        4, "temperature", "How do you react to heat and cold?",
        "Temperature preference is one of the most reliable constitution clues.",
        "I feel cold easily and dislike wind, cold and dry weather",
        "I overheat easily and actively seek cool places and cool drinks",
        "I handle cold well but feel sluggish in heat or damp weather",
    ),
    _p(
        5, "appetite", "How would you describe your appetite and digestion?",
        "Agni (digestive fire) pattern is central to the traditional assessment.",
        "Appetite varies a lot — strong one day, easily lost the next",
        "Strong, sharp hunger; I get irritable if a meal is late",
        "Steady, slow appetite; I can skip a meal without much discomfort",
    ),
    _p(
        6, "bowel", "What are your usual bowel habits?",
        "Bowel pattern (koshtha) is a standard part of the constitution exam.",
        "Tendency toward constipation, dry or hard stools, gas and bloating",
        "Regular but loose or urgent stools, with a tendency toward acidity",
        "Slow but regular and well-formed stools; mucus or heaviness possible",
    ),
    _p(
        7, "energy", "How does your energy move through the day?",
        "Energy rhythm distinguishes the mobile, fiery and steady types.",
        "Short bursts of energy that fade quickly; I tire and recharge fast",
        "Strong, driving energy; I push through until the task is done",
        "Slow to build but long-lasting and steady once I get going",
    ),
    _p(
        8, "activity", "How would you describe your natural activity level?",
        "How you move when nobody is prompting you is a lifelong tendency.",
        "Restless and fast-moving; I fidget, start many things, finish few",
        "Moderate to intense; I enjoy challenge, competition and pushing limits",
        "Calm, deliberate, economical movement; I prefer a steady routine",
    ),
    _p(
        9, "sleep", "What is your natural sleep pattern?",
        "Sleep depth and ease of falling asleep are classic constitution signs.",
        "Light, interrupted sleep; I wake easily and may struggle to drift off",
        "Moderate, efficient sleep; I wake feeling refreshed",
        "Deep, long, hard-to-wake sleep; I love sleeping in",
    ),
    _p(
        10, "stress", "How do you typically respond to stress?",
        "The mind's stress response is treated as part of constitution in Ayurveda.",
        "I worry, overthink, feel restless or mentally scattered",
        "I get irritable, critical, impatient or sharp with people",
        "I withdraw, eat or sleep more, and avoid conflict",
    ),
    _p(
        11, "emotions", "How would you describe your emotional nature?",
        "Emotional tempo is part of the traditional prakriti evaluation.",
        "Feelings arrive and pass quickly; enthusiastic one moment, anxious the next",
        "Feelings are strong and focused; passionate, driven, easily annoyed",
        "Feelings are calm and lasting; slow to anger and slow to let go",
    ),
    _p(
        12, "memory", "How do you learn and remember things?",
        "Mental tendencies round out the lifelong constitution picture.",
        "I learn quickly but also forget quickly; my mind jumps between topics",
        "Sharp, precise memory; I notice details and remember slights",
        "Slower to pick things up but I remember them for years",
    ),
]

_VIKRITI_RAW = [
    # (id, dosha, severity, question, purpose, essential)
    (1, "vata", "mild", "Do you experience dryness in skin, hair, lips, or throat?",
     "Dryness is a classic early sign of a Vata increase.", True),
    (2, "vata", "moderate", "Do you have constipation, gas, or bloating frequently?",
     "Digestive irregularity tracks current Vata.", True),
    (3, "vata", "mild", "Do you feel cold easily, especially in hands and feet?",
     "Cold intolerance points to increased Vata now.", False),
    (4, "vata", "moderate", "Do you have joint pain, cracking joints, or stiffness?",
     "Vata governs joints and movement.", True),
    (5, "vata", "moderate", "Do you experience anxiety, worry, or racing thoughts?",
     "Mental restlessness is a current Vata marker.", True),
    (6, "vata", "moderate", "Is your sleep light, interrupted, or difficult to fall asleep?",
     "Sleep disturbance is one of the clearest Vata signals.", True),
    (7, "vata", "moderate", "Do you have irregular appetite or digestion?",
     "Irregular hunger reflects an aggravated Vata.", True),
    (8, "vata", "moderate", "Do you experience tremors, twitches, or restlessness?",
     "Involuntary movement is a stronger Vata sign.", True),
    (9, "vata", "mild", "Is your weight low or do you have difficulty gaining weight?",
     "Recent weight change helps separate constitution from current state.", False),
    (10, "vata", "mild", "Do you feel worse in cold, dry, windy weather?",
     "Weather sensitivity shows what is aggravating you right now.", True),
    (11, "pitta", "moderate", "Do you experience burning sensations (skin, eyes, throat, stomach)?",
     "Burning is the hallmark of increased Pitta.", True),
    (12, "pitta", "moderate", "Do you have acidity, heartburn, or acid reflux?",
     "Acid reflux is a common current Pitta expression.", True),
    (13, "pitta", "mild", "Do you feel excessive heat in the body?",
     "Internal heat tracks Pitta severity.", False),
    (14, "pitta", "moderate", "Are you prone to skin rashes, acne, or inflammation?",
     "Inflammatory skin changes indicate Pitta in the blood/tissue.", True),
    (15, "pitta", "moderate", "Do you get irritable, angry, or impatient easily?",
     "Irritability is the emotional face of a Pitta increase.", True),
    (16, "pitta", "moderate", "Do you have loose stools or tendency toward diarrhea?",
     "Loose stools reflect heat in the digestive tract.", True),
    (17, "pitta", "mild", "Do you sweat excessively or have strong body odor?",
     "Sweat and odor are Pitta-linked elimination signs.", False),
    (18, "pitta", "mild", "Are you sensitive to bright light or hot weather?",
     "Light and heat sensitivity show current Pitta load.", True),
    (19, "pitta", "mild", "Do you experience excessive thirst or hunger?",
     "Excessive thirst and hunger signal a strong digestive fire.", True),
    (20, "pitta", "severe", "Do you have yellowish discoloration (skin, eyes, urine)?",
     "Yellow discoloration can need medical attention, so we always ask.", True),
    (21, "kapha", "moderate", "Do you feel heaviness, lethargy, or lack of motivation?",
     "Heaviness and low drive are primary Kapha signs.", True),
    (22, "kapha", "moderate", "Do you have congestion, excess mucus, or sinus issues?",
     "Mucus and congestion reflect increased Kapha.", True),
    (23, "kapha", "moderate", "Do you gain weight easily or have difficulty losing weight?",
     "Weight change separates current Kapha from your baseline.", True),
    (24, "kapha", "mild", "Is your digestion slow with feeling of fullness after meals?",
     "Slow, heavy digestion is a Kapha pattern.", True),
    (25, "kapha", "mild", "Do you have excessive sleep or difficulty waking up?",
     "Oversleeping and slow mornings point to Kapha.", True),
    (26, "kapha", "mild", "Do you have oily skin and hair?",
     "Oiliness is a Kapha quality that can shift with season and stress.", False),
    (27, "kapha", "mild", "Do you feel attached, possessive, or resistant to change?",
     "Resistance to change is the Kapha mind's signature.", False),
    (28, "kapha", "moderate", "Do you have nausea or excess salivation?",
     "Mucus-type digestive signs track Kapha.", True),
    (29, "kapha", "mild", "Do you feel worse in cold, damp, cloudy weather?",
     "Damp-weather sensitivity shows what is aggravating you now.", True),
    (30, "kapha", "mild", "Do you have white coating on tongue in the morning?",
     "Tongue coating is a traditional Kapha and ama (digestive residue) sign.", False),
]

VIKRITI_QUESTIONS: List[Dict[str, Any]] = [
    {
        # Ids are globally unique across both phases (Prakriti uses 1-12) so the
        # flat answers map {"1": "a", "101": "yes"} can never collide.
        "id": 100 + qid,
        "phase": "vikriti",
        "dosha": dosha,
        "category": dosha,          # kept for backward compatibility
        "domain": dosha,
        "severity": severity,
        "question": question,
        "purpose": purpose,
        "essential": essential,
        "essential_for_completion": essential,
        "options": [
            {"id": "yes", "text": "Yes, this applies to me lately", "value": True},
            {"id": "no", "text": "No, not lately", "value": False},
        ],
    }
    for (qid, dosha, severity, question, purpose, essential) in _VIKRITI_RAW
]

QUESTION_COUNTS = {
    "prakriti": len(PRAKRITI_QUESTIONS),
    "vikriti": len(VIKRITI_QUESTIONS),
    "essential_prakriti": sum(1 for q in PRAKRITI_QUESTIONS if q["essential"]),
    "essential_vikriti": sum(1 for q in VIKRITI_QUESTIONS if q["essential"]),
    "total": len(PRAKRITI_QUESTIONS) + len(VIKRITI_QUESTIONS),
}


def get_question_bank() -> Dict[str, Any]:
    """Full questionnaire plus the completion rules shown on the welcome screen."""
    return {
        "prakriti": PRAKRITI_QUESTIONS,
        "vikriti": VIKRITI_QUESTIONS,
        "counts": QUESTION_COUNTS,
        "completion_criteria": {
            "total_questions": QUESTION_COUNTS["total"],
            "required_questions": (
                QUESTION_COUNTS["essential_prakriti"]
                + QUESTION_COUNTS["essential_vikriti"]
            ),
            "prakriti_questions": QUESTION_COUNTS["prakriti"],
            "vikriti_questions": QUESTION_COUNTS["vikriti"],
            "skippable_questions": (
                QUESTION_COUNTS["total"]
                - QUESTION_COUNTS["essential_prakriti"]
                - QUESTION_COUNTS["essential_vikriti"]
            ),
            "rule": (
                "Answer every required question. A few non-essential questions "
                "can be skipped, and you can go back to change any answer at "
                "any time."
            ),
            "min_prakriti_pct": int(PRAKRITI_MIN_COMPLETION * 100),
            "min_vikriti_pct": int(VIKRITI_MIN_COMPLETION * 100),
        },
        "methodology": METHODOLOGY,
        "disclaimer": DISCLAIMER,
    }


# ---------------------------------------------------------------------------
# Scoring helpers
# ---------------------------------------------------------------------------
def normalize_percentages(points: Dict[str, float]) -> Dict[str, int]:
    """Turn raw points into integers that sum to exactly 100.

    Largest-remainder rounding, so Vata/Pitta/Kapha proportions are always
    internally consistent (independent ``round()`` calls can produce 99 or 101).
    """
    total = sum(points.get(d, 0) for d in DOSHAS)
    if total <= 0:
        return {d: 0 for d in DOSHAS}
    raw = {d: points.get(d, 0) / total * 100 for d in DOSHAS}
    out = {d: int(math.floor(raw[d])) for d in DOSHAS}
    remainder = 100 - sum(out.values())
    order = sorted(DOSHAS, key=lambda d: raw[d] - out[d], reverse=True)
    for i in range(remainder):
        out[order[i % len(order)]] += 1
    return out


def _rank(scores: Dict[str, int]) -> List[str]:
    return sorted(DOSHAS, key=lambda d: scores[d], reverse=True)


def _confidence(answered: int, total: int, scores: Dict[str, int]) -> Dict[str, Any]:
    """Completeness x decisiveness, both explainable to the user."""
    completeness = (answered / total) if total else 0.0
    ranked = _rank(scores)
    top, second = scores[ranked[0]], scores[ranked[1]]
    margin = max(0, top - second)
    margin_factor = min(1.0, margin / 40.0)
    value = round(completeness * margin_factor, 2)
    if value >= 0.6:
        label = "high"
    elif value >= 0.35:
        label = "medium"
    else:
        label = "low"
    return {
        "value": value,
        "label": label,
        "completeness": round(completeness, 2),
        "margin": margin,
        "is_balanced": bool(top and margin < BALANCED_MARGIN),
    }


def _question_index() -> Dict[int, Dict[str, Any]]:
    return {q["id"]: q for q in PRAKRITI_QUESTIONS + VIKRITI_QUESTIONS}


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def score_assessment(
    answers: Optional[Dict[str, Any]] = None,
    notes: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Score a full set of answers. Pure function - no DB, no LLM.

    ``answers`` maps a question id (string or int) to an option id
    (``"a".."d"`` for Prakriti, ``"yes"/"no"`` for Vikriti).
    """
    answers = {str(k): v for k, v in (answers or {}).items()}
    notes = {str(k): v for k, v in (notes or {}).items()}
    index = _question_index()

    # ---- Prakriti -----------------------------------------------------
    p_points = {d: 0.0 for d in DOSHAS}
    p_contributions: List[Dict[str, Any]] = []
    p_answered = 0
    p_unanswered: List[Dict[str, Any]] = []

    for q in PRAKRITI_QUESTIONS:
        aid = answers.get(str(q["id"]))
        option = next((o for o in q["options"] if o["id"] == aid), None)
        if option is None:
            p_unanswered.append({
                "question_id": q["id"], "domain": q["domain"],
                "question": q["question"], "essential": q["essential"],
            })
            continue
        p_answered += 1
        for dosha, weight in option["weights"].items():
            p_points[dosha] += weight
        p_contributions.append({
            "question_id": q["id"],
            "domain": q["domain"],
            "question": q["question"],
            "answer_id": option["id"],
            "answer_text": option["text"],
            "labelled_as": option["dosha"],
            "points": option["weights"],
            "note": notes.get(str(q["id"])) or None,
        })

    p_scores = normalize_percentages(p_points) if p_answered else {d: 0 for d in DOSHAS}
    p_conf = _confidence(p_answered, len(PRAKRITI_QUESTIONS), p_scores)
    p_ranked = _rank(p_scores)
    p_dominant = p_ranked[0] if p_answered and p_scores[p_ranked[0]] > 0 else None
    p_secondary = (
        p_ranked[1] if p_dominant and p_scores[p_ranked[1]] >= 30 else None
    )
    p_sufficient = (
        p_answered / len(PRAKRITI_QUESTIONS) >= PRAKRITI_MIN_COMPLETION
    )

    # ---- Vikriti ------------------------------------------------------
    v_points = {d: 0.0 for d in DOSHAS}
    v_contributions: List[Dict[str, Any]] = []
    v_answered = 0
    v_yes = 0
    v_unanswered: List[Dict[str, Any]] = []

    for q in VIKRITI_QUESTIONS:
        aid = answers.get(str(q["id"]))
        option = next((o for o in q["options"] if o["id"] == aid), None)
        if option is None:
            v_unanswered.append({
                "question_id": q["id"], "domain": q["domain"],
                "question": q["question"], "essential": q["essential"],
            })
            continue
        v_answered += 1
        weight = SEVERITY_WEIGHTS.get(q["severity"], 1)
        contributed = 0
        if option["value"] is True:
            v_yes += 1
            v_points[q["dosha"]] += weight
            contributed = weight
        v_contributions.append({
            "question_id": q["id"],
            "domain": q["domain"],
            "question": q["question"],
            "answer_id": option["id"],
            "answer_text": option["text"],
            "labelled_as": q["dosha"],
            "severity": q["severity"],
            "points": contributed,
            "note": notes.get(str(q["id"])) or None,
        })

    has_vikriti_points = sum(v_points.values()) > 0
    v_scores = (
        normalize_percentages(v_points) if has_vikriti_points
        else {d: 0 for d in DOSHAS}
    )
    v_conf = _confidence(v_answered, len(VIKRITI_QUESTIONS), v_scores)
    v_ranked = _rank(v_scores)
    v_primary = (
        v_ranked[0] if has_vikriti_points and v_scores[v_ranked[0]] > 0 else None
    )
    v_sufficient = (
        v_answered / len(VIKRITI_QUESTIONS) >= VIKRITI_MIN_COMPLETION
    )

    total_questions = len(PRAKRITI_QUESTIONS) + len(VIKRITI_QUESTIONS)
    total_answered = p_answered + v_answered
    sufficient = bool(p_sufficient and v_sufficient)

    needs_more_info = [u for u in p_unanswered + v_unanswered if u["essential"]]
    optional_missing = [u for u in p_unanswered + v_unanswered if not u["essential"]]

    # Answers that actually moved each score, so the UI can explain "why".
    top_p = p_contributions if p_dominant else []
    top_v = [c for c in v_contributions if c["points"] > 0]

    return {
        "prakriti": {
            "scores": p_scores,
            "points": {d: round(p_points[d], 2) for d in DOSHAS},
            "answered": p_answered,
            "total": len(PRAKRITI_QUESTIONS),
            "completeness": round(p_answered / len(PRAKRITI_QUESTIONS), 2),
            "dominant": p_dominant,
            "secondary": p_secondary,
            "is_dual": bool(p_dominant and p_secondary and
                            abs(p_scores[p_dominant] - p_scores[p_secondary]) < BALANCED_MARGIN),
            "confidence": p_conf,
            "sufficient": p_sufficient,
            "contributions": p_contributions,
            "unanswered": p_unanswered,
            "explanation": _prakriti_explanation(
                p_dominant, p_secondary, p_scores, p_conf, p_sufficient, p_answered
            ),
        },
        "vikriti": {
            "scores": v_scores,
            "points": {d: round(v_points[d], 2) for d in DOSHAS},
            "answered": v_answered,
            "total": len(VIKRITI_QUESTIONS),
            "yes_count": v_yes,
            "completeness": round(v_answered / len(VIKRITI_QUESTIONS), 2),
            "primary_imbalance": v_primary,
            "confidence": v_conf,
            "sufficient": v_sufficient,
            "no_imbalance_detected": bool(v_answered and not has_vikriti_points),
            "contributions": top_v,
            "all_contributions": v_contributions,
            "unanswered": v_unanswered,
            "explanation": _vikriti_explanation(
                v_primary, v_scores, v_conf, v_sufficient, v_answered,
                v_yes, has_vikriti_points,
            ),
        },
        "comparison": _compare(p_dominant, v_primary),
        "totals": {
            "answered": total_answered,
            "total": total_questions,
            "essential_answered": total_answered - len(needs_more_info),
            "completeness": round(total_answered / total_questions, 2),
            "required_remaining": len(needs_more_info),
            "optional_remaining": len(optional_missing),
        },
        "sufficient": sufficient,
        "preliminary": not sufficient,
        "needs_more_info": needs_more_info,
        "optional_missing": optional_missing,
        "methodology": METHODOLOGY,
        "disclaimer": DISCLAIMER,
        "generated_by": "deterministic scoring rules (assessment_service.py) — no AI involved",
    }


def _prakriti_explanation(dominant, secondary, scores, conf, sufficient, answered) -> str:
    if not answered:
        return "No Prakriti questions were answered yet, so there is no constitution to report."
    if not sufficient:
        return (
            f"{answered} of {len(PRAKRITI_QUESTIONS)} constitution questions answered — "
            "not enough for a final result. The leading pattern is shown as a "
            "preliminary estimate only."
        )
    if not dominant:
        return "Your answers were all balanced, so no dosha leads."
    lead = (
        f"{dominant.capitalize()} leads at {scores[dominant]}%"
        + (f", with {secondary} at {scores[secondary]}%" if secondary else "")
    )
    if conf["is_balanced"]:
        return (
            f"{lead}. The three doshas are close together, which reads as a "
            "balanced or dual constitution rather than a strongly dominant one."
        )
    return f"{lead}. That is your Prakriti — the constitution you were born with."


def _vikriti_explanation(primary, scores, conf, sufficient, answered, yes_count, has_points) -> str:
    if not answered:
        return "No Vikriti questions were answered yet."
    if not has_points:
        return (
            f"Across {answered} questions you reported no current aggravation, "
            "so no imbalance is shown. Answer more questions for a fuller picture."
        )
    if not sufficient:
        return (
            f"{yes_count} of {answered} answered questions point to a "
            f"{primary} increase — preliminary, because "
            f"{answered} of {len(VIKRITI_QUESTIONS)} questions were answered."
        )
    return (
        f"{primary.capitalize()} is highest at {scores[primary]}% of your current "
        "symptom weight. Vikriti is your state right now — it can change, unlike Prakriti."
    )


def _compare(prakriti_dominant: Optional[str], vikriti_primary: Optional[str]) -> Dict[str, Any]:
    """How the current pattern sits against the lifelong constitution."""
    if not prakriti_dominant and not vikriti_primary:
        return {"type": "unknown", "text": "Complete both parts to compare constitution and current state."}
    if prakriti_dominant and not vikriti_primary:
        return {
            "type": "no_current_change",
            "text": (
                f"Your constitution is {prakriti_dominant}-led and you reported no "
                "current aggravation, so the two line up."
            ),
        }
    if vikriti_primary and not prakriti_dominant:
        return {
            "type": "preliminary",
            "text": f"A current {vikriti_primary} increase is showing; answer the Prakriti questions to compare.",
        }
    if prakriti_dominant == vikriti_primary:
        return {
            "type": "same_dosha",
            "text": (
                f"Your current {vikriti_primary} increase matches your natural "
                f"{prakriti_dominant} constitution, so this is your own dosha running "
                "high rather than a foreign imbalance. Extra care with that dosha's "
                "soothing habits makes sense."
            ),
        }
    return {
        "type": "different_dosha",
        "text": (
            f"Your constitution is {prakriti_dominant}-led but the current increase is "
            f"{vikriti_primary}. A different dosha running high than your baseline is "
            "usually the more changeable situation."
        ),
    }


# ---------------------------------------------------------------------------
# Rule-based personal wellness plan
# ---------------------------------------------------------------------------
_VIKRITI_DIET = {
    "vata": (
        "Warm, moist, grounding meals: soups, stews, cooked vegetables, ghee or "
        "good oils, and warm drinks. Ease off cold drinks, raw salads and dry snacks."
    ),
    "pitta": (
        "Cooling, mild meals: fresh fruit, vegetables, rice, ghee, and gentle "
        "spices like coriander or fennel. Ease off chilli, fried food, vinegar and "
        "very sour items."
    ),
    "kapha": (
        "Light, warm, well-spiced meals: steamed vegetables, lentils, soups and "
        "plenty of ginger or pepper. Ease off heavy, sweet, fried and cold food."
    ),
}

_VIKRITI_ACTIVITY = {
    "vata": "Gentle, regular movement — walking, easy yoga or swimming — most days, "
            "but stop before you feel emptied out. Avoid exhausting, high-impact days.",
    "pitta": "Moderate, competitive-free movement — brisk walking, cycling or swimming — "
             "ideally before the heat of the day, and skip exercising in intense sun.",
    "kapha": "Brisk, sweat-raising movement daily — fast walking, jogging, strong yoga — "
             "because inertia is the main risk here. Morning exercise works best.",
}

_VIKRITI_STRESS = {
    "vata": "Grounding when the mind races: slow breathing for 5 minutes, a fixed wind-down "
            "routine, and writing worries down before bed.",
    "pitta": "Cooling down the temper: step away before responding, take a short break in "
             "cool air, and schedule gaps so nothing piles up.",
    "kapha": "Lifting the mood through motion: a short walk, a change of scenery, and "
             "meeting someone instead of withdrawing.",
}

_VIKRITI_SLEEP = {
    "vata": "Keep an identical bedtime and wake time, keep the room warm and dim, and "
            "avoid screens for the last 30 minutes — a restless Vata mind needs a fixed landing strip.",
    "pitta": "Finish eating 2–3 hours before bed, keep the bedroom cool, and wind down with "
             "something non-stimulating so you do not stay 'on'.",
    "kapha": "Wake at the same early hour every day even after a late night, avoid daytime "
             "naps, and get moving soon after waking — oversleeping makes the heaviness worse.",
}


def generate_plan(
    scores: Dict[str, Any],
    answers: Dict[str, Any],
    profile: Any = None,
    previous: Optional[Dict[str, Any]] = None,
    user_conditions: Optional[List[str]] = None,
    user_medications: Optional[List[str]] = None,
    user_allergies: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Build the personal wellness plan from the scored answers.

    Every item carries a ``reasoning`` string quoting the actual answers it came
    from, so the plan can always say *why*.  No herbs or formulations are ever
    generated here: herb selection needs a practitioner and an interaction
    check, so the plan says so instead of guessing.
    """
    p = scores["prakriti"]
    v = scores["vikriti"]
    dominant = p.get("dominant")
    imbalance = v.get("primary_imbalance")
    answer_map = {str(k): val for k, val in (answers or {}).items()}
    idx = _question_index()

    def cited(qids: List[int]) -> List[str]:
        out = []
        for qid in qids:
            q = idx.get(qid)
            if not q:
                continue
            aid = answer_map.get(str(qid))
            option = next((o for o in q["options"] if o["id"] == aid), None)
            if option:
                out.append(f"{q['question']} → {option['text']}")
        return out

    def because(items: List[str], extra: str = "") -> str:
        head = "Because you said: " + "; ".join(f"“{i}”" for i in items) if items else ""
        if extra:
            return f"{head} {extra}".strip()
        return head or extra or "Based on your assessment answers."

    plan: List[Dict[str, Any]] = []

    def add(kind: str, title: str, description: str, why: str, *,
            priority: str = "medium", lifestyle=None, foods=None, avoid=None,
            qids=None, tags=None):
        plan.append({
            "type": kind,
            "title": title,
            "description": description,
            "reasoning": why,
            "priority": priority,
            "lifestyle_changes": lifestyle,
            "food_items": foods,
            "foods_to_avoid": avoid,
            "question_ids": qids or [],
            "tags": tags or [],
        })

    # 1. Diet from the current pattern (or constitution if no current pattern).
    diet_dosha = imbalance or dominant
    if diet_dosha:
        diet_qids = [2, 5, 6] if dominant else []
        add(
            "diet",
            f"Eat for your {diet_dosha} pattern",
            _VIKRITI_DIET[diet_dosha],
            because(
                cited([q for q in diet_qids if answer_map.get(str(q))]),
                f"Your {'current' if imbalance else 'constitution'} scores are "
                f"V{p['scores']['vata']} P{p['scores']['pitta']} K{p['scores']['kapha']} "
                f"(Prakriti) and V{v['scores']['vata']} P{v['scores']['pitta']} "
                f"K{v['scores']['kapha']} (Vikriti).",
            ),
            priority="high",
            lifestyle={"meal_pace": "sit down, eat warm, avoid grazing"},
            foods=_DIET_FOODS[diet_dosha],
            avoid=_DIET_AVOID[diet_dosha],
            tags=["diet"],
        )

    # 2. Sleep — only when sleep actually needs work.
    sleep_cites: List[str] = []
    if answer_map.get("9") in ("a", "b"):
        sleep_cites = cited([9])
    sleep_v = [c for c in v.get("contributions", [])
               if c["question_id"] in (106, 125)]
    for c in sleep_v:
        if c["points"] > 0:
            sleep_cites.append(f"{c['question']} → {c['answer_text']}")
    sleep_dosha = imbalance or dominant
    if sleep_cites and sleep_dosha:
        add(
            "sleep",
            "Stabilise your sleep",
            _VIKRITI_SLEEP[sleep_dosha],
            because(sleep_cites),
            priority="high",
            lifestyle={"bedtime": "same time daily", "wind_down": "30 min screens off"},
            tags=["sleep"],
        )

    # 3. Activity — from the activity/energy answers.
    act_cites = cited([7, 8] if answer_map.get("8") or answer_map.get("7") else [])
    if act_cites and (imbalance or dominant):
        add(
            "exercise",
            "Move in a way that suits you",
            _VIKRITI_ACTIVITY[imbalance or dominant],
            because(act_cites),
            priority="medium",
            lifestyle={"frequency": "most days", "intensity": "match the guidance above"},
            tags=["activity"],
        )

    # 4. Stress — from the stress/emotion answers.
    stress_cites = cited([10, 11] if answer_map.get("10") or answer_map.get("11") else [])
    stress_v = [c for c in v.get("contributions", [])
                if c["question_id"] in (105, 115, 127) and c["points"] > 0]
    for c in stress_v:
        stress_cites.append(f"{c['question']} → {c['answer_text']}")
    if stress_cites and (imbalance or dominant):
        add(
            "stress_management",
            "A short daily stress practice",
            _VIKRITI_STRESS[imbalance or dominant],
            because(stress_cites),
            priority="medium",
            lifestyle={"practice": "5–10 minutes daily"},
            tags=["stress"],
        )

    # 5. Digestion/meals — from appetite and bowel answers.
    dig_cites = cited([5, 6] if answer_map.get("5") or answer_map.get("6") else [])
    dig_v = [c for c in v.get("contributions", [])
             if c["question_id"] in (102, 107, 112, 116, 124) and c["points"] > 0]
    for c in dig_v:
        dig_cites.append(f"{c['question']} → {c['answer_text']}")
    if dig_cites:
        add(
            "routine",
            "Regular meals, easier digestion",
            "Eat at roughly the same times each day, sit down for meals, and leave a "
            "gap of about 3 hours between dinner and bedtime. If you feel heavy after "
            "meals, a short 10-minute walk afterwards helps more than lying down.",
            because(dig_cites),
            priority="medium",
            lifestyle={"meal_timing": "fixed times", "after_dinner": "short walk"},
            tags=["digestion"],
        )

    # 6. Weather/season caution — only when they actually react badly.
    weather_qids = [
        q for q in (110, 129) if answer_map.get(str(q)) == "yes"
    ]
    if weather_cites := cited(weather_qids):
        add(
            "lifestyle",
            "Dress and plan around your weather sensitivity",
            "Keep a jacket or scarf handy and warm up your food and drinks on the days "
            "your answers say you react — small environmental changes usually beat "
            "pushing through.",
            because(weather_cites),
            priority="low",
            tags=["season"],
        )

    # 7. Safety first: any 'severe' current symptom must go to a clinician.
    severe = [c for c in v.get("all_contributions", [])
              if c.get("severity") == "severe" and c["points"] > 0]
    if severe:
        add(
            "referral",
            "Get this checked by a clinician",
            "One of your answers describes a symptom that should be assessed in person "
            "rather than managed with wellness advice. Please book an appointment; do "
            "not wait for it to settle.",
            because([f"{c['question']} → {c['answer_text']}" for c in severe]),
            priority="critical",
            tags=["red-flag"],
        )

    # 8. Always: medication/herb boundary.
    meds = list(user_medications or [])
    conditions = list(user_conditions or [])
    add(
        "safety_alert",
        "Before you add any herb or supplement",
        "This plan is diet, sleep, movement and stress only — it deliberately contains "
        "no herbs or formulations, because those need an interaction check against your "
        "medications and conditions. Never stop or change a prescribed medicine because "
        "of a dosha score. If you want to try an herb, run it past your doctor or "
        "pharmacist first."
        + (f" On file: medications — {', '.join(meds)}." if meds else "")
        + (f" Conditions — {', '.join(conditions)}." if conditions else ""),
        "Standard safety boundary for every assessment result."
        + (f" We hold {len(meds)} medication(s) and {len(conditions)} condition(s) on your profile."
           if meds or conditions else ""),
        priority="high",
        tags=["safety"],
    )

    # 9. Track and re-assess (this is what makes the plan measurable).
    add(
        "followup",
        "Re-take the assessment in 2–4 weeks",
        "Vikriti is your current state and is meant to move. Retaking the questionnaire "
        "shows whether your answers actually shifted, and the history page keeps every "
        "previous result for comparison.",
        "Built into every plan so progress is measurable.",
        priority="low",
        tags=["followup"],
    )

    if previous and previous.get("prakriti"):
        prev_scores = previous["prakriti"].get("scores", {})
        deltas = {
            d: v["scores"].get(d, 0) - prev_scores.get(d, 0) for d in DOSHAS
        }
        biggest = max(DOSHAS, key=lambda d: abs(deltas[d]))
        if abs(deltas[biggest]) >= 5:
            add(
                "followup",
                f"Your {biggest} score moved since your last assessment",
                f"{biggest.capitalize()} went from {prev_scores.get(biggest, 0)}% to "
                f"{v['scores'].get(biggest, 0)}% in Vikriti. A shift of this size usually "
                "means something in your routine changed — sleep, appetite, stress or "
                "season are the usual suspects.",
                "Computed by comparing this result with your previous saved assessment.",
                priority="low",
                tags=["history"],
            )

    return plan


_DIET_FOODS = {
    "vata": ["warm soups and stews", "cooked vegetables with ghee", "rice and warm dal",
             "stewed apples or pears", "warm water or ginger tea"],
    "pitta": ["fresh sweet fruit", "rice and mung dal", "leafy greens and cucumber",
              "coriander or fennel tea", "ghee in moderation"],
    "kapha": ["light soups and broths", "steamed vegetables", "barley or millet",
              "ginger or pepper tea", "honey in warm water (not heated past warm)"],
}

_DIET_AVOID = {
    "vata": ["iced drinks", "raw salads as meals", "dry crackers and popcorn",
             "late-night snacking"],
    "pitta": ["chilli and fried food", "vinegar and pickles", "very sour fruit",
              "caffeine on an empty stomach"],
    "kapha": ["sugary sweets", "fried food", "heavy dairy and cream",
             "cold food straight from the fridge", "daytime naps after meals"],
}
