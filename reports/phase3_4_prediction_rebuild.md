# Phase 3–4 — Prediction Rebuild (Evidence Layer + Relevance Gates)

This report describes the replacement ranking logic and the validation/relevance
layer that sits in front of it. It is the *architecture* half of the rebuild;
the measured behaviour is in `phase5_validation.md` and the end-to-end
verification is in `phase8_final_report.md`.

## 1. Why the old ranking could not be patched

The SVC (`models/svc.pkl`, linear, `probability=False`, 132 features, 41
classes) scores an input by `decision_function`. On the sparse inputs users
actually enter (1–4 symptoms) the decision values are dominated by **class
bias**, not by symptom evidence — an empty input still produces AIDS 40.3 /
Acne 39.3 / Allergy 38.3 (alphabetical OVO bias, see
`phase1_pipeline_audit.md` §Finding 3–4).

Three facts ruled out "just retrain it":

| Fact | Consequence |
|---|---|
| 4920 rows contain only **304 unique symptom vectors** (4616 duplicates) | A retrained model would learn the same constructed patterns |
| Grouped leakage-free CV still scores **1.000** top-1 / macro-F1 | The file is synthetic/constructed, not observed patient data |
| `shape_fit_`=3444, no `Testing.csv` | The original hold-out is irrecoverable; nothing independent to re-score against |

So the fix is **not** a better classifier. It is a layer that decides *when the
data supports saying anything at all*, and otherwise declines.

## 2. Architecture

```
reported symptoms
      │
      ├─► safety screen  ── emergency ──► status=escalated (no prediction at all)
      │
      ▼
evidence layer (backend/ml/evidence.py, built from Training.csv)
      │   counts P(s|c), P(s), log-lift per (symptom, condition)
      │   gate A: condition must exhibit ≥1 reported symptom   (support)
      │   gate B: total score > 0                              (enrichment)
      ▼
ranking by summed log-lift, ties broken by the SVC decision value
      │
      ▼
abstention policy (backend/ml/predictor.py)
      │   4 reason codes → status=insufficient_information
      ▼
status=completed  ──►  cards / guidance / summary / history
```

**Separation of concerns (P6):** the model only ever proposes *candidates*;
symptom relevance comes from the evidence layer; plain-English reference text
comes from `knowledge.py` (with provenance, see §6); care guidance is built by
`build_care_guidance` independently of ranking; safety screening short-circuits
before any of it runs; the AI explanation can only restate what is already in
the payload.

## 3. The evidence layer — `backend/ml/evidence.py`

Built by `python -m backend.ml.evidence --build` into
`models/evidence_stats.json` (4920 rows × 132 features × 41 classes, plus the
per-row symptom-count distribution: min 3, median 6, max 17).

* `p_symptom(s)` — how common a symptom is across all rows.
* `p_given(s, c)` — how often a condition's own rows contain the symptom.
* `log_lift(s, c)` = `ln P(s|c) / P(s)` — how much more the symptom says
  about *this* condition than about the dataset in general. Uninformative
  symptoms (fatigue: 17 of 41 classes) score near zero; discriminative ones
  (`patches_in_throat`, `yellow_urine`: 1 of 41) score high.
* `evaluate(reported)` returns, per surviving condition: `score`,
  `matched`, `unexplained` (reported but never present in that condition's
  rows), plus two diagnostic lists — `excluded_no_support` (conditions that
  never exhibit any reported symptom) and `excluded_no_enrichment`.
* `common_symptoms(c)` uses `COMMON_SYMPTOM_SHARE = 0.6`, deliberately the same
  cut-off `predictor._load_typical_symptoms` has always used, so "common
  symptoms" and "missing symptoms" can never disagree on a card.

**Unreported symptoms contribute nothing.** Absence in the input is unknown,
not negative — there is no penalty for not reporting a symptom.

## 4. Abstention policy — `backend/ml/predictor.py`

Every condition below is a logical consequence of the data, not a tuned
overlap cut-off, and none of them is a clinical threshold:

| Reason code | Trigger | Why it is data-derived |
|---|---|---|
| `no_consistent_condition` | 0 conditions survive the gates | Nothing in `Training.csv` ever shows these symptoms |
| `too_few_symptoms` | `len(reported) < MIN_SYMPTOMS_TO_CORROBORATE` (2) | Coherence and discrimination both need ≥2 observations; every training row carries ≥3 (`symptoms_per_row_min`) |
| `symptoms_do_not_cohere` | top candidate's `support_fraction ≤ MIN_SUPPORT_FRACTION` (0.5) | Every training row is fully explained by its own label, so a leader explaining half the input matches no training example |
| `cannot_distinguish` | margin to runner-up `< DECISIVE_MARGIN` (`ln 2`) | The top two are less than a factor of 2 apart; naming one would present a coin-flip as a result |

When triggered, the response keeps `status=insufficient_information` and still
carries:

* the conditions that *are* consistent with the report, labelled
  `is_ranked: false` / badge "Consistent, not ranked" (never ordered by
  likelihood, `top_condition` stays `null` in history);
* `insufficiency.message` — plain-English reason;
* `insufficiency.suggested_symptoms` — the symptoms that would split the
  surviving candidates most evenly, **asked neutrally**, never asserted;
* full safety verdict, care guidance, urgent-care triggers, disclaimer.

Escalation is untouched and independent: an emergency red flag returns
`status=escalated` with no prediction regardless of ranking.

## 5. Relevance layer (per candidate)

Each candidate now carries:

| Field | Meaning |
|---|---|
| `support` | `full` (explains every reported symptom) / `partial` |
| `support_fraction` | share of reported symptoms the condition accounts for |
| `supporting_symptoms` | reported **and** present in this condition's rows |
| `not_matching_symptoms` | reported but **never** present in its rows — a real conflict, surfaced, not hidden |
| `missing_symptoms` / `missing_count` | its common symptoms you did not report |
| `coverage` | how much of its usual pattern you reported |
| `model_score` / `model_rank` | SVC decision value, kept for audit only |

**The SVC decision values are preserved but quarantined.** They live under
`prediction.model_context.decision_scores` with an explicit note, they are
never called probabilities, and they can only break ties *after* the evidence
gates have accepted a condition — they can never promote a condition past a
gate.

**Uncertainty** is qualitative: `stability` (leave-one-symptom-out survival of
the evidence ranking), `coverage`, `information_level`
(limited/moderate/good), `is_probability: false`. The note in the payload
states in words that none of these is the chance of having a condition.

## 6. Reference text and provenance (P6)

`backend/ml/knowledge.py` now ships `SOURCE_CATALOG`: for every CSV that
supplies displayed wording — `file`, `used_for`, `attribution`,
`reviewed_on` (2026-12-08), `limitation`. Attribution is recorded honestly:
these files carry **no author, citation, licence or version** in this
repository, and the block says so rather than implying clinical sourcing.

`result.sources` additionally lists three independent organisations (WHO, NHS,
MedlinePlus) as top-level, checkable links, explicitly labelled *"nothing on
this page was taken from them"*. `condition_payload()` returns `source_files`
so each card names the files behind its own text.

`datasets/medications.csv` remains unloaded (prescribing), and
`workout_df.csv` remains surfaced only as lifestyle text.

## 7. Code changes

| File | Change |
|---|---|
| `backend/ml/evidence.py` | **new** — association stats, log-lift, gates, `evaluate()`, CLI `--build` |
| `models/evidence_stats.json` | **new** — generated counts (rebuildable) |
| `backend/ml/predictor.py` | `predict()` rewritten: evidence ranking, 4 abstention reasons, support/relevance fields, model scores quarantined; `_leave_one_out_stability` → `_evidence_stability` |
| `backend/services/symptom_assessment_service.py` | status wiring (`completed` / `insufficient_information` / `escalated`), `is_ranked` cards, guidance for no-candidate and abstained runs, `top_condition` suppressed on abstention, `sources` attached |
| `backend/ml/knowledge.py` | `SOURCE_CATALOG`, `sources()`, `condition_sources()`, `source_files` per payload |
| `backend/main.py` | explanation prompt gets `status` + `why_no_ranking`; forbidden to call an abstention a ranked result |
| `frontend/src/lib/symptomApi.ts` | types: `Insufficiency`, `is_ranked`, `support`, `sources`, status union |
| `frontend/src/pages/SymptomResultPage.tsx` | abstention banner, unranked card treatment, `SourcesSection`, escalation-vs-abstention bug fixed |
| `frontend/src/pages/SymptomHistoryPage.tsx`, `DashboardPage.tsx` | "Not enough to rank" badge; abstention no longer rendered as a safety stop |
| `backend/tests/test_symptom_assessment.py` | Phase 7 real-world cases + provenance tests |

## 8. What this does *not* establish

The gates are **not** clinical validation. `support_fraction`, `DECISIVE_MARGIN`
and `MIN_SYMPTOMS_TO_CORROBORATE` are properties of a constructed CSV, not of
medicine; they are documented as such, they are visible in the payload, and
they are never described to the user as accuracy. Clinical accuracy cannot be
established without an independent, clinically sourced dataset — see
`phase2_dataset_quality.md` §2.9 and `phase8_final_report.md` §8.
