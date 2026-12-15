"""End-to-end tests for the symptom-recognition journey.

These cover the product's main workflow the way a user actually walks it:

1. open the symptom catalog
2. enter symptoms (selected + free text)
3. receive follow-up questions
4. safety screening runs
5. the ML model gets a correctly formatted 132-bit vector
6. possible conditions come back with honest uncertainty
7. care guidance is produced without prescribing anything
8. the result is persisted to SQLite and can be listed, compared, and
   followed up
9. the AI explanation layer explains *that* result and fails safe

Nothing here touches OpenRouter: ``llm_call`` is monkeypatched, matching the
existing suite's offline policy.  Nothing here invents a prediction either --
assertions run against the real pickled model.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
import pytest

from backend.tests.conftest import ApiClient, full_answers

# A symptom set that is unambiguous and does not trip any safety screen.
ROUTINE_SYMPTOMS = ["headache", "fatigue", "loss_of_appetite", "nausea"]
ROUTINE_ANSWERS = {
    "duration": "days_2_3",
    "severity": "moderate",
    "trajectory": "about_the_same",
    "age_range": "18_39",
}


def current_training_frame() -> pd.DataFrame:
    """The dataset the shipped model was actually trained on.

    The legacy ``Training.csv`` still ships for provenance, but it carries 41
    labels of which the model now emits 25.  Sampling it would score rows for
    conditions the model deliberately no longer ranks, so these tests read the
    rebuilt file instead.
    """
    return pd.read_csv("datasets/processed/training.csv")


def feature_columns(frame: pd.DataFrame) -> list[str]:
    return [c for c in frame.columns
            if c not in ("condition", "source_row_count", "profile_id")]


# Asserting that the user *has* a condition is the failure these checks
# exist to catch.  The reference text is quoted verbatim from NHS pages, and
# that wording legitimately contains conditionals -- "...problems if you
# have dengue" -- as well as criteria fragments inside bullet lists -- "See a
# GP if you have a high temperature for more than 3 days".  So the rule is
# not "these words never appear" but "they never appear as an assertion".
_CONDITIONAL_BEFORE = re.compile(
    r"(?:^|[^a-z])"
    r"(?:if|whether|when|whenever|unless|until|before|after|since|while|"
    r"or|and|but|than|like|in case|signs|symptoms|check|tell|ask|about|"
    r"think|worried|might|could|may|can|that|any|what|which|who|no|not|"
    # Questions the product asks the reader ("do you have any allergies?")
    # assert nothing; only the declarative forms are claims.
    r"do|does|did)\s+$"
)


def _is_list_item_start(prefix: str) -> bool:
    """True when ``prefix`` ends at the opening quote of a JSON list item.

    A bullet is a criteria fragment by construction ("you have a high
    temperature ..."), so the bare-phrase check lets those through.
    """
    tail = prefix.rstrip()
    return tail.endswith('["') or tail.endswith(', "')


def _list_item_continues(blob: str, index: int, needle: str) -> bool:
    """True when the bullet carries criteria *after* the condition name.

    NHS escalation wording is a list of criteria, so a bullet beginning
    "you have diabetes and you get low blood sugar ..." states a condition
    for seeking care, not a finding about the reader.  A bullet that stops
    at the name -- ``"you have diabetes"`` -- asserts it, and is refused.
    """
    closing = blob.find('"', index)
    if closing < 0:
        return False
    rest = blob[index + len(needle):closing].strip().strip(".,;:!?")
    return bool(rest)


def _is_inside_question(blob: str, index: int) -> bool:
    """True when the occurrence sits in a string that asks a question.

    The intake questions ("is this the worst headache you have ever had?")
    are questions, not assertions about the reader.  A question mark before
    the closing quote of the same string settles it.
    """
    closing = blob.find('"', index)
    if closing < 0:
        return False
    return "?" in blob[index:closing]


def assert_no_diagnostic_claim(blob: str, phrases,
                               conditions=()) -> None:
    """Fail if the payload tells the reader what they have.

    ``phrases`` are forbidden outright.  ``conditions`` -- the model's own
    labels -- are checked in context: "you have <condition>" is only a
    failure when nothing conditional, questioning or criterion-forming
    precedes it, wherever it appears.
    """
    for phrase in phrases:
        assert phrase not in blob, phrase

    def scan(needle: str) -> None:
        start = 0
        while True:
            index = blob.find(needle, start)
            if index < 0:
                return
            prefix = blob[max(0, index - 60):index]
            if not (_CONDITIONAL_BEFORE.search(prefix)
                    or _is_inside_question(blob, index)
                    or (_is_list_item_start(prefix)
                        and _list_item_continues(blob, index, needle))):
                raise AssertionError(
                    (f"unconditional claim: {needle}",
                     blob[max(0, index - 90):index + len(needle) + 60]))
            start = index + 1

    scan("you have")
    for name in conditions:
        scan(f"you have {name}")


def run_routine_assessment(api: ApiClient, **overrides) -> dict:
    body = {
        "symptoms": ROUTINE_SYMPTOMS,
        "free_text": "",
        "answers": dict(ROUTINE_ANSWERS),
        "notes": {},
    }
    body.update(overrides)
    res = api.post("/api/symptom-assessments", body)
    assert res.status_code == 201, res.data[:500]
    return api.json(res)


# ============================================================
# 1. Symptom catalog
# ============================================================
class TestSymptomCatalog:
    def test_catalog_lists_every_model_feature(self, api: ApiClient):
        body = api.json(api.get("/api/symptoms"))
        assert body["total"] == 132
        assert body["model_features"] == 132
        assert len(body["known_conditions"]) == 25
        assert len(body["categories"]) >= 10

    def test_every_symptom_has_a_label_and_category(self, api: ApiClient):
        body = api.json(api.get("/api/symptoms"))
        for entry in body["symptoms"]:
            assert entry["key"]
            assert entry["label"] and entry["label"] != entry["key"]
            assert entry["category"]

    def test_search_narrows_the_list(self, api: ApiClient):
        body = api.json(api.get("/api/symptoms?search=headache"))
        assert 0 < body["total"] < 132
        assert all("headache" in s["label"].lower()
                   or "headache" in s["key"].lower()
                   for s in body["symptoms"])

    def test_catalog_is_public(self, api: ApiClient):
        assert api.get("/api/symptoms").status_code == 200

    def test_catalog_says_which_conditions_are_uncited(self, api: ApiClient):
        """Uncited classes must be labelled where the list is published.

        The catalog used to hand out 25 names as if all 25 were equally
        sourced.  ``condition_provenance`` is additive and says which rest
        on a citable association and which are uncited legacy.
        """
        body = api.json(api.get("/api/symptoms"))
        prov = body.get("condition_provenance")
        assert prov, "the catalog must state its per-condition provenance"

        known = body["known_conditions"]
        classes = prov["classes"]
        assert set(classes) == set(known), (
            "every published condition needs a tier, and nothing else")
        assert sum(prov["tier_counts"].values()) == len(known)

        for name, entry in classes.items():
            assert entry["tier"] in prov["tiers"], name

        # The split itself is the point: some are citable, some are not.
        counts = prov["tier_counts"]
        assert counts.get("tier_1_citable", 0) > 0
        assert counts.get("tier_2_uncited_legacy", 0) > 0

        # A tier is only honest if its legend says what it means.
        assert "unattributed legacy matrix" in prov["tiers"][
            "tier_2_uncited_legacy"]

    def test_model_info_carries_the_tier_counts(self, api: ApiClient):
        body = api.json(api.get("/api/symptoms"))
        assert "condition_provenance" in body
        # The same counts also ride on every prediction's model_info.
        from backend.ml.predictor import get_predictor
        info = get_predictor().model_info()
        assert info["provenance_tiers"] == body["condition_provenance"][
            "tier_counts"]


# ============================================================
# 2. Follow-up questions (quick selections, symptom-dependent)
# ============================================================
class TestFollowupQuestions:
    def test_preview_returns_questions_without_saving(self, user_api: ApiClient):
        res = user_api.post("/api/symptom-assessments/preview",
                            {"symptoms": ROUTINE_SYMPTOMS})
        assert res.status_code == 200
        body = user_api.json(res)
        ids = [q["id"] for q in body["questions"]]
        # Core questions always asked, with quick-select options.
        assert {"duration", "severity", "trajectory"} <= set(ids)
        duration = next(q for q in body["questions"] if q["id"] == "duration")
        option_labels = [o["label"] for o in duration["options"]]
        assert "Today" in option_labels
        assert "More than 2 weeks" in option_labels
        severity = next(q for q in body["questions"] if q["id"] == "severity")
        assert [o["id"] for o in severity["options"]] == [
            "mild", "moderate", "severe"]
        # Preview must not persist anything.
        history = user_api.json(user_api.get("/api/symptom-assessments"))
        assert history["total"] == 0

    def test_questions_depend_on_reported_symptoms(self, user_api: ApiClient):
        respiratory = user_api.json(user_api.post(
            "/api/symptom-assessments/preview",
            {"symptoms": ["cough", "phlegm", "fatigue"]}))
        assert any(q["id"] == "sputum" for q in respiratory["questions"])

        skin = user_api.json(user_api.post(
            "/api/symptom-assessments/preview",
            {"symptoms": ["itching", "skin_rash"]}))
        assert any(q["id"] == "rash_spread" for q in skin["questions"])
        # A skin presentation should not be asked the respiratory question.
        assert not any(q["id"] == "sputum" for q in skin["questions"])

    def test_free_text_is_recognized_into_symptom_keys(self, user_api: ApiClient):
        body = user_api.json(user_api.post(
            "/api/symptom-assessments/preview",
            {"free_text": "I have a headache and I feel nauseous"}))
        assert body["reported_symptoms"], body
        assert "headache" in body["reported_symptoms"]

    def test_denied_symptoms_are_not_reported_as_present(self, user_api: ApiClient):
        """'no fever' must never become a reported symptom."""
        body = user_api.json(user_api.post(
            "/api/symptom-assessments/preview",
            {"free_text": "headache, no fever"}))
        assert "high_fever" not in body["reported_symptoms"]
        assert "mild_fever" not in body["reported_symptoms"]

    def test_preview_requires_auth(self, api: ApiClient):
        assert api.post("/api/symptom-assessments/preview",
                        {"symptoms": ROUTINE_SYMPTOMS}).status_code == 401


# ============================================================
# 3. Safety screening
# ============================================================
class TestSafetyScreening:
    def test_emergency_symptom_blocks_the_routine_assessment(
        self, user_api: ApiClient
    ):
        res = user_api.post("/api/symptom-assessments", {
            "symptoms": ["chest_pain", "breathlessness"],
            "answers": {"severity": "severe", "duration": "today",
                        "trajectory": "getting_worse"},
        })
        assert res.status_code == 201
        body = user_api.json(res)
        assessment = body["assessment"]

        assert assessment["status"] == "escalated"
        # No wellness plan and no ranked conditions for someone who should be
        # seeking urgent care.
        assert assessment["result"]["prediction"] is None
        assert assessment["result"]["condition_cards"] == []
        assert assessment["result"]["guidance"] is None
        assert assessment["result"]["escalation"]["headline"]
        assert assessment["result"]["escalation"]["actions"]
        assert assessment["safety"]["blocked"] is True

    def test_emergency_in_free_text_blocks_too(self, user_api: ApiClient):
        res = user_api.post("/api/symptom-assessments", {
            "symptoms": ["fatigue"],
            "free_text": "I have crushing chest pain since this morning",
        })
        assert res.status_code == 201
        body = user_api.json(res)
        assert body["assessment"]["status"] == "escalated"

    def test_red_flag_urges_prompt_care_but_still_predicts(
        self, user_api: ApiClient
    ):
        res = user_api.post("/api/symptom-assessments", {
            "symptoms": ["bloody_stool", "pain_in_anal_region",
                         "pain_during_bowel_movements"],
            "answers": {"severity": "moderate", "duration": "over_two_weeks",
                        "trajectory": "getting_worse"},
        })
        assert res.status_code == 201
        result = user_api.json(res)["assessment"]["result"]
        # Not blocked, but the consultation advice must not be "routine".
        assert result["status"] == "completed"
        assert result["safety"]["decision"] == "urgent"
        assert result["guidance"]["medical_evaluation"]["recommended"] is True
        assert result["guidance"]["medical_evaluation"]["timeframe"] == "Today"

    def test_severe_answer_alone_raises_urgency(self, user_api: ApiClient):
        body = user_api.json(user_api.post("/api/symptom-assessments", {
            "symptoms": ROUTINE_SYMPTOMS,
            "answers": {**ROUTINE_ANSWERS, "severity": "severe"},
        }))
        result = body["assessment"]["result"]
        assert result["safety"]["decision"] == "urgent"
        codes = [a["code"] for a in result["safety"]["alerts"]]
        assert "reported_severe" in codes

    def test_symptom_specific_answer_can_trigger_a_red_flag(
        self, user_api: ApiClient
    ):
        """The 'worst headache of your life' follow-up is a real screen."""
        body = user_api.json(user_api.post("/api/symptom-assessments", {
            "symptoms": ["headache", "vomiting"],
            "answers": {**ROUTINE_ANSWERS, "worst_headache": "yes"},
        }))
        codes = [a["code"] for a in body["assessment"]["result"]["safety"]["alerts"]]
        assert "thunderclap_headache" in codes


# ============================================================
# 4. ML pipeline: correct feature vector, correct labels
# ============================================================
class TestPredictionPipeline:
    def test_feature_vector_is_132_bits_at_the_right_positions(self):
        from backend.ml.predictor import get_predictor

        predictor = get_predictor()
        vector = predictor.build_vector(["itching", "skin_rash"])
        assert vector.shape == (132,)
        assert int(vector.sum()) == 2
        index = {name: i for i, name in enumerate(predictor.feature_names)}
        assert vector[index["itching"]] == 1
        assert vector[index["skin_rash"]] == 1

    def test_feature_order_matches_the_training_csv(self):
        """The vector must line up with the columns the model was fit on."""
        from backend.ml.predictor import get_predictor

        columns = feature_columns(current_training_frame())
        assert get_predictor().feature_names == columns

    def test_real_training_row_round_trips_to_its_own_label(self):
        """Proves symptom->feature->class->name mapping end to end.

        Two properties, both checked on real training rows:

        * the true label is always among the returned candidates, which is
          what the feature/class mapping has to get right; and
        * whenever the predictor *does* rank, the top entry is the true
          label.  Rows where the data genuinely cannot separate two
          conditions are abstained rather than guessed at, so they are
          excluded from the ranking assertion instead of being counted as
          hits.
        """
        from backend.ml.predictor import get_predictor

        predictor = get_predictor()
        frame = current_training_frame()
        columns = feature_columns(frame)
        rng = np.random.default_rng(0)
        rows = rng.choice(len(frame), 40, replace=False)

        found = 0
        ranked = 0
        ranked_correct = 0
        abstained_reasons = set()
        for i in rows:
            keys = [columns[j]
                    for j in np.flatnonzero(frame.iloc[i][columns].values)]
            prediction = predictor.predict(keys)
            names = [c["condition"] for c in prediction["candidates"]]
            truth = frame.iloc[i]["condition"]

            found += int(truth in names)
            if prediction["prediction_status"] == "ok":
                ranked += 1
                ranked_correct += int(bool(names) and names[0] == truth)
            else:
                abstained_reasons.add(
                    prediction["insufficiency"]["reason"])

        assert found == len(rows), (
            f"true label missing from candidates for "
            f"{len(rows) - found}/{len(rows)} rows")
        assert ranked_correct == ranked, (
            f"only {ranked_correct}/{ranked} ranked results were correct")
        # Abstention is only acceptable for the documented reason.
        assert abstained_reasons <= {
            "cannot_distinguish", "symptoms_do_not_cohere",
            "too_few_symptoms", "no_consistent_condition",
        }, f"unexpected abstention reason: {abstained_reasons}"

    def test_partial_presentations_are_declined_and_explained(self):
        """Half a story is declined, and every decline explains itself.

        This replaced an earlier assertion that the true label always
        survives in the candidate list when we abstain.  That property holds
        for **complete** training profiles -- it is what
        ``test_real_training_row_round_trips_to_its_own_label`` checks -- but
        it cannot hold on partial input: the API contract caps the candidate
        list at three, while a symptom such as ``headache`` is supported by
        more than three of the 25 conditions, so no top-three list can always
        contain the truth.  Asserting it anyway would be asserting that we
        show more than the contract allows.

        What must hold instead is that a decline is always visibly a decline:
        it carries a reason, explains it, offers a next step, and never
        converts into a probability.
        """
        from backend.ml.predictor import get_predictor

        predictor = get_predictor()
        frame = current_training_frame()
        columns = feature_columns(frame)
        rng = np.random.default_rng(7)

        abstained = 0
        ranked = 0
        for i in rng.permutation(len(frame)):
            present = [columns[j]
                       for j in np.flatnonzero(frame.iloc[i][columns].values)]
            if len(present) < 3:
                continue
            variants = [
                list(rng.choice(present, max(3, len(present) // 2),
                                replace=False)),
                list(rng.choice(present, 3, replace=False)),
                present,
                [present[0]],
            ]
            for keys in variants:
                prediction = predictor.predict(keys)
                names = [c["condition"] for c in prediction["candidates"]]
                assert 1 <= len(names) <= 3, names
                assert prediction["uncertainty"]["is_probability"] is False

                if prediction["prediction_status"] == "ok":
                    ranked += 1
                    continue

                abstained += 1
                reason = prediction["insufficiency"]
                # An abstention must always explain itself and say what
                # would actually help.
                assert reason and reason["reason"] and reason["message"], reason
                assert reason["reason"] in {
                    "no_consistent_condition", "too_few_symptoms",
                    "symptoms_do_not_cohere", "cannot_distinguish",
                }, reason["reason"]
                assert prediction["model_info"]["probability_calibrated"] is False

        assert abstained > 0, "no partial presentation was declined"
        assert ranked > 0, "no partial presentation was ranked at all"

    def test_class_labels_agree_with_the_legacy_mapping(self):
        """models/class_labels.json must match main.diseases_list exactly."""
        source = open("main.py", encoding="utf-8", errors="replace").read()
        start = source.index("diseases_list =")
        block = source[start:source.index("# ====", start)]
        namespace: dict = {}
        exec(block, namespace)

        from backend.ml.predictor import get_predictor
        predictor = get_predictor()
        for index, legacy_name in namespace["diseases_list"].items():
            assert predictor.conditions[index] == legacy_name

    def test_prediction_returns_ranked_candidates_with_honest_uncertainty(
        self, user_api: ApiClient
    ):
        body = user_api.json(user_api.post("/api/symptom-assessments", {
            "symptoms": ROUTINE_SYMPTOMS,
            "answers": ROUTINE_ANSWERS,
        }))
        prediction = body["assessment"]["result"]["prediction"]

        candidates = prediction["candidates"]
        assert 1 <= len(candidates) <= 3
        assert candidates[0]["is_top_candidate"] is True
        assert [c["rank"] for c in candidates] == list(range(1, len(candidates) + 1))
        assert len({c["condition"] for c in candidates}) == len(candidates)

        uncertainty = prediction["uncertainty"]
        # Never presented as a probability of disease.
        assert uncertainty["is_probability"] is False
        assert uncertainty["information_level"] in {"limited", "moderate", "good"}
        assert 0.0 <= uncertainty["stability"] <= 1.0
        assert "chance that you have a condition" in uncertainty["note"]

        model_info = prediction["model_info"]
        assert model_info["n_features"] == 132
        assert model_info["n_conditions"] == 25
        assert model_info["probability_calibrated"] is False
        # The misleading random-split figure is flagged, not quoted as truth.
        assert model_info["random_split_accuracy_is_invalid"] is True
        assert model_info["limitations"]

    def test_too_few_symptoms_is_reported_as_limited_information(
        self, user_api: ApiClient
    ):
        body = user_api.json(user_api.post("/api/symptom-assessments", {
            "symptoms": ["headache"],
            "answers": ROUTINE_ANSWERS,
        }))
        prediction = body["assessment"]["result"]["prediction"]
        assert prediction["uncertainty"]["information_level"] == "limited"
        assert prediction["uncertainty"]["symptom_count"] == 1

    def test_unknown_symptoms_are_surfaced_not_silently_dropped(
        self, user_api: ApiClient
    ):
        body = user_api.json(user_api.post("/api/symptom-assessments", {
            "symptoms": ["headache", "not_a_real_symptom_xyz"],
            "answers": ROUTINE_ANSWERS,
        }))
        result = body["assessment"]["result"]
        assert "not_a_real_symptom_xyz" in result["unknown_symptoms"]
        assert "not_a_real_symptom_xyz" not in result["reported_symptoms"]

    def test_no_known_symptoms_is_a_clean_422(self, user_api: ApiClient):
        res = user_api.post("/api/symptom-assessments", {
            "symptoms": ["completely_unrelated_phrase"],
            "answers": ROUTINE_ANSWERS,
        })
        assert res.status_code == 422
        assert user_api.json(res)["error"] == "no_match"


# ============================================================
# 5. Condition results + personalized guidance
# ============================================================
class TestResultContent:
    @pytest.fixture()
    def result(self, user_api: ApiClient) -> dict:
        return run_routine_assessment(user_api)["assessment"]["result"]

    def test_every_condition_card_has_the_required_sections(self, result):
        for card in result["condition_cards"]:
            assert card["condition"]
            assert card["description"]
            assert isinstance(card["common_symptoms"], list)
            assert card["why_considered"]
            assert card["missing_note"]
            assert card["next_steps"]
            assert card["when_to_consult"]["timeframe"]
            assert "severity_considerations" in card

    def test_cards_explain_supporting_and_missing_symptoms(self, result):
        top = result["condition_cards"][0]
        assert isinstance(top["supporting_symptoms"], list)
        assert isinstance(top["missing_symptoms"], list)
        assert isinstance(top["not_matching_symptoms"], list)

    def test_guidance_has_every_required_section(self, result):
        guidance = result["guidance"]
        for key in ("general_information", "lifestyle", "diet",
                    "sleep_and_activity", "monitoring",
                    "medical_evaluation", "urgent_care_triggers"):
            assert guidance[key], key
        assert "ayurvedic" in guidance
        assert guidance["note"]

    def test_guidance_never_prescribes_medicine(self, result):
        """The medicine section quotes a source; it never issues directions.

        This used to assert that no medication section existed at all --
        the only honest option while ``datasets/medications.csv`` was an
        unattributed list of drug names.  An open-licensed NHS treatment
        page can be quoted instead, so the section now exists; the
        guarantee moved from "absent" to "present but powerless": no dose,
        no frequency, no treatment duration, no instruction to start,
        continue, finish or adjust anything, and every item traceable to
        the page it came from.
        """
        import json as _json
        import re as _re

        guidance = result["guidance"]

        meds = guidance["medications"]
        assert isinstance(meds, dict)
        assert set(meds) >= {"available", "items", "source", "note"}
        assert "not a recommendation" in meds["never_a_prescription"]
        assert "no doses" in meds["never_a_prescription"]

        from backend.ml.knowledge import get_knowledge
        # The knowledge layer must not even load the retired drug dataset...
        knowledge = get_knowledge()
        assert not hasattr(knowledge, "_medications")

        # The medicine-safety warning survives, in the section that shows
        # for every result.
        assert any("without talking to the person who prescribed it" in line
                   for line in guidance["monitoring"])

        # Nothing anywhere in the guidance may carry a dose, a frequency or
        # a treatment duration.  "mmol/L" is a blood-sugar threshold on the
        # NHS hypoglycaemia page, not a dose, so it is named explicitly.
        serialised = _json.dumps(guidance).lower()
        forbidden = [
            r"\b\d+\s?(?:mg|mcg|ml|puffs?|tablets?|pills?|capsules?)\b",
            r"\b\d+\s?mmol\b(?!/)",
            r"(?<!than )\b(?:once|twice|three times|four times)\s+(?:a|per)\s+"
            r"(?:day|night|week)\b",
            r"\bevery\s+\d+\s?(?:minutes|hours|days)\b",
            r"\bfor (?:at least )?\d+ (?:days?|weeks?|months?|years?)\b",
            r"\bat least\s+\d+ (?:days?|weeks?|months?)\b",
            r"\bkeep taking\b",
            r"\bfinish (?:all|the|your)\b",
            r"\bcourse of antibiotics\b",
            r"\btake (?:one|two|three) (?:tablet|pill|capsule|dose)\b",
        ]
        for pattern in forbidden:
            assert not _re.search(pattern, serialised), pattern
        # A negative warning ("do not stop taking ... without speaking to a
        # doctor first") is allowed; a positive start/continue instruction
        # is not.
        for phrase in ("start taking it", "continue taking",
                       "keep taking it"):
            assert phrase not in serialised, phrase

        # Drug names are allowed only inside the sourced medicine section;
        # the rest of the guidance must not turn into a drug list.
        outer = _json.dumps(
            {k: v for k, v in guidance.items()
             if k not in ("medications", "ayurvedic")}).lower()
        for drug in ("fluconazole", "terbinafine", "epinephrine",
                     "corticosteroids", "metformin", "amoxicillin"):
            assert drug not in outer, drug
        # No ayurvedic formulation names outside the herb section either.
        for formulation in ("churna", "guggul", "triphala", "avipattikar"):
            assert formulation not in outer, formulation

    def test_guidance_does_not_claim_to_cure(self, result):
        import json as _json

        serialised = _json.dumps(
            {"guidance": result["guidance"],
             "cards": result["condition_cards"],
             "disclaimer": result["disclaimer"]}).lower()
        # "you have " is deliberately not in this list: the quoted reference
        # text contains conditionals such as "...if you have dengue", which
        # assert nothing.  assert_no_diagnostic_claim() checks that every
        # occurrence really is conditional -- and additionally refuses the
        # bare form "you have <condition>" anywhere it appears.
        from backend.ml.predictor import get_predictor
        conditions = [c.strip().lower()
                      for c in get_predictor().conditions]

        for phrase in ("definitely have", "confirmed diagnosis",
                       "will cure", "cures ", "guaranteed"):
            assert phrase not in serialised, phrase
        assert_no_diagnostic_claim(serialised, (), conditions)

    def test_ayurvedic_section_is_optional_and_disclaimed(self, result):
        """Herb information, when present, is sourced and labelled.

        The section used to be structurally empty (the unattributed
        ayurvedic file was retired).  It now quotes NCCIH fact sheets, so
        the assertions are about provenance and evidence labelling rather
        than absence: every item names its page and carries a controlled
        evidence class, and the disclaimer travels with the section
        whenever it is shown.
        """
        ayurvedic = result["guidance"]["ayurvedic"]
        assert isinstance(ayurvedic, dict)
        assert set(ayurvedic) >= {"available", "items", "source", "note"}
        assert "Never stop a prescribed medicine" in ayurvedic["disclaimer"]

        if ayurvedic["available"]:
            vocabulary = set(ayurvedic["evidence_class_vocabulary"])
            for item in ayurvedic["items"]:
                assert item["evidence_class"] in vocabulary, item["herb"]
                assert item["source_url"].startswith(
                    "https://www.nccih.nih.gov/"), item["herb"]
                assert item["source_attribution"].strip()
            # Global safety wording from the ayurveda page travels with it.
            assert ayurvedic["global_warnings"]
            assert ayurvedic["consult_note"]
        else:
            # Honest empty state: no source, no items, and it says why.
            assert ayurvedic["items"] == []
            assert ayurvedic["note"]

    def test_disclaimer_is_present_and_strong(self, result):
        assert "not a diagnosis" in result["disclaimer"]
        assert "not a substitute for an examination" in result["disclaimer"]


# ============================================================
# 6. Persistence, history, follow-up
# ============================================================
class TestPersistence:
    def test_assessment_is_stored_in_sqlite(self, user_api: ApiClient):
        from backend.database import SessionLocal
        from backend.models import SymptomAssessment

        body = run_routine_assessment(user_api)
        assessment_id = body["assessment"]["id"]

        db = SessionLocal()
        try:
            row = db.query(SymptomAssessment).get(assessment_id)
            assert row is not None
            assert row.status == "completed"
            assert row.result["prediction"]["candidates"]
            assert row.safety["decision"] == "routine"
        finally:
            db.close()

    def test_result_can_be_reloaded_by_id(self, user_api: ApiClient):
        assessment_id = run_routine_assessment(user_api)["assessment"]["id"]
        body = user_api.json(
            user_api.get(f"/api/symptom-assessments/{assessment_id}"))
        assert body["assessment"]["result"]["guidance"]

    def test_history_lists_newest_first(self, user_api: ApiClient):
        first = run_routine_assessment(user_api)["assessment"]["id"]
        second = run_routine_assessment(
            user_api, symptoms=["cough", "phlegm", "fatigue"])["assessment"]["id"]

        history = user_api.json(user_api.get("/api/symptom-assessments"))
        assert history["total"] == 2
        ids = [row["id"] for row in history["assessments"]]
        assert ids == [second, first]
        assert history["assessments"][0]["top_condition"]

    def test_history_is_isolated_between_users(
        self, user_api: ApiClient, other_user_api: ApiClient
    ):
        mine = run_routine_assessment(user_api)["assessment"]["id"]

        other_history = other_user_api.json(
            other_user_api.get("/api/symptom-assessments"))
        assert other_history["total"] == 0

        # And the other user cannot read mine.
        assert other_user_api.get(
            f"/api/symptom-assessments/{mine}").status_code == 404
        assert user_api.get(
            f"/api/symptom-assessments/{mine}").status_code == 200

    def test_endpoints_require_auth(self, api: ApiClient):
        assert api.get("/api/symptom-assessments").status_code == 401
        assert api.post("/api/symptom-assessments",
                        {"symptoms": ROUTINE_SYMPTOMS}).status_code == 401
        assert api.get("/api/symptom-assessments/progress").status_code == 401

    def test_followup_records_outcome_without_touching_the_prediction(
        self, user_api: ApiClient
    ):
        assessment_id = run_routine_assessment(user_api)["assessment"]["id"]
        before = user_api.json(
            user_api.get(f"/api/symptom-assessments/{assessment_id}")
        )["assessment"]["result"]["prediction"]["candidates"]

        res = user_api.post(
            f"/api/symptom-assessments/{assessment_id}/followup",
            {"outcome": "improved", "notes": "Slept better, less nausea."},
        )
        assert res.status_code == 200
        body = user_api.json(res)["assessment"]
        assert body["outcome"] == "improved"
        assert body["outcome_notes"] == "Slept better, less nausea."
        assert body["outcome_at"]

        after = user_api.json(
            user_api.get(f"/api/symptom-assessments/{assessment_id}")
        )["assessment"]["result"]["prediction"]["candidates"]
        assert after == before, "a follow-up must not rewrite the model output"

    def test_invalid_outcome_is_rejected(self, user_api: ApiClient):
        assessment_id = run_routine_assessment(user_api)["assessment"]["id"]
        res = user_api.post(
            f"/api/symptom-assessments/{assessment_id}/followup",
            {"outcome": "miraculously_cured"},
        )
        assert res.status_code == 400

    def test_progress_compares_symptoms_over_time(self, user_api: ApiClient):
        run_routine_assessment(user_api)
        run_routine_assessment(
            user_api, symptoms=["headache", "fatigue", "nausea"])

        body = user_api.json(user_api.get("/api/symptom-assessments/progress"))
        assert body["total"] == 2
        recurring = {row["symptom"] for row in body["recurring_symptoms"]}
        assert {"Headache", "Fatigue"} <= recurring
        assert body["note"]  # past predictions are not confirmed diagnoses


# ============================================================
# 7. AI explanation layer (OpenRouter, fails safe)
# ============================================================
class TestAiExplanation:
    @pytest.fixture()
    def assessment_id(self, user_api: ApiClient) -> int:
        return run_routine_assessment(user_api)["assessment"]["id"]

    def test_explanation_is_stored_with_the_assessment(
        self, user_api: ApiClient, assessment_id: int, monkeypatch
    ):
        import backend.main as main

        class FakeResponse:
            content = ("**Summary**\n\nYour symptoms may point to one of "
                       "several possibilities.\n\n- bullet")
            model = "fake/test-model"

        def fake_llm(coro, timeout=None):
            coro.close()
            return FakeResponse()

        monkeypatch.setattr(main, "llm_call", fake_llm)
        res = user_api.post(
            f"/api/symptom-assessments/{assessment_id}/explain", {})
        assert res.status_code == 200
        body = user_api.json(res)
        assert body["explanation"]["content"].startswith("**Summary**")
        assert body["explanation"]["model"] == "fake/test-model"
        assert body["explanation"]["grounded_in"]

        # Persisted: a reload shows it too.
        reloaded = user_api.json(
            user_api.get(f"/api/symptom-assessments/{assessment_id}"))
        assert reloaded["assessment"]["result"]["ai_explanation"]["content"]

    def test_prompt_is_grounded_in_the_real_model_output(
        self, user_api: ApiClient, assessment_id: int
    ):
        """The prompt handed to OpenRouter must contain the actual results."""
        from backend.database import SessionLocal
        from backend.models import SymptomAssessment
        from backend.main import _build_explanation_prompt

        db = SessionLocal()
        try:
            row = db.query(SymptomAssessment).get(assessment_id)
            prompt = _build_explanation_prompt(row, None)
            candidates = row.result["prediction"]["candidates"]
        finally:
            db.close()

        assert candidates[0]["condition"] in prompt
        assert "never" in prompt.lower()
        # Constraints the model must obey are stated explicitly.
        assert "Never say or imply the person definitely has a condition" in prompt
        assert "Never change any score" in prompt
        assert "not a diagnosis" in prompt

    def test_provider_outage_returns_502_with_no_fabricated_text(
        self, user_api: ApiClient, assessment_id: int, monkeypatch
    ):
        import backend.main as main

        def explode(coro, timeout=None):
            coro.close()
            raise main.LLMUnavailable("ConnectError")

        monkeypatch.setattr(main, "llm_call", explode)
        res = user_api.post(
            f"/api/symptom-assessments/{assessment_id}/explain", {})
        assert res.status_code == 502
        body = user_api.json(res)
        assert body["error"] == "llm_unavailable"
        assert "content" not in body
        # The deterministic guidance from the assessment still exists.
        assessment = user_api.json(
            user_api.get(f"/api/symptom-assessments/{assessment_id}")
        )["assessment"]
        assert assessment["result"]["guidance"]
        assert "ai_explanation" not in assessment["result"]

    def test_escalated_assessment_has_nothing_to_explain(
        self, user_api: ApiClient
    ):
        res = user_api.post("/api/symptom-assessments", {
            "symptoms": ["chest_pain"],
            "answers": {"severity": "severe"},
        })
        escalated_id = user_api.json(res)["assessment"]["id"]
        res = user_api.post(
            f"/api/symptom-assessments/{escalated_id}/explain", {})
        assert res.status_code == 400
        assert user_api.json(res)["error"] == "nothing_to_explain"

    def test_emergency_focus_text_is_blocked_before_calling_the_ai(
        self, user_api: ApiClient, assessment_id: int, monkeypatch
    ):
        import backend.main as main

        def must_not_run(coro, timeout=None):
            coro.close()
            raise AssertionError("the AI must not be called for a red flag")

        monkeypatch.setattr(main, "llm_call", must_not_run)
        res = user_api.post(
            f"/api/symptom-assessments/{assessment_id}/explain",
            {"focus": "I have crushing chest pain"},
        )
        assert res.status_code == 400
        assert user_api.json(res)["error"] == "safety_blocked"

    def test_explanation_requires_auth(self, api: ApiClient):
        assert api.post("/api/symptom-assessments/1/explain",
                        {}).status_code == 401


# ============================================================
# 8. Prakriti/Vikriti stays a separate, still-working feature
# ============================================================
class TestDoshaFeatureStillWorks:
    def test_question_bank_is_untouched(self, api: ApiClient):
        body = api.json(api.get("/api/assessment/questions"))
        assert len(body["prakriti"]) == 12
        assert len(body["vikriti"]) == 30

    def test_dosha_assessment_still_saves(self, user_api: ApiClient):
        res = user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })
        assert res.status_code == 201
        assert user_api.json(res)["scores"]["prakriti"]["dominant"]

    def test_symptom_and_dosha_histories_are_separate(self, user_api: ApiClient):
        """The two features must not bleed into each other's history."""
        run_routine_assessment(user_api)
        user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })

        symptom_history = user_api.json(
            user_api.get("/api/symptom-assessments"))
        dosha_history = user_api.json(user_api.get("/api/assessment/history"))

        assert symptom_history["total"] == 1
        assert dosha_history["total"] == 1
        # Distinct endpoints, distinct payloads: the dosha summary carries
        # prakriti scores, the symptom summary carries model candidates.
        assert "prakriti" in dosha_history["assessments"][0]
        assert "top_condition" in symptom_history["assessments"][0]
        assert symptom_history["assessments"][0].get("result") is None


# ============================================================
# 9. The validation report behind every quoted number
# ============================================================
class TestValidationReport:
    def test_report_exists_and_admits_the_leakage(self):
        """Both halves: the leak is gone, and the report still says it was there.

        ``leakage`` describes the data the shipped model is trained on now;
        ``legacy_leakage`` describes the file it replaced.  Reporting only
        the first would quietly delete the admission, and reporting only the
        second would describe a model that is no longer shipped.
        """
        from backend.ml.predictor import get_predictor

        report = get_predictor().validation_report
        assert report["random_split_accuracy_is_invalid"] is True

        current = report["leakage"]
        frame = current_training_frame()
        assert current["rows"] == len(frame)
        assert current["unique_feature_vectors"] == len(frame)
        assert current["duplicate_rows"] == 0, (
            "the rebuilt training file must not repeat a profile")

        # Pinned on purpose: these are the historical figures the audit
        # recorded, and the whole point is that they are never quietly
        # replaced by the newer, smaller numbers above.
        legacy = report["legacy_leakage"]
        assert legacy["rows"] == 4920
        assert legacy["unique_feature_vectors"] == 304
        assert legacy["duplicate_rows"] == 4616
        assert legacy["pct_test_profiles_also_in_train"] == 100.0
        assert "phase1" in legacy["source"]

    def test_grouped_cross_validation_is_reported_not_the_random_split(
        self
    ):
        from backend.ml.predictor import get_predictor

        cv = get_predictor().validation_report["grouped_cross_validation"]
        assert cv["n_splits"] == 5
        assert len(cv["fold_accuracies"]) == 5
        assert "grouped" in cv["method"].lower()

    def test_robustness_curve_shows_accuracy_dropping(self):
        """The honest curve: fewer symptoms -> worse answers."""
        from backend.ml.predictor import get_predictor

        curve = get_predictor().validation_report["robustness_by_symptoms_removed"]
        assert curve[0]["accuracy"] == 1.0
        assert curve[-1]["accuracy"] < 0.5


# ============================================================
# Phase 7: real-world cases that used to produce junk
# ============================================================
class TestRealWorldCases:
    """The reported failures, asserted as properties not as magic answers.

    Expected results are deliberately expressed as *constraints* (what must
    never appear, how much support a top candidate must have) rather than a
    hard-coded condition list, so the production predictor stays generic.
    """

    def _run(self, user_api: ApiClient, symptoms, answers=None):
        res = user_api.post("/api/symptom-assessments", {
            "symptoms": symptoms,
            "answers": answers or ROUTINE_ANSWERS,
        })
        assert res.status_code == 201, res.data[:500]
        return user_api.json(res)["assessment"]["result"]

    # --- the originally reported bug ----------------------------------
    def test_cough_and_throat_irritation_is_not_ranked_as_aids(
        self, user_api: ApiClient
    ):
        """The exact report: AIDS ranked #1 while none of the symptoms fit."""
        result = self._run(user_api,
                           ["cough", "throat_irritation"])

        assert result["status"] == "completed"
        cards = result["condition_cards"]
        assert cards, "expected a ranked result for this presentation"
        top = cards[0]

        # AIDS has zero training rows containing either symptom, so it must
        # not survive the support gate at all.
        assert top["condition"] != "AIDS"
        assert "AIDS" not in [c["condition"] for c in cards]

        # The leading condition must actually account for every symptom.
        # (prediction candidates carry feature keys; cards carry labels)
        top_prediction = result["prediction"]["candidates"][0]
        assert set(top_prediction["supporting_symptoms"]) >= {
            "cough", "throat_irritation"}
        assert top["support"] == "full"
        assert result["prediction"]["symptom_support_fraction"] == 1.0
        # And it must be separated from the runner-up, not a coin flip.
        assert result["prediction"]["uncertainty"]["candidate_count"] <= 5

    def test_a_condition_with_no_support_for_a_symptom_is_excluded(
        self, user_api: ApiClient
    ):
        """No candidate may be shown that never exhibits the input."""
        from backend.ml.evidence import get_evidence
        from backend.ml.predictor import get_predictor

        predictor = get_predictor()
        result = self._run(user_api, ["cough", "throat_irritation"])
        reported = set(result["reported_symptoms"])

        evidence = get_evidence()
        for card in result["condition_cards"]:
            # Every shown condition must contain at least one reported
            # symptom somewhere in its own training rows.
            assert any(evidence.p_given(s, card["condition"]) > 0
                       for s in reported), (
                f"{card['condition']} shown with no support for {reported}")
        assert predictor.n_features == 132

    # --- generic presentations must not fake confidence ---------------
    def test_generic_presentation_is_not_confident(self, user_api: ApiClient):
        """Cough+fever, fever+fatigue and headache+nausea used to all be AIDS."""
        for symptoms in (["cough", "high_fever"],
                         ["high_fever", "fatigue"],
                         ["headache", "nausea"]):
            result = self._run(user_api, symptoms)
            top_names = [c["condition"] for c in result["condition_cards"]]
            assert "AIDS" not in top_names, symptoms

            if result["status"] == "insufficient_information":
                # Abstaining is the honest answer here -- but it must say so.
                reason = result["insufficiency"]
                assert reason["reason"] in {
                    "cannot_distinguish", "symptoms_do_not_cohere",
                    "too_few_symptoms", "no_consistent_condition",
                }
                assert reason["message"]
            else:
                # If we do rank, the leader must explain the input fully.
                assert result["prediction"]["symptom_support_fraction"] > 0.5
                assert result["condition_cards"][0]["support"] == "full"

    # --- safety stays independent of ranking --------------------------
    def test_chest_pain_with_breathlessness_is_escalated_not_ranked(
        self, user_api: ApiClient
    ):
        result = self._run(
            user_api, ["chest_pain", "breathlessness"],
            answers={"severity": "severe", "duration": "today",
                     "trajectory": "getting_worse"},
        )
        assert result["status"] == "escalated"
        assert result["prediction"] is None
        assert result["condition_cards"] == []
        assert result["guidance"] is None
        assert result["escalation"]["actions"]

    # --- inputs that cannot support a result --------------------------
    def test_empty_symptom_input_is_rejected(self, user_api: ApiClient):
        res = user_api.post("/api/symptom-assessments", {
            "symptoms": [], "answers": ROUTINE_ANSWERS,
        })
        assert res.status_code == 422

    def test_single_generic_symptom_abstains(self, user_api: ApiClient):
        """One symptom cannot be corroborated, so nothing is ranked."""
        result = self._run(user_api, ["fatigue"])
        assert result["status"] == "insufficient_information"
        assert result["insufficiency"]["reason"] == "too_few_symptoms"
        # Nothing is presented as a top condition in history either.
        from backend.services.symptom_assessment_service import build_summary
        assert build_summary(result)["top_condition"] is None

    def test_unrelated_symptom_mix_does_not_cohere(self, user_api: ApiClient):
        """Symptoms from different systems must not be forced into one answer."""
        result = self._run(
            user_api, ["cough", "itching", "yellow_urine", "joint_pain"])
        assert result["status"] == "insufficient_information"
        assert result["insufficiency"]["reason"] == "symptoms_do_not_cohere"
        # It must still be honest about how much the best candidate explains.
        assert result["prediction"]["symptom_support_fraction"] <= 0.5

    def test_symptom_the_model_never_saw_is_surfaced(self, user_api: ApiClient):
        """A dead feature (always 0 in training) yields no ranking at all."""
        result = self._run(user_api, ["fluid_overload"])
        assert result["status"] == "insufficient_information"
        assert result["insufficiency"]["reason"] == "no_consistent_condition"
        assert result["condition_cards"] == []

    # --- no false confidence anywhere in the payload ------------------
    def test_payload_never_claims_a_probability_or_a_diagnosis(
        self, user_api: ApiClient
    ):
        import json as _json

        for symptoms in (["cough", "throat_irritation"],
                         ["fatigue"],
                         ["headache", "nausea"]):
            result = self._run(user_api, symptoms)
            blob = _json.dumps(result).lower()

            # No condition may be asserted as something the user has, and no
            # number may be presented as a probability.  The conditional
            # clause handling lives in assert_no_diagnostic_claim: the
            # quoted reference text legitimately says "...if you have
            # dengue", and the required disclaimer talks about the chance
            # that you have a condition.
            from backend.ml.predictor import get_predictor
            conditions = [c.strip().lower()
                          for c in get_predictor().conditions]
            assert_no_diagnostic_claim(blob, (
                "probability of", "definitely have", "confirmed diagnosis",
                "diagnosis is", "you are suffering from", "most likely",
                "most probable", "you probably",
            ), conditions)

            uncertainty = result["prediction"]["uncertainty"]
            assert uncertainty["is_probability"] is False

    def test_contradictory_answers_do_not_crash_or_invent(
        self, user_api: ApiClient
    ):
        """'getting worse' + 'mild' + long duration must still resolve."""
        result = self._run(
            user_api, ["headache", "fatigue", "nausea"],
            answers={"duration": "over_two_weeks", "severity": "mild",
                     "trajectory": "getting_worse", "age_range": "60_plus"},
        )
        assert result["status"] in {"completed", "insufficient_information"}
        assert result["safety"]["decision"] in {"routine", "elevated",
                                                "urgent"}
        assert result["disclaimer"]


# ============================================================
# Phase 6: provenance of the reference text
# ============================================================
class TestSourceProvenance:
    """Every piece of wording on the result page has a stated origin."""

    @pytest.fixture()
    def result(self, user_api: ApiClient) -> dict:
        return run_routine_assessment(user_api)["assessment"]["result"]

    def test_result_carries_a_source_block_with_review_dates(self, result):
        from datetime import date

        sources = result.get("sources")
        assert sources, "the result must say where its wording came from"
        date.fromisoformat(sources["reviewed_on"])  # must be a real date

        files = sources["local_files"]
        assert files, "reference files are loaded, so they must be listed"
        for entry in files:
            assert entry["file"]
            assert entry["used_for"]
            assert entry["attribution"].strip()
            assert entry["limitation"].strip()
            date.fromisoformat(entry["reviewed_on"])

    def test_attribution_is_honest_about_missing_citations(self, result):
        """No file may imply a clinical source it does not have."""
        import json as _json

        for entry in result["sources"]["local_files"]:
            attribution = entry["attribution"].lower()
            # Claiming review or citation we cannot evidence is the failure
            # this test exists to catch.
            for phrase in ("clinically reviewed", "peer-reviewed",
                           "who guideline", "nhs source", "medlineplus"):
                assert phrase not in attribution, (entry["file"], phrase)
            assert entry["file"].endswith((".csv", ".json")) or \
                "Training.csv" in entry["file"]

        blob = _json.dumps(result["sources"]).lower()
        for phrase in ("clinically validated", "medically verified",
                       "peer reviewed by"):
            assert phrase not in blob, phrase

    def test_independent_references_are_checkable_links(self, result):
        from urllib.parse import urlparse

        refs = result["sources"]["independent_references"]
        assert refs
        hosts = set()
        for ref in refs:
            parsed = urlparse(ref["url"])
            assert parsed.scheme == "https"
            hosts.add(parsed.netloc)
            assert ref["name"] and ref["note"]
        # Real, stable public health organisations -- a source list is only
        # useful if the reader can actually go and check it.
        assert hosts <= {"www.who.int", "www.nhs.uk", "medlineplus.gov"}
        # And the page must say plainly where its text did come from, and
        # that nobody has clinically reviewed it.  This used to assert the
        # opposite -- that nothing on the page was taken from the listed
        # organisations -- which stopped being true the moment the
        # unattributed description file was replaced with quoted NHS text.
        note = result["sources"]["note"].lower()
        assert "quoted verbatim from the nhs" in note
        assert "open government licence" in note
        assert "nothing on this page has been clinically reviewed" in note

    def test_condition_cards_name_their_source_files(self, result):
        for card in result["condition_cards"]:
            files = card.get("source_files")
            assert isinstance(files, list), card["condition"]
            for name in files:
                assert name.startswith("datasets/"), name
                assert name.endswith(".csv"), name

    def test_each_card_cites_the_page_it_quoted(self, result):
        """A card that quotes text must say which page it quoted.

        Consistency is the point: a card carrying reference wording has a
        URL, a licence and a copyright line; a card that could not be
        sourced has an empty ``source`` and the built-in "no reference
        description" fallback, rather than borrowing a citation from a page
        about something else.
        """
        from datetime import date

        fallback = "No reference description is available for this condition."
        cited = 0
        for card in result["condition_cards"]:
            source = card.get("source") or {}
            if card["reference_data_available"]:
                cited += 1
                assert source.get("url", "").startswith("https://"), \
                    card["condition"]
                assert "Open Government Licence" in \
                    source.get("license", ""), card["condition"]
                assert source.get("attribution", "").strip(), \
                    card["condition"]
                date.fromisoformat(source["reviewed"])
                assert source.get("name") == "NHS", card["condition"]
                assert source.get("file", "").endswith(".csv")
                # Every row states the section it took the text from, so a
                # reader lands on the sentence rather than the page top.
                assert source.get("section", "").strip(), card["condition"]
            else:
                assert not source.get("url"), card["condition"]
                assert card["description"] == fallback, card["condition"]

        # The routine presentation above covers at least one sourced card;
        # an all-unsourced run would mean the reference file stopped loading.
        assert cited >= 1

    def test_the_one_uncovered_condition_says_so_rather_than_borrowing(
        self,
    ):
        """``Drug Reaction`` has no open-licensed source, so it gets none.

        The failure this guards against is quietly attaching an allergy or
        side-effects page to a label it does not describe.  The correct
        behaviour is the honest empty state.
        """
        from backend.ml.knowledge import get_knowledge

        knowledge = get_knowledge()
        payload = knowledge.condition_payload("Drug Reaction")

        assert payload["has_reference_data"] is False
        assert payload["description"] == \
            "No reference description is available for this condition."
        assert payload["precautions"] == []
        assert payload["lifestyle"] == []
        assert payload["source"] == {}
        assert payload["source_files"] == []

        # And it is the only one of the model's 25 in that state.
        from backend.ml.predictor import get_predictor
        uncovered = [
            name for name in get_predictor().conditions
            if not knowledge.condition_payload(name)["has_reference_data"]
        ]
        assert uncovered == ["Drug Reaction"], uncovered

    def test_source_block_is_still_there_when_we_decline_to_rank(
        self, user_api: ApiClient
    ):
        res = user_api.post("/api/symptom-assessments", {
            "symptoms": ["fatigue"],
            "answers": ROUTINE_ANSWERS,
        })
        result = user_api.json(res)["assessment"]["result"]
        assert result["status"] == "insufficient_information"
        assert result["sources"]["local_files"]


# ============================================================
# 7. The five condition-specific guidance sections
# ============================================================
class TestConditionGuidanceSections:
    """precautions / diet / ayurvedic / medications / lifestyle.

    Each section must be structured (not a bare string), sourced to the
    page it was quoted from, condition-specific, and honest when no
    open-licensed source covers the condition.
    """

    SECTIONS = ("precautions", "diet", "ayurvedic", "medications",
                "lifestyle")

    @pytest.fixture()
    def result(self, user_api: ApiClient) -> dict:
        return run_routine_assessment(user_api)["assessment"]["result"]

    @pytest.fixture()
    def guidance_json(self) -> dict:
        import json as _json
        from pathlib import Path
        path = (Path(__file__).resolve().parents[2]
                / "datasets" / "reference" / "guidance.json")
        return _json.loads(path.read_text(encoding="utf-8"))

    def test_every_section_is_a_structured_object(self, result):
        guidance = result["guidance"]
        for key in self.SECTIONS:
            section = guidance[key]
            assert isinstance(section, dict), key
            assert set(section) >= {"available", "items", "source", "note"}, \
                key
            assert isinstance(section["available"], bool), key
            assert isinstance(section["items"], list), key
            if not section["available"]:
                # The honest empty state always explains itself.
                assert section["items"] == [], key
                assert section["source"] == {}, key
                assert section["note"], key

    def test_sections_carry_the_condition_they_describe(
        self, result, guidance_json
    ):
        condition = result["guidance"]["condition"]
        assert condition
        record = guidance_json[condition]
        for key in self.SECTIONS:
            section = result["guidance"][key]
            assert section["available"] == record[key]["available"], key
            assert len(section["items"]) == len(record[key]["items"]), key

    def test_available_sections_cite_the_page_they_quoted(self, result):
        cited = 0
        for key in self.SECTIONS:
            section = result["guidance"][key]
            if not section["available"] or not section["items"]:
                continue
            cited += 1
            source = section["source"]
            assert source.get("name"), key
            assert source.get("url", "").startswith("https://"), key
            assert source.get("license"), key
            assert source.get("attribution"), key
            if key == "ayurvedic":
                assert "nccih.nih.gov" in source["url"], key
                assert "public domain" in source["license"].lower(), key
            else:
                assert "Open Government Licence" in source["license"], key
        assert cited >= 1

    def test_every_condition_gets_an_honest_state_for_every_section(
        self, guidance_json
    ):
        from backend.ml.knowledge import get_knowledge

        knowledge = get_knowledge()
        conditions = [k for k in guidance_json if k != "_meta"]
        assert len(conditions) == 25
        counted = {key: {"yes": 0, "none": 0, "no": 0}
                   for key in self.SECTIONS}
        for condition in conditions:
            sections = knowledge.guidance_sections(condition)
            for key in self.SECTIONS:
                section = sections[key]
                if not section["available"]:
                    counted[key]["no"] += 1
                    assert section["note"], (condition, key)
                elif section["items"]:
                    counted[key]["yes"] += 1
                else:
                    counted[key]["none"] += 1
                    assert section["note"], (condition, key)
        # Every section is covered somewhere, and no section is empty
        # everywhere: an all-unavailable run would mean the file stopped
        # loading.
        for key, numbers in counted.items():
            assert numbers["yes"] >= 1, (key, numbers)

    def test_uncovered_condition_gets_no_guidance_from_another_page(
        self, guidance_json
    ):
        """``Drug Reaction`` has no source, so all five sections decline."""
        from backend.ml.knowledge import get_knowledge

        sections = get_knowledge().guidance_sections("Drug Reaction")
        for key in self.SECTIONS:
            assert sections[key]["available"] is False, key
            assert sections[key]["items"] == [], key
            assert sections[key]["source"] == {}, key
            assert sections[key]["note"], key

    def test_guidance_quotes_are_the_extract_strings(self, result,
                                                      guidance_json):
        """Re-check the built file against the extracts it came from.

        A build step is only trustworthy if its output can be traced back
        to the harvest.  Every displayed string must appear in the extract
        named in the section's methodology.
        """
        import json as _json
        import re as _re
        import unicodedata
        from pathlib import Path

        ref = Path(__file__).resolve().parents[2] / "datasets" / "reference"

        def norm(text: str) -> str:
            text = unicodedata.normalize("NFKC", str(text))
            return _re.sub(r"\s+", " ", text).replace("\u00a0", " ").strip()

        def strings(obj):
            if isinstance(obj, str):
                yield obj
            elif isinstance(obj, dict):
                for value in obj.values():
                    yield from strings(value)
            elif isinstance(obj, list):
                for value in obj:
                    yield from strings(value)

        # Parsed, not read as raw text: the extracts are written with
        # ensure_ascii=True, so a raw-text haystack would contain "\u2019"
        # escape sequences instead of the characters they stand for.
        names = {
            "precautions": "source_extracts.json",
            "lifestyle": "source_extracts.json",
            "diet": "source_extracts_diet.json",
            "ayurvedic": "source_extracts_herbs.json",
            "medications": "source_extracts_medicines.json",
        }
        extracts = {
            key: {norm(s) for s in strings(
                _json.loads((ref / name).read_text(encoding="utf-8")))}
            for key, name in names.items()
        }

        condition = result["guidance"]["condition"]
        record = guidance_json[condition]
        checked = 0
        for key in self.SECTIONS:
            section = record[key]
            if not section["available"]:
                continue
            for item in section["items"]:
                if isinstance(item, dict):
                    texts = [v for key_name, v in item.items()
                             if (key_name == "text"
                                 or key_name.endswith("_verbatim")) and v]
                else:
                    texts = [item]
                for text in texts:
                    checked += 1
                    assert norm(text) in extracts[key], (condition, key, text)
            for field in ("note",):
                if section.get(field) and section["items"]:
                    assert norm(section[field]) in extracts[key], \
                        (condition, key)
        assert checked >= 1

    def test_medicine_items_are_names_purposes_and_warnings_only(
        self, result
    ):
        """No dose, no direction: purpose and warning wording only."""
        import re as _re

        section = result["guidance"]["medications"]
        assert "not a recommendation" in section["never_a_prescription"]
        for item in section["items"]:
            assert item["name"].strip(), item
            assert (item["purpose_verbatim"].strip()
                    or item["warnings_verbatim"].strip()), item
            for value in item.values():
                if not isinstance(value, str):
                    continue
                assert not _re.search(
                    r"\b\d+\s?(?:mg|mcg|ml|tablets?|pills?|capsules?)\b",
                    value, _re.IGNORECASE), value

    def test_herb_items_name_their_page_and_evidence_class(self, result):
        section = result["guidance"]["ayurvedic"]
        if not section["available"]:
            return
        vocabulary = set(section["evidence_class_vocabulary"])
        for item in section["items"]:
            assert item["herb"]
            assert item["evidence_class"] in vocabulary
            assert item["source_url"].startswith("https://www.nccih.nih.gov/")
            # Traditional use must never be presented as effectiveness.
            if item["evidence_class"] == "traditional_use_only":
                assert item["evidence_verbatim"]


class TestPersistenceColumnWidths:
    """PostgreSQL enforces VARCHAR lengths; SQLite does not.

    A column declared narrower than the longest value it can hold passes
    every local test and then fails in production on INSERT with
    ``StringDataRightTruncation`` -- which is what happened to
    ``symptom_assessments.status`` once the service began writing
    ``insufficient_information`` (24 characters) into a ``String(20)``
    column.  These assertions check the declared widths directly, since no
    SQLite-backed test can ever catch the mismatch.
    """

    def test_status_column_fits_every_status_value(self):
        from backend.models.symptom_assessment import (
            SymptomAssessment, SymptomAssessmentStatus, OUTCOME_CHOICES,
        )

        status_length = SymptomAssessment.__table__.c.status.type.length
        assert status_length is not None, "status column has no length"
        for value in (
            SymptomAssessmentStatus.COMPLETED,
            SymptomAssessmentStatus.ESCALATED,
            "insufficient_information",  # set by symptom_assessment_service
        ):
            assert len(value) <= status_length, (value, status_length)

        outcome_length = SymptomAssessment.__table__.c.outcome.type.length
        for value in OUTCOME_CHOICES:
            assert len(value) <= outcome_length, (value, outcome_length)

    def test_existing_postgres_column_is_widened_at_startup(self):
        """The widening step must be wired into init_db, not just defined."""
        import inspect as _inspect

        from backend import database

        source = _inspect.getsource(database.init_db)
        assert "_ensure_varchar_length" in source
        # On SQLite (and on a database that does not have the table yet) it
        # must be a harmless no-op.
        database._ensure_varchar_length("symptom_assessments", "status", 40)
