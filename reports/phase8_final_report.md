# Phase 8 — Final Deliverable Report: Symptom Assessment Rebuild

Date of this report: **2026-12-08**. Entry point remains `python -m backend.main`.

This is the consolidated deliverable for the symptom-prediction accuracy audit.
Companion reports: `phase1_pipeline_audit.md` (root cause), 
`phase2_dataset_quality.md` (per-disease dataset report), 
`phase5_validation.md` (ML validation), `phase3_4_prediction_rebuild.md`
(revised architecture and code changes).

---

## 1. What was wrong (root cause)

The reported symptom — **AIDS ranked #1 for cough + throat irritation** — was
not a mapping or decoding bug. Feature order, binary encoding and class-label
decoding were all verified correct. The actual causes:

1. **No abstention path.** Any input, including an empty one, produced a
   ranked top condition. Empty input → AIDS 40.3 / Acne 39.3 / Allergy 38.3 —
   alphabetical OVO bias, not evidence.
2. **No symptom-support gate.** AIDS has **zero** training rows containing
   cough, yet it ranked #1 for a cough presentation because class bias
   dominated the decision function on sparse input.
3. **Inputs far outside what the model saw.** Training rows carry 3–17
   symptoms (median 6); no row has ≤2. Users routinely enter 1–4.
4. **Data construction.** 4920 rows → only **304 unique symptom vectors**
   (4616 duplicates), no cited provenance, so accuracy measured on it is not
   clinical accuracy.

Details and measurements: `phase1_pipeline_audit.md`, `phase2_dataset_quality.md`.

## 2. Dataset quality report (summary)

Full report: `phase2_dataset_quality.md` (+ `.json`, script
`backend/ml/audit_phase2_dataset.py`).

* **No provenance anywhere** — no author, citation, licence or version for
  `Training.csv` or the reference CSVs.
* Long-form source (`symtoms_df.csv` = `input.csv`, byte-identical) is
  **truncated to 4 symptoms**; `Training.csv` is authoritative (median 6, max 17).
* Dead feature `fluid_overload` (always 0); **80 of 132** signature features
  occur in exactly one class.
* **0 contradictions** (a property of constructed data, not of real patients).
* 27 of 41 classes have no stable core symptom set; 7 classes share ≥50% of
  their signature with another class (the hepatitis cluster is inseparable).
* Recommended replacement sources are listed (local IRB cohort, MIMIC-IV/III,
  i2b2/n2c2, NHANES, Synthea, citable benchmarks). **No records were invented
  to fill gaps.**

## 3. Model limitations

* SVC, linear, `probability=False` → **no calibrated probabilities exist**.
  Raw decision values are exposed only under `model_context` for audit and are
  never shown as likelihoods.
* `shape_fit_` = 3444 of 4920 rows; the original 30% hold-out cannot be
  recovered (no `Testing.csv`).
* Random 80/20 evaluation is **100% leaked** (984/984 duplicate vectors).
* Even a grouped, leakage-free split scores 1.000 top-1 / macro-F1 — i.e. the
  file is constructed, so this figure is a property of the data, not evidence
  of clinical reliability.
* Incomplete-input curve: 2 symptoms → 0.510, 8 symptoms → 0.948 accuracy.
* Duration, severity and age **are not in the dataset** and are therefore never
  fed to the model; they are used only for safety screening and guidance text.
* The AIDS label's symptom pool is `high_fever`, `muscle_wasting`,
  `patches_in_throat`, `extra_marital_contacts` — a stigmatizing,
  non-clinical feature set (documented, not silently used).

## 4. Revised architecture

See `phase3_4_prediction_rebuild.md` for the full design. In short:

* **Evidence layer** (`backend/ml/evidence.py`): `P(s|c)`, `P(s)`, log-lift
  scoring built from `Training.csv`, with two data-derived gates — a condition
  must *exhibit* at least one reported symptom (support) and must have total
  score > 0 (enrichment).
* **Abstention policy** (`backend/ml/predictor.py`): four reason codes —
  `no_consistent_condition`, `too_few_symptoms`, `symptoms_do_not_cohere`,
  `cannot_distinguish` → `status=insufficient_information`. Consistent
  conditions are returned **unranked** with a plain-English explanation and
  neutral "what would help" suggestions.
* **Relevance layer**: per-candidate `support`, `support_fraction`,
  `supporting` / `not_matching` / `missing` symptoms, `coverage`.
* **Safety stays independent**: emergency red flags short-circuit to
  `status=escalated` with no prediction, before ranking is ever attempted.
* **Separation (P6)**: ML candidate · symptom relevance · reference text (with
  provenance) · care guidance · AI explanation · safety are built by separate
  modules; the AI explanation can only restate the payload.

## 5. Code changes

| Area | Files |
|---|---|
| New ML layer | `backend/ml/evidence.py`, `models/evidence_stats.json` |
| Predictor rewrite | `backend/ml/predictor.py` |
| Orchestration | `backend/services/symptom_assessment_service.py` |
| Provenance | `backend/ml/knowledge.py` (`SOURCE_CATALOG`, `sources()`) |
| API / prompt | `backend/main.py` (status-aware explanation prompt) |
| Frontend | `frontend/src/lib/symptomApi.ts`, `pages/SymptomResultPage.tsx`, `pages/SymptomHistoryPage.tsx`, `pages/DashboardPage.tsx` |
| Tests | `backend/tests/test_symptom_assessment.py` |
| Audit tooling | `backend/ml/audit_phase1_5.py`, `audit_phase2_dataset.py`, `probe_cases.py` |
| E2E | `e2e_journey.py`, `e2e_browser.py` (abstention-panel check added) |
| Reports | `reports/phase1/2/3_4/5/8*` |

**Preserved unchanged:** auth, database, assessment history and comparison,
follow-up/outcome tracking, Prakriti–Vikriti as a secondary non-default
feature, all existing routes and UI flows.

**Deliberately excluded:** `datasets/medications.csv` (would amount to
prescribing). `orchestration_service.py` remains dead code (imports a module
that does not exist) — reported, untouched.

## 6. Validation report

| Suite | Result |
|---|---|
| Backend pytest | **133 passed** (68 pre-existing + 65 symptom) |
| API E2E (`e2e_journey.py`) | **39/39 passed** |
| Browser E2E (`e2e_browser.py`, headless Chrome) | **6/6 passed** — dashboard, wizard, history+progress, result, escalation panel, abstention panel |
| `tsc --noEmit` | exit 0 |
| `npm run build` | success |
| Live OpenRouter explanation | verified: correct framing, no forbidden phrases |

Measured behaviour (600 sampled `Training.csv` rows): **95% ranked**, and of
those **100% top-1 correct**; the true label appeared in the returned top-3
**100%** of the time; all 31 abstentions were `cannot_distinguish`.

**This is not a clinical accuracy figure.** It measures consistency with a
constructed file. Clinical accuracy cannot be established without an
independent, clinically sourced dataset (§8).

## 7. Known failure cases and residual risks

| Case | Behaviour now | Residual risk |
|---|---|---|
| `cough` + `throat_irritation` (original bug) | `completed`, **Common Cold** (score 5.83, support 1.00); 36 conditions incl. AIDS excluded for no support | Reference wording is unattributed |
| `cough` + `itching` + `yellow_urine` + `joint_pain` | `insufficient_information` / `symptoms_do_not_cohere` (best explains 2 of 4) — previously Hepatitis B with false confidence | Still lists Hepatitis B as *consistent, unranked* |
| `fatigue` alone | `too_few_symptoms`, nothing ranked | — |
| `fluid_overload` (dead feature) | `no_consistent_condition`, no cards | — |
| `cough`+`high_fever`, `fever`+`fatigue`, `headache`+`nausea` | non-decisive margins (0.00–0.10) → abstain rather than name a leader | — |
| `chest_pain` + `breathlessness` | **escalated** regardless of severity answers (safety independent of ranking) | — |
| `patches_in_throat` alone / `extra_marital_contacts` | abstains (`too_few_symptoms`) | **AIDS is still shown as the sole unranked consistent condition.** The feature is stigmatizing and non-clinical; it must be removed when the dataset is re-sourced |
| Hepatitis D vs E (9 identical symptoms) | abstains (`cannot_distinguish`, margin 0.16) | The pair is inseparable in this data |
| Random 2-symptom combinations | ~90% abstain as incoherent | Reflects constructed data, not real co-occurrence |

## 8. Clinically-unvalidated limitations — read before use

* Nothing in this system has been clinically validated. There is **no**
  independent patient-level test set, no clinician review, and no regulatory
  clearance of any kind.
* The gates, thresholds and abstention rules are properties of an unattributed
  CSV. They are **not** clinical decision thresholds.
* The reference descriptions, precautions and diet/lifestyle lines carry no
  citation and no clinical review (stated in the product as
  `result.sources`, reviewed 2026-12-08).
* The AI explanation is generated text grounded in the payload; it can be
  wrong in wording even when the payload is right, and it is never a diagnosis.
* The product does not diagnose, does not prescribe, does not claim Ayurveda
  cures disease, and never advises stopping prescribed medication.
* **Do not present any output of this system as a medical opinion.** Safety
  screening is a coarse keyword/answer screen, not triage.

## 9. Manual testing instructions

```powershell
# 1. backend (from repo root)
.\venv\Scripts\python.exe -m pytest -p no:warnings -q      # expect 133 passed

# 2. start the API   → http://127.0.0.1:5000
.\venv\Scripts\python.exe -m backend.main

# 3. frontend dev server (in frontend/) → http://localhost:5173
npm run dev            # if a stale lock blocks it: npx vite --bypass-lock

# 4. end-to-end
.\venv\Scripts\python.exe e2e_journey.py     # expect 39 passed
.\venv\Scripts\python.exe e2e_browser.py     # expect ALL PASS (6 checks)

# 5. type-check + production build
cd frontend; npx tsc --noEmit; npm run build
```

Walk the journey in the browser: register → **Check Your Symptoms** → pick
`Cough` + `Throat irritation` → quick-select context questions → read the
result: condition cards with *why considered* / missing / non-matching
symptoms, a separate **Care Guidance** section, an expandable **AI
explanation** (real OpenRouter call; a clean `llm_unavailable` error if the key
is absent — never invented text), and **Where this wording came from** with
review dates. Then try a single symptom (`Fatigue`) and confirm the amber
**"No conditions were ranked"** panel appears instead of a ranked result, and
that history shows *Not enough to rank* with no top condition. Finally enter
`Chest pain` + `Breathlessness` and confirm the safety panel blocks the run.

## 10. Status

* Working tree only — **nothing has been committed to git.**
* No `.gitignore` exists yet (`node_modules/`, `ayucare.db`, `__pycache__/`
  are untracked).
* Orphaned frontend dead code (~160 KB, zero importers) remains in place:
  `SymptomInput.tsx`, `ResultsDisplay.tsx`, `lib/symptom-recognition.ts`,
  `lib/ayurveda-engine.ts`.
* Next recommended step: replace the dataset with a cited, patient-level
  source (§2 of `phase2_dataset_quality.md`), then re-run every report here.
