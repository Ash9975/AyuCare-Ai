"""Assessment feature tests: bank, scoring, persistence, plan, safety.

Covers the backend half of the acceptance list.  Layout/responsive checks and
the end-to-end browser flow live in the Playwright suite; everything that can
be asserted without a browser is asserted here.
"""
from __future__ import annotations

import pytest

from backend.services import assessment_service as svc
from backend.services.assessment_service import (
    get_question_bank,
    normalize_percentages,
    score_assessment,
    generate_plan,
    DISCLAIMER,
    METHODOLOGY,
    PRAKRITI_MIN_COMPLETION,
    VIKRITI_MIN_COMPLETION,
)
from conftest import (
    ApiClient,
    full_answers,
    prakriti_answers,
    vikriti_answers,
)

PRAKRITI_IDS = list(range(1, 13))
VIKRITI_IDS = list(range(101, 131))


# ============================================================
# 1. Question bank
# ============================================================
class TestQuestionBank:
    def test_bank_shape(self):
        bank = get_question_bank()
        assert len(bank["prakriti"]) == 12
        assert len(bank["vikriti"]) == 30
        assert bank["counts"]["prakriti"] == 12
        assert bank["counts"]["vikriti"] == 30

    def test_question_ids_are_globally_unique(self):
        """Prakriti 1-12 and Vikriti 101-130 must never collide.

        The flat answer map is {'1': 'a', '101': 'yes'}; a collision would
        silently overwrite one phase's answer with the other's.
        """
        bank = get_question_bank()
        ids = [q["id"] for q in bank["prakriti"] + bank["vikriti"]]
        assert len(ids) == len(set(ids))
        assert set(q["id"] for q in bank["prakriti"]) == set(PRAKRITI_IDS)
        assert set(q["id"] for q in bank["vikriti"]) == set(VIKRITI_IDS)

    def test_every_question_explains_why_it_is_asked(self):
        bank = get_question_bank()
        for q in bank["prakriti"] + bank["vikriti"]:
            assert q["purpose"], f"question {q['id']} has no purpose"
            assert q["essential"] in (True, False)
            assert len(q["options"]) >= 2

    def test_prakriti_weights_always_sum_to_three(self):
        bank = get_question_bank()
        for q in bank["prakriti"]:
            for option in q["options"]:
                assert sum(option["weights"].values()) == 3, (
                    f"q{q['id']} option {option['id']} weights do not sum to 3"
                )

    def test_skippable_questions_exist_and_are_labelled(self):
        bank = get_question_bank()
        skippable = [
            q for q in bank["prakriti"] + bank["vikriti"]
            if not q["essential"]
        ]
        assert len(skippable) == 7, "expected exactly 7 skippable questions"
        # No Prakriti question may be skippable: it drives the constitution.
        assert all(q["phase"] == "vikriti" for q in skippable)

    def test_completion_criteria_are_advertised(self):
        bank = get_question_bank()
        criteria = bank["completion_criteria"]
        assert criteria["total_questions"] == 42
        assert criteria["required_questions"] == 35
        assert criteria["skippable_questions"] == 7
        assert criteria["min_prakriti_pct"] == int(PRAKRITI_MIN_COMPLETION * 100)
        assert criteria["min_vikriti_pct"] == int(VIKRITI_MIN_COMPLETION * 100)
        assert criteria["rule"]

    def test_methodology_and_disclaimer_are_published(self):
        bank = get_question_bank()
        assert bank["disclaimer"] == DISCLAIMER
        assert set(METHODOLOGY).issubset(set(bank["methodology"]))
        assert "not a clinical diagnosis" in bank["disclaimer"].lower()

    def test_served_over_both_endpoints(self, api: ApiClient):
        for path in ("/api/assessment/questions",
                     "/api/wellness/dosha/questions"):
            res = api.get(path)
            assert res.status_code == 200, path
            body = api.json(res)
            assert len(body["prakriti"]) == 12
            assert len(body["vikriti"]) == 30


# ============================================================
# 2. Deterministic scoring (no HTTP, no LLM)
# ============================================================
class TestScoring:
    def test_all_vata_answers_score_100_0_0(self):
        result = score_assessment(prakriti_answers("a"))
        p = result["prakriti"]
        assert p["scores"] == {"vata": 100, "pitta": 0, "kapha": 0}
        assert p["dominant"] == "vata"
        assert p["sufficient"] is True

    def test_all_balanced_answers_are_not_a_fake_dominance(self):
        result = score_assessment(prakriti_answers("d"))
        p = result["prakriti"]
        assert sum(p["scores"].values()) == 100
        assert p["confidence"]["is_balanced"] is True

    @pytest.mark.parametrize("choice", ["a", "b", "c", "d"])
    def test_percentages_always_sum_to_exactly_100(self, choice):
        """Independent rounding used to produce 99 or 101.

        Vikriti only normalises when there is something to normalise: an
        all-'No' set is 0/0/0 on purpose (``no_imbalance_detected``), never a
        fake 33/33/34 split.
        """
        result = score_assessment(full_answers(choice, yes_ids=[101, 102]))
        assert sum(result["prakriti"]["scores"].values()) == 100
        assert sum(result["vikriti"]["scores"].values()) == 100

        clean = score_assessment(full_answers(choice, yes_ids=[]))
        assert sum(clean["prakriti"]["scores"].values()) == 100
        assert clean["vikriti"]["scores"] == {"vata": 0, "pitta": 0, "kapha": 0}

    def test_normalize_percentages_largest_remainder(self):
        assert normalize_percentages({"vata": 1, "pitta": 1, "kapha": 1}) == {
            "vata": 34, "pitta": 33, "kapha": 33,
        }
        assert sum(normalize_percentages(
            {"vata": 33.3, "pitta": 33.3, "kapha": 33.4}
        ).values()) == 100

    def test_incomplete_answer_set_is_flagged_preliminary(self):
        answers = full_answers("a")           # all 30 Vikriti answered
        for qid in range(6, 13):              # but only 5 of 12 Prakriti
            answers.pop(str(qid))
        result = score_assessment(answers)

        assert result["preliminary"] is True
        assert result["sufficient"] is False
        assert result["prakriti"]["sufficient"] is False
        assert len(result["needs_more_info"]) == 7, (
            "the 7 unanswered Prakriti questions are the missing essentials"
        )
        # A preliminary result must still say which dosha is leading, but it
        # must not claim confidence.
        assert result["prakriti"]["dominant"] == "vata"
        assert result["prakriti"]["confidence"]["label"] in ("low", "medium")

    def test_skipped_optional_questions_do_not_block_a_final_result(self):
        """7 skippable questions may be blank and the result is still final."""
        answers = prakriti_answers("a")
        answers.update(vikriti_answers([101]))
        for optional in (103, 109, 113, 117, 126, 127, 130):
            answers.pop(str(optional))

        result = score_assessment(answers)
        assert result["preliminary"] is False
        assert result["sufficient"] is True
        assert len(result["optional_missing"]) == 7
        assert result["needs_more_info"] == []

    def test_contributions_map_each_answer_to_its_question(self):
        answers = full_answers("b", yes_ids=[101, 106])
        result = score_assessment(answers, notes={"1": "Both parents are Pitta."})

        p = result["prakriti"]
        assert len(p["contributions"]) == 12
        assert {c["question_id"] for c in p["contributions"]} == set(PRAKRITI_IDS)
        for c in p["contributions"]:
            assert c["answer_id"] == answers[str(c["question_id"])]
            assert c["answer_text"]
            assert c["question"]
        assert p["contributions"][0]["note"] == "Both parents are Pitta."

        v = result["vikriti"]
        yes_contributions = {c["question_id"] for c in v["contributions"]}
        assert yes_contributions == {101, 106}, (
            "only 'yes' answers may contribute imbalance points"
        )

    def test_prakriti_and_vikriti_are_reported_separately(self):
        # Strong Vata constitution but a Pitta current state.
        answers = prakriti_answers("a")
        pitta_ids = [qid for qid in VIKRITI_IDS if 111 <= qid <= 119]
        answers.update(vikriti_answers(pitta_ids))
        result = score_assessment(answers)

        assert result["prakriti"]["dominant"] == "vata"
        assert result["vikriti"]["primary_imbalance"] == "pitta"
        assert result["comparison"]["type"] == "different_dosha"
        assert "constitution" in result["comparison"]["text"]
        # The two phases never share a key: answering one cannot move the other.
        assert result["prakriti"]["scores"] != result["vikriti"]["scores"]

    def test_vikriti_all_no_means_no_imbalance_not_33_33_34(self):
        result = score_assessment(full_answers("d", yes_ids=[]))
        v = result["vikriti"]
        assert v["no_imbalance_detected"] is True
        assert v["primary_imbalance"] is None
        assert v["contributions"] == []
        assert v["yes_count"] == 0

    def test_vikriti_severity_weighting(self):
        """A moderate 'yes' must outweigh a mild one for the same dosha."""
        # 101 = vata/mild, 102 = vata/moderate (see _VIKRITI_RAW).
        mild = score_assessment(full_answers("d", yes_ids=[101]))
        moderate = score_assessment(full_answers("d", yes_ids=[102]))

        mild_total = sum(mild["vikriti"]["points"].values())
        moderate_total = sum(moderate["vikriti"]["points"].values())
        assert mild_total == 1
        assert moderate_total == 2
        assert moderate_total > mild_total

    def test_vikriti_counts_every_answer_toward_completeness(self):
        """A 'no' adds no points but still counts as answered."""
        answered = score_assessment(full_answers("d", yes_ids=[101]))
        partial = full_answers("d", yes_ids=[101])
        for qid in VIKRITI_IDS[10:]:
            partial.pop(str(qid))
        incomplete = score_assessment(partial)

        assert answered["vikriti"]["answered"] == 30
        assert incomplete["vikriti"]["answered"] == 10
        assert answered["vikriti"]["completeness"] == 1.0
        assert incomplete["vikriti"]["completeness"] < 1.0

    def test_insufficient_vikriti_alone_makes_result_preliminary(self):
        answers = full_answers("a")
        for qid in VIKRITI_IDS[:20]:       # 10 of 30 answered -> below 60%
            answers.pop(str(qid))
        result = score_assessment(answers)
        assert result["preliminary"] is True
        assert result["sufficient"] is False

    def test_scores_are_never_computed_by_an_llm(self):
        """The scorer must be a pure function: same input, same output."""
        first = score_assessment(full_answers("c", yes_ids=[101, 102]))
        second = score_assessment(full_answers("c", yes_ids=[101, 102]))
        assert first == second
        assert first["generated_by"]
        assert "assessment_service" in first["generated_by"] or "rules" in first["generated_by"]

    def test_result_carries_methodology_and_disclaimer(self):
        result = score_assessment(full_answers())
        assert result["methodology"] == METHODOLOGY
        assert result["disclaimer"] == DISCLAIMER
        limitations = result["methodology"]["limitations"].lower()
        assert "not clinically validated" in limitations
        assert "does not diagnose or predict disease" in limitations
        assert "never change them" in limitations, (
            "the prompt must state that the AI can explain but never alter scores"
        )

    def test_never_claims_a_disease(self):
        result = score_assessment(full_answers("a", yes_ids=VIKRITI_IDS))
        blob = (
            result["disclaimer"]
            + " ".join(result["methodology"].values())
            + result["prakriti"]["explanation"]
            + result["vikriti"]["explanation"]
        ).lower()
        for banned in ("diagnosed with", "you have disease", "cure", "treats "):
            assert banned not in blob


# ============================================================
# 3. Rule-based wellness plan
# ============================================================
class TestPlan:
    @pytest.fixture()
    def plan(self):
        answers = full_answers("a", yes_ids=[101, 106, 121, 122])
        return generate_plan(score_assessment(answers), answers)

    def test_plan_is_non_empty_and_every_item_explains_itself(self, plan):
        assert len(plan) >= 6
        for item in plan:
            assert item["reasoning"], f"{item['title']} has no reasoning"
            assert item["title"] and item["description"]
            assert item["priority"] in ("critical", "high", "medium", "low")

    def test_reasoning_quotes_the_actual_answer(self, plan):
        assert any("Because you said" in item["reasoning"] for item in plan)

    def test_plan_never_invents_herbs_or_formulations(self, plan):
        """Herb selection needs an interaction check, so rules never guess."""
        for item in plan:
            assert item["type"] not in ("herb", "formulation", "medicine")

    def test_severe_symptom_triggers_a_referral(self):
        # 120 is the only 'severe' Vikriti item (yellow discoloration).
        answers = full_answers("a", yes_ids=[120])
        plan = generate_plan(score_assessment(answers), answers)
        referrals = [i for i in plan if i["type"] == "referral"]
        assert referrals, "a severe 'yes' must raise a referral"
        assert referrals[0]["priority"] == "critical"
        assert "clinician" in referrals[0]["title"].lower() or \
               "clinician" in referrals[0]["description"].lower()

    def test_no_referral_without_a_severe_answer(self):
        answers = full_answers("a", yes_ids=[101, 102])
        plan = generate_plan(score_assessment(answers), answers)
        assert not [i for i in plan if i["type"] == "referral"]

    def test_plan_can_look_back_at_the_previous_attempt(self):
        answers = full_answers("a", yes_ids=[101])
        result = score_assessment(answers)
        fresh = generate_plan(result, answers)
        compared = generate_plan(result, answers, previous=result)
        assert len(compared) >= len(fresh)
        assert all(i["reasoning"] for i in compared)


# ============================================================
# 4. HTTP API: drafts, completion, persistence, isolation
# ============================================================
class TestAssessmentApi:
    def test_new_user_starts_with_no_assessment(self, user_api: ApiClient):
        res = user_api.get("/api/assessment/latest")
        assert res.status_code == 200
        body = user_api.json(res)
        assert body["draft"] is None
        assert body["latest"] is None
        assert body["completed_count"] == 0

    def test_answers_survive_a_refresh(self, user_api: ApiClient):
        """Draft -> reload from server -> identical answers (refresh case)."""
        answers = prakriti_answers("a")
        for qid in range(6, 13):
            answers.pop(str(qid))

        res = user_api.post("/api/assessment/save", {
            "answers": answers,
            "notes": {"1": "My mother is very Vata."},
            "status": "draft",
        })
        assert res.status_code == 200
        draft_id = user_api.json(res)["assessment"]["id"]

        # Simulated refresh: a brand-new GET with no local state.
        body = user_api.json(user_api.get("/api/assessment/latest"))
        assert body["draft"]["id"] == draft_id
        assert body["draft"]["answers"] == answers
        assert body["draft"]["notes"]["1"] == "My mother is very Vata."

    def test_free_text_notes_are_kept(self, user_api: ApiClient):
        user_api.post("/api/assessment/save", {
            "answers": {"1": "a"},
            "notes": {"1": "   extra context   "},
            "status": "draft",
        })
        body = user_api.json(user_api.get("/api/assessment/latest"))
        assert body["draft"]["notes"]["1"] == "extra context"

    def test_only_one_live_draft_per_user(self, user_api: ApiClient):
        first = user_api.json(user_api.post("/api/assessment/save", {
            "answers": {"1": "a"}, "status": "draft",
        }))["assessment"]["id"]
        second = user_api.json(user_api.post("/api/assessment/save", {
            "answers": {"1": "b"}, "status": "draft",
        }))["assessment"]["id"]
        assert first == second, "a second draft forked the state"

    def test_back_and_edit_updates_the_same_attempt(self, user_api: ApiClient):
        answers = full_answers("a")
        created = user_api.json(user_api.post("/api/assessment/save", {
            "answers": answers, "status": "completed",
        }))["assessment"]["id"]

        edited = dict(answers)
        edited["1"] = "c"
        res = user_api.post("/api/assessment/save", {
            "answers": edited, "status": "completed", "assessment_id": created,
        })
        assert res.status_code == 201
        body = user_api.json(res)
        assert body["assessment"]["id"] == created
        assert body["assessment"]["answers"]["1"] == "c"
        # 11 Vata answers + 1 Kapha: dominant stays Vata, but Kapha now scores.
        assert body["scores"]["prakriti"]["dominant"] == "vata"
        assert body["scores"]["prakriti"]["scores"]["kapha"] > 0
        assert body["scores"]["prakriti"]["scores"]["vata"] < 100
        edited_contribution = next(
            c for c in body["scores"]["prakriti"]["contributions"]
            if c["question_id"] == 1
        )
        assert edited_contribution["answer_id"] == "c"

        history = user_api.json(user_api.get("/api/assessment/history"))
        assert history["total"] == 1, "editing must not create a second attempt"

    def test_full_questionnaire_produces_a_final_result(self, user_api: ApiClient):
        res = user_api.post("/api/assessment/save", {
            "answers": full_answers("a", yes_ids=[101, 106, 121]),
            "status": "completed",
        })
        assert res.status_code == 201
        body = user_api.json(res)
        result = body["scores"]

        assert result["preliminary"] is False
        assert result["sufficient"] is True
        assert result["totals"]["answered"] == 42
        assert result["totals"]["total"] == 42
        assert body["assessment"]["completeness"] == "final"
        assert body["assessment"]["completed_at"] is not None
        assert len(body["plan"]) >= 6

    def test_partial_completion_is_marked_preliminary(self, user_api: ApiClient):
        answers = prakriti_answers("a")
        for qid in range(6, 13):
            answers.pop(str(qid))
        res = user_api.post("/api/assessment/save", {
            "answers": answers, "status": "completed",
        })
        body = user_api.json(res)
        assert res.status_code == 201
        assert body["assessment"]["completeness"] == "preliminary"
        assert body["scores"]["preliminary"] is True
        assert body["scores"]["needs_more_info"]

    def test_unknown_answers_are_dropped_not_stored(self, user_api: ApiClient):
        res = user_api.post("/api/assessment/save", {
            "answers": {"1": "not-an-option", "999": "x", "2": "a"},
            "status": "draft",
        })
        assert res.status_code == 200
        body = user_api.json(res)
        assert body["dropped_answers"] >= 1
        stored = body["assessment"]["answers"]
        assert "999" not in stored
        assert stored.get("1") is None
        assert stored["2"] == "a"

    def test_completing_consumes_the_draft(self, user_api: ApiClient):
        """Finishing must leave NO stale draft behind.

        Before this, completion created a brand-new row while the mirrored
        draft survived -- the next visit resumed a half-done questionnaire
        instead of showing the welcome screen.
        """
        user_api.post("/api/assessment/save", {
            "answers": prakriti_answers("a"), "status": "draft",
        })
        res = user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })
        assert res.status_code == 201
        completed_id = user_api.json(res)["assessment"]["id"]

        latest = user_api.json(user_api.get("/api/assessment/latest"))
        assert latest["draft"] is None, "a draft outlived its own completion"
        assert latest["latest"]["id"] == completed_id
        assert latest["completed_count"] == 1

    def test_invalid_status_is_rejected(self, user_api: ApiClient):
        res = user_api.post("/api/assessment/save", {
            "answers": {}, "status": "banana",
        })
        assert res.status_code == 400

    def test_save_requires_authentication(self, api: ApiClient):
        res = api.post("/api/assessment/save", {
            "answers": {}, "status": "draft",
        })
        assert res.status_code == 401

    def test_completed_assessment_is_stored_in_sqlite(self, user_api: ApiClient):
        from backend.database import SessionLocal
        from backend.models import Assessment, AssessmentStatus

        res = user_api.post("/api/assessment/save", {
            "answers": full_answers("b"), "status": "completed",
        })
        assessment_id = user_api.json(res)["assessment"]["id"]

        db = SessionLocal()
        try:
            row = db.query(Assessment).get(assessment_id)
            assert row is not None, "assessment not written to SQLite"
            assert row.status == AssessmentStatus.COMPLETED
            assert len(row.answers) == 42
            assert row.result["prakriti"]["dominant"] == "pitta"
            assert row.plan and len(row.plan) >= 6
            assert row.completeness == "final"
        finally:
            db.close()

    def test_health_profile_is_synced_on_completion(self, user_api: ApiClient):
        user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })
        body = user_api.json(user_api.get("/api/users/me/health-profile"))
        profile = body.get("health_profile") or body
        prakriti = profile.get("prakriti") or {}
        assert prakriti.get("vata") == 100
        assert profile.get("prakriti", {}).get("dominant") in (None, "vata")

    def test_recommendations_are_created_with_reasoning(self, user_api: ApiClient):
        user_api.post("/api/assessment/save", {
            "answers": full_answers("a", yes_ids=[101, 106]),
            "status": "completed",
        })
        body = user_api.json(user_api.get("/api/recommendations?limit=50"))
        rows = body["recommendations"]
        assert rows, "no recommendations were generated"
        assert all(r["reasoning"] for r in rows)
        assert all(r["source"] == "assessment" for r in rows)
        assert all(r["status"] == "active" for r in rows)
        # Safety row is always present; herbs never are.
        assert any(r["type"] == "safety_alert" for r in rows)
        assert not any(r["type"] in ("herb", "formulation") for r in rows)

    def test_retaking_supersedes_the_previous_plan(self, user_api: ApiClient):
        user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })
        first = user_api.json(
            user_api.get("/api/recommendations?limit=50")
        )["recommendations"]

        user_api.post("/api/assessment/save", {
            "answers": full_answers("c"), "status": "completed",
        })
        active = user_api.json(
            user_api.get("/api/recommendations?limit=50")
        )["recommendations"]
        everything = user_api.json(
            user_api.get("/api/recommendations?limit=50&status=all")
        )["recommendations"]

        assert len(everything) > len(active), "old plan was not superseded"
        assert {r["id"] for r in active}.isdisjoint({r["id"] for r in first})
        assert all(r["status"] == "active" for r in active)
        assert any(r["status"] == "superseded" for r in everything)

    def test_history_lists_this_users_attempts_only(
        self, user_api: ApiClient, other_user_api: ApiClient
    ):
        user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })

        mine = user_api.json(user_api.get("/api/assessment/history"))
        assert mine["total"] == 1
        assert mine["assessments"][0]["prakriti"]["dominant"] == "vata"
        # History rows are summaries: they must not leak raw answer payloads.
        assert "answers" not in mine["assessments"][0]

        theirs = other_user_api.json(
            other_user_api.get("/api/assessment/history")
        )
        assert theirs["total"] == 0
        assert their_latest(other_user_api) is None


def their_latest(api: ApiClient):
    return api.json(api.get("/api/assessment/latest")).get("latest")


class TestIsolation:
    def test_users_cannot_read_each_others_assessment(
        self, user_api: ApiClient, other_user_api: ApiClient
    ):
        res = user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })
        assessment_id = user_api.json(res)["assessment"]["id"]

        assert user_api.get(f"/api/assessment/{assessment_id}").status_code == 200
        stolen = other_user_api.get(f"/api/assessment/{assessment_id}")
        assert stolen.status_code == 404, "cross-user read must 404"

    def test_users_do_not_share_recommendations(
        self, user_api: ApiClient, other_user_api: ApiClient
    ):
        user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })
        assert len(user_api.json(
            user_api.get("/api/recommendations?limit=50")
        )["recommendations"]) > 0
        assert other_user_api.json(
            other_user_api.get("/api/recommendations?limit=50")
        )["recommendations"] == []

    def test_suggestions_are_state_aware(
        self, user_api: ApiClient, other_user_api: ApiClient
    ):
        fresh = user_api.json(user_api.get("/api/ai/suggestions"))
        assert fresh["has_completed_assessment"] is False
        assert any(s["id"] == "start_assessment" for s in fresh["suggestions"])

        user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })
        after = user_api.json(user_api.get("/api/ai/suggestions"))
        assert after["has_completed_assessment"] is True
        texts = " ".join(s["text"].lower() for s in after["suggestions"])
        assert "assessment result" in texts
        # New user still sees the start prompt, not the returning-user one.
        other = other_user_api.json(other_user_api.get("/api/ai/suggestions"))
        assert other["has_completed_assessment"] is False

    def test_suggestions_are_plain_sendable_strings(self, user_api: ApiClient):
        body = user_api.json(user_api.get("/api/ai/suggestions"))
        assert 1 <= len(body["suggestions"]) <= 7
        for s in body["suggestions"]:
            assert isinstance(s["text"], str) and s["text"].strip()
            assert s["id"]


# ============================================================
# 5. Chat: prompt contract and provider-failure handling
# ============================================================
class TestChatPrompt:
    @pytest.fixture()
    def prompt(self):
        from backend.main import build_system_prompt
        from backend.models import User
        from backend.models.user import UserRole
        from backend.models.health_profile import HealthProfile

        # Transient (never flushed) objects: column defaults are applied at
        # INSERT, so they must be set explicitly here.
        user = User(name="Test", email="t@example.com", role=UserRole.PATIENT)
        profile = HealthProfile(user_id=1)
        profile.prakriti_assessed_at = None
        profile.vikriti_assessed_at = None
        return build_system_prompt(user, profile)

    def test_concise_answer_contract(self, prompt):
        assert "50-120 words" in prompt
        assert "3-5 short bullet" in prompt
        assert "Answer the question first" in prompt
        assert "Never repeat" in prompt or "never repeat" in prompt.lower()

    def test_no_blanket_disclaimers_and_no_raw_metadata(self, prompt):
        assert "Never paste a\nblanket disclaimer" in prompt or \
               "blanket disclaimer" in prompt
        assert "Never emit JSON" in prompt
        assert "RESPONSE FORMAT" not in prompt, (
            "asking the model for 'content'/'structured_data' fields makes it "
            "print those labels as prose"
        )
        assert "structured_data" not in prompt

    def test_points_to_the_questionnaire_instead_of_interviewing(self, prompt):
        assert "/assessment" in prompt
        assert "own interview" in prompt
        assert "stops early and produces no score" in prompt

    def test_safety_rules_are_present(self, prompt):
        # NB: the prompt wraps lines, so assert on fragments that survive a
        # hard wrap rather than full sentences.
        for required in (
            "Never tell them to start, stop or change a prescribed medicine",
            "emergency care",
            "a clinical diagnosis",
            "unvalidated",
            "Do not explain away real symptoms with a dosha",
        ):
            assert required in prompt, f"missing safety rule: {required}"

    def test_follow_up_chip_protocol_is_declared(self, prompt):
        assert "FOLLOW-UPS:" in prompt
        assert "tappable reply chips" in prompt

    def test_no_scores_are_invented_by_the_prompt(self, prompt):
        """Scores only appear if the profile actually has them."""
        assert "not assessed yet" in prompt


class TestChatFailureHandling:
    def test_chat_requires_auth(self, api: ApiClient):
        res = api.post("/api/ai/chat", {"message": "hello", "stream": False})
        assert res.status_code == 401

    def test_openrouter_outage_returns_502_not_a_fabricated_reply(
        self, user_api: ApiClient, monkeypatch
    ):
        import backend.main as main

        def explode(coro, timeout=None):
            coro.close()          # never awaited -> silence the warning
            raise main.LLMUnavailable("ConnectError")

        monkeypatch.setattr(main, "llm_call", explode)

        res = user_api.post("/api/ai/chat", {
            "message": "What should I eat today?", "stream": False,
        })
        assert res.status_code == 502
        body = user_api.json(res)
        assert body["error"] == "llm_unavailable"
        # No fabricated assistant text, but safety guidance stays available.
        assert "message" in body
        assert body["safety"]["note"]
        assert "content" not in body

    def test_empty_message_is_rejected_without_a_crash(self, user_api: ApiClient):
        res = user_api.post("/api/ai/chat", {"stream": False})
        assert res.status_code == 400

    def test_system_prompt_carries_the_assessment_scores(
        self, user_api: ApiClient
    ):
        """Personalisation: after an assessment the model is told the numbers."""
        from backend.main import build_system_prompt
        from backend.database import SessionLocal
        from backend.models import User, HealthProfile

        user_api.post("/api/assessment/save", {
            "answers": full_answers("a"), "status": "completed",
        })
        user_id = user_api.json(user_api.get("/api/users/me"))["user"]["id"]

        db = SessionLocal()
        try:
            user = db.query(User).filter(User.id == user_id).first()
            profile = db.query(HealthProfile).filter(
                HealthProfile.user_id == user_id
            ).first()
            assert profile is not None, "completion did not create a profile"
            prompt = build_system_prompt(user, profile)
        finally:
            db.close()

        assert "Vata 100%" in prompt
        assert "Prakriti" in prompt and "Vikriti" in prompt
        assert "dominant vata" in prompt.lower()


# ============================================================
# 6. Regression: the rest of the app still works
# ============================================================
class TestNoRegressions:
    @pytest.mark.parametrize("path", [
        "/api/health",
        "/api/assessment/questions",
        "/api/wellness/dosha/questions",
    ])
    def test_public_endpoints_still_answer(self, api: ApiClient, path):
        assert api.get(path).status_code == 200

    def test_login_and_profile_still_work(self, user_api: ApiClient):
        assert user_api.get("/api/users/me").status_code == 200
        assert user_api.get("/api/users/me/health-profile").status_code == 200

    def test_dashboard_aggregates_still_work(self, user_api: ApiClient):
        for path in ("/api/recommendations", "/api/ai/conversations?limit=5"):
            assert user_api.get(path).status_code == 200, path

    def test_profile_writer_no_longer_invents_a_balanced_constitution(self):
        """A zero total used to be written as 33/33/34 with a dominant dosha."""
        from backend.models.health_profile import HealthProfile

        profile = HealthProfile(user_id=999)
        profile.prakriti_vata = 0
        profile.prakriti_pitta = 0
        profile.prakriti_kapha = 0
        profile.vikriti_vata = 0
        profile.vikriti_pitta = 0
        profile.vikriti_kapha = 0

        assert profile.prakriti_type == "none"
        assert profile.vikriti_type == "none"
