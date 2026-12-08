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
        assert len(body["known_conditions"]) == 41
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
            "symptoms": ["bloody_stool", "abdominal_pain", "fatigue",
                         "weight_loss"],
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

        frame = pd.read_csv("Training.csv")
        columns = [c for c in frame.columns if c != "prognosis"]
        assert get_predictor().feature_names == columns

    def test_real_training_row_round_trips_to_its_own_label(self):
        """Proves symptom->feature->class->name mapping end to end.

        Two properties, both checked on real ``Training.csv`` rows:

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
        frame = pd.read_csv("Training.csv")
        columns = [c for c in frame.columns if c != "prognosis"]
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
            truth = frame.iloc[i]["prognosis"]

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

    def test_abstention_never_loses_the_true_label(self):
        """When we decline to rank, the label must still be on the list."""
        from backend.ml.predictor import get_predictor

        predictor = get_predictor()
        frame = pd.read_csv("Training.csv")
        columns = [c for c in frame.columns if c != "prognosis"]
        rng = np.random.default_rng(7)
        rows = rng.choice(len(frame), 200, replace=False)

        abstained = 0
        for i in rows:
            keys = [columns[j]
                    for j in np.flatnonzero(frame.iloc[i][columns].values)]
            prediction = predictor.predict(keys)
            if prediction["prediction_status"] == "ok":
                continue
            abstained += 1
            names = [c["condition"] for c in prediction["candidates"]]
            assert frame.iloc[i]["prognosis"] in names, (
                "an abstention dropped the correct label from the list")
            # An abstention must always explain itself.
            reason = prediction["insufficiency"]
            assert reason and reason["reason"] and reason["message"]
        assert abstained > 0, "sample contained no abstentions to check"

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
        assert model_info["n_conditions"] == 41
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
        """No drug names, and no medication section at all."""
        import json as _json

        guidance = result["guidance"]
        assert "medications" not in guidance
        # The only mention of medicine is the safety disclaimer.
        assert "Never stop a prescribed medicine" in guidance["ayurvedic"][
            "disclaimer"]

        from backend.ml.knowledge import get_knowledge
        # The knowledge layer must not even load the drug dataset.
        assert not hasattr(get_knowledge(), "_medications")

        serialised = _json.dumps(guidance).lower()
        for drug in ("fluconazole", "terbinafine", "epinephrine",
                     "corticosteroids", "metformin", "amoxicillin"):
            assert drug not in serialised, drug

    def test_guidance_does_not_claim_to_cure(self, result):
        import json as _json

        serialised = _json.dumps(
            {"guidance": result["guidance"],
             "cards": result["condition_cards"],
             "disclaimer": result["disclaimer"]}).lower()
        for phrase in ("you have ", "definitely have", "confirmed diagnosis",
                       "will cure", "cures ", "guaranteed"):
            assert phrase not in serialised, phrase

    def test_ayurvedic_section_is_optional_and_disclaimed(self, result):
        ayurvedic = result["guidance"]["ayurvedic"]
        if ayurvedic["included"]:
            assert "not been shown" in ayurvedic["disclaimer"]
            assert "Never stop a prescribed medicine" in ayurvedic["disclaimer"]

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
        from backend.ml.predictor import get_predictor

        report = get_predictor().validation_report
        assert report["random_split_accuracy_is_invalid"] is True
        leakage = report["leakage"]
        assert leakage["rows"] == 4920
        assert leakage["unique_feature_vectors"] < 400
        assert leakage["duplicate_rows"] > 4000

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

        from backend.ml.predictor import get_predictor
        conditions = [c.strip().lower()
                      for c in get_predictor().conditions]

        for symptoms in (["cough", "throat_irritation"],
                         ["fatigue"],
                         ["headache", "nausea"]):
            result = self._run(user_api, symptoms)
            blob = _json.dumps(result).lower()

            for phrase in ("probability of", "definitely have",
                           "confirmed diagnosis", "diagnosis is",
                           "you are suffering from", "most likely",
                           "most probable", "you probably"):
                assert phrase not in blob, (symptoms, phrase)

            # No condition may be asserted as something the user has.
            # ("you have any allergies?" and the required "chance that you
            # have a condition" disclaimer are legitimate, hence matching
            # on the condition name rather than the bare phrase.)
            for name in conditions:
                assert f"you have {name}" not in blob, (symptoms, name)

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
            assert entry["file"].endswith(".csv") or "Training.csv" in \
                entry["file"]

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
        # And the page must say plainly that they did not supply its text.
        note = result["sources"]["note"].lower()
        assert "nothing on this page was taken from them" in note

    def test_condition_cards_name_their_source_files(self, result):
        for card in result["condition_cards"]:
            files = card.get("source_files")
            assert isinstance(files, list), card["condition"]
            for name in files:
                assert name.startswith("datasets/"), name
                assert name.endswith(".csv"), name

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
