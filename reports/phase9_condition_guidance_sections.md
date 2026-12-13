# Phase report: condition-specific guidance sections

**Scope:** complete the symptom-assessment results with five condition-specific
guidance sections — **Precautions, Diet, Ayurvedic Herbs, Allopathic
Medicines, Lifestyle Changes** — built from verbatim, open-licensed sources,
integrated into the existing payload and UI, with source traceability, honest
empty states, and the medical-safety logic untouched.

Nothing was committed or pushed; the working tree holds all changes.

---

## 1. What was built

### Source extracts (new, in `datasets/reference/`)

| File | Source | Licence / reuse basis | Fetched | Records |
|---|---|---|---|---|
| `source_extracts_diet.json` | NHS.uk condition pages | Open Government Licence v3.0 (© Crown copyright, NHS) | 2026-12-12 | 16 ok / 9 not_found |
| `source_extracts_medicines.json` | NHS.uk treatment pages | Open Government Licence v3.0 (© Crown copyright, NHS) | 2026-12-12 | 24 ok / 1 not_found |
| `source_extracts_herbs.json` | NCCIH herb fact sheets (NIH) | **Public domain** — "Text on the NCCIH website is not copyrighted and is in the public domain" ([NCCIH Website Information and Policies](https://nccih.nih.gov/tools/privacy), fetched and quoted 2026-12-13); US Government work, 17 U.S.C. §105 | 2026-12-12 | 15 ok / 10 not_found |

Precautions and lifestyle reuse the existing `source_extracts.json` (NHS,
OGL v3.0, fetched 2026-12-11).

Every extract records `source_license`, `source_attribution`, `fetched_on`,
`methodology`, `sections_covered` and `authored_fields` in its `_meta`.

### Verbatim validation (all run against the fetched page text)

| Check | Result |
|---|---|
| NHS medicines: quotes vs fetched treatment pages | **103 quotes, 52 medicine rows — ALL VERBATIM CHECKS PASSED** |
| NCCIH herbs: quotes vs fetched fact sheets | **166 quotes, 37 herb rows — ALL HERB VERBATIM CHECKS PASSED** |
| NHS diet: quotes vs fetched pages | **133 quotes across 16 pages — ALL DIET VERBATIM CHECKS PASSED** |
| Built `guidance.json` vs its four extracts (repo validator) | **531 quotes — ALL CHECKS PASSED** |

Normalisation is whitespace-only (NFKC + collapse + nbsp→space); apostrophes
and dashes must match byte-for-byte, so 28 quotes were repaired to the page's
exact characters by an align-then-substitute script rather than by eye
(PowerShell renders U+2019/U+2014 as `?`).

### Exclusion rules (documented in every `_meta.methodology`)

* No dose amount, unit, frequency or treatment duration in any quote.
* No positive directive to start, continue, finish or adjust a product.
  Negative restrictions the source states ("do not stop taking any
  prescribed medicine without speaking to a doctor first") are kept — they
  are warnings, not instructions.
* Course statements excluded ("finish all the antibiotics", "start taking it
  a few days or weeks before you go"). The same rule is applied to
  precautions/lifestyle wording by the builder: **2 items dropped**
  (`_meta.course_rule_items_dropped`).
* Herb↔condition linking: a NCCIH fact sheet may only be attached to a
  condition the page itself discusses (keyword search, then hand review).
  Hypoglycemia stays unavailable even though garlic/ashwagandha affect blood
  sugar — linking them would be an inference, not a quotation.

---

## 2. Files changed

### New

| File | Purpose |
|---|---|
| `backend/ml/build_guidance.py` | Builds `guidance.json` from the four extracts (pattern of `build_reference.py`). |
| `backend/ml/validate_guidance.py` | Network-free validator: structure, provenance, verbatim-vs-extract, no-dose/course, evidence vocabulary, retired files absent. |
| `datasets/reference/guidance.json` | The served reference file: 25 conditions × 5 sections. |
| `datasets/reference/source_extracts_{diet,medicines,herbs}.json` | Verbatim harvests with `_meta` provenance. |

### Modified

| File | Change |
|---|---|
| `backend/ml/knowledge.py` | Loads `guidance.json`; new `guidance_sections()` / `guidance_meta()` / `guidance_coverage()`; `diet()` repointed at the new file; `ayurvedic()` removed; `SOURCE_CATALOG` gains 4 entries (guidance + 3 extracts) with `url`/`license`/`retrieved_on`/`covers`; `REVIEW_DATE` → 2026-12-13; `sources.note` extended (required substrings preserved). |
| `backend/services/symptom_assessment_service.py` | `build_care_guidance()` now emits the five structured sections; new `_unavailable_sections()` for no-candidate runs. |
| `backend/tests/test_symptom_assessment.py` | 3 tests rewritten for the new contract; new `TestConditionGuidanceSections` (8 tests); `.json` accepted alongside `.csv` for registry files. |
| `frontend/src/lib/symptomApi.ts` | `CareGuidance` + new `GuidanceSection`/`GuidanceSource`/`HerbItem`/`MedicineItem`/`DietItem` types; `SourceFile` gains optional `url`/`license`/`retrieved_on`/`covers`. |
| `frontend/src/pages/SymptomResultPage.tsx` | `CareGuidanceSection` renders the five sections (see §5). |
| `e2e_journey.py` | Section-shape, source, empty-state, no-dose and disclaimer checks; the old "no medication section" check replaced. |
| `e2e_browser.py` | Result page now requires all five section titles; new light+dark rendering check with a real palette change. |
| `datasets/reference/SOURCES.md` | New §3: inputs, licences, coverage tables, unavailable lists, exclusion rules, authored fields. |
| `datasets/README.md`, `README.md` | Tree, licence table and feature list updated. |

Fetched pages, extract scripts and quote-repair scripts live in
`C:\Users\ASHISH\AppData\Local\Temp\opencode\` (not part of the repository).

---

## 3. Coverage per section (25 conditions)

| Section | With items | Source names none | Unavailable | Items served |
|---|---|---|---|---|
| `precautions` | 24 | 0 | 1 | 109 |
| `diet` | 16 | 0 | 9 | 105 |
| `ayurvedic` (herbs) | 15 | 0 | 10 | 37 herb entries |
| `medications` | 20 | 4 | 1 | 52 medicine entries |
| `lifestyle` | 21 | 3 | 1 | 98 |

Herb evidence classes as served: insufficient_evidence 13,
promising_preliminary 10, not_studied_for_this_condition 6,
mixed_or_inconclusive 4, traditional_use_only 3, no_benefit_found 1.

### Unavailable (honest empty state, note explains why)

* **All five / three sections:** `Drug Reaction` — no NHS page describes an
  adverse drug reaction as such (documented in `build_reference.py::UNSUPPLIED`).
* **diet (9):** BPPV, Bronchial Asthma, Cervical spondylosis, Drug Reaction,
  Hyperthyroidism, Hypothyroidism, Malaria, Tuberculosis, Varicose veins.
* **ayurvedic (10):** Cervical spondylosis, Chicken pox, Dengue, Drug
  Reaction, Hemorrhoids, Hypoglycemia, Impetigo, Tuberculosis, Typhoid,
  Varicose veins.

### Source consulted, names nothing (different claim, own note)

* **medications (4):** Arthritis, Hypertension, Hypoglycemia, Varicose veins.
* **lifestyle (3):** Hyperthyroidism, Hypothyroidism, Tuberculosis.

---

## 4. API schema changes

Endpoints, status codes, `known_conditions`, the 25-condition/132-symptom
contract, prediction fields, uncertainty/provenance labels and card payloads
are **unchanged**. Only the `guidance` object gained structure:

| Key | Before | After |
|---|---|---|
| `precautions` | *(absent)* | `{available, items, source, note}` |
| `lifestyle` | `string[]` (generic fallback allowed) | `{available, items, source, note}` |
| `diet` | `string[]` (generic fallback allowed) | `{available, items[], source, note}` — items are `{kind: advice\|include\|limit, text}` |
| `ayurvedic` | `{included, items: string[], disclaimer}` | `{available, items: HerbItem[], source, note, warnings, global_warnings, consult_note, disclaimer, evidence_class_vocabulary}` |
| `medications` | *(absent)* | `{available, items: MedicineItem[], source, note, warnings, never_a_prescription}` |

`available: false` ⇒ empty `items`, empty `source`, explanatory `note`
(no condition matched ⇒ all five decline with one shared reason).
`available: true` with empty `items` ⇒ the page was consulted and named
nothing (`note` says so).

Generic fallback wording (old diet/lifestyle bullets) was removed rather than
shown under a condition-specific heading — that was the requirement's
"no generic templates as condition-specific" rule.

---

## 5. UI changes (`SymptomResultPage.tsx` only)

* Care Guidance card keeps: evaluation box, urgent-care box, general
  information, sleep & activity, monitoring, note.
* New **"Condition-specific guidance for \<condition\>"** block with five
  expandables in the existing design system (`Expandable`, `Bullets`,
  sage/ayurveda palette, `dark:` variants, responsive grid):
  * **Precautions — see a professional if** (open by default).
  * **Diet & nutrition** — advice bullets plus "the source says include /
    limit" chip groups.
  * **Lifestyle changes**.
  * **Ayurvedic herbs (information only)** — per-herb card: name, neutral
    evidence-class badge, purpose, evidence, risks/cautions/interactions,
    link to its own NCCIH page; safety warnings (condition, global, consult
    note) and the disclaimer.
  * **Medicines the source mentions (not advice)** — red "not a
    recommendation" banner first, then name + stated purpose + warning rows,
    source warnings, source line.
* Every available section ends with a **Source line** (linked publisher,
  section, licence, review/retrieval date).
* Unavailable sections render the note in a neutral panel — never another
  condition's text.
* No new pages, routes or modules.

---

## 6. Safety measures

* `backend/ml/safety_screen.py` untouched; red-flag screening, escalation
  panel and emergency short-circuit verified unchanged by the existing tests
  and both e2e suites.
* Medicine section carries `never_a_prescription` on every record and renders
  it as a banner above the list.
* No dose/frequency/duration/course language anywhere in the guidance —
  asserted by `validate_guidance.py`, `test_guidance_never_prescribes_medicine`
  and `e2e_journey.py` (three independent checks).
* Drug names are confined to the sourced medicine section; the rest of the
  payload is asserted drug-free.
* `AYURVEDIC_DISCLAIMER` ("…have not been shown here to treat or cure… Never
  stop a prescribed medicine.") attaches whenever the herb section renders.
* Monitoring advice keeps "Do not start, stop or change a prescribed medicine
  without talking to the person who prescribed it."
* `DISCLAIMER`, `assert_no_diagnostic_claim()`, the cure-claim test and the
  abstention/escalation behaviour are all unchanged and passing.

---

## 7. Test results

| Command | Result |
|---|---|
| `python -m pytest backend/tests -q` | **162 passed** (was 154; +8 new) |
| `python e2e_journey.py` | **43 passed, 0 failed** (was 39) |
| `python e2e_browser.py` | **ALL PASS (7)** incl. *guidance sections in light + dark (rgb(246,247,244) → rgb(33,33,33))* |
| `npx tsc --noEmit` (frontend) | clean |
| `npm run build` (frontend) | built in ~6 s, no errors |
| `python -m backend.ml.validate_guidance` | ALL CHECKS PASSED (531 quotes) |
| extract validators (medicines/herbs/diet) | ALL PASSED (103 / 166 / 133 quotes) |
| `python -m backend.ml.build_reference` | 24 of 25 rows, unchanged |
| `python -m backend.ml.audit_dataset` / `audit_phase2_dataset` | exit 0, reports rewritten |
| `python -m backend.ml.validate_model` | exit 0, grouped-CV accuracy 1.0 (unchanged) |

New/rewritten tests: section structure for all five; condition-specific
mapping against `guidance.json`; source attribution per available section;
honest empty state for every condition and for `Drug Reaction`; every
displayed string re-checked against its extract; medicine items limited to
name/purpose/warning with no dose units; herb items require an NCCIH URL and
a controlled evidence class.

---

## 8. Remaining limitations

1. **Coverage is partial by design.** 9 diet, 10 herb and 1
   precautions/lifestyle gap are shown as unavailable; nothing fills them
   from a page about something else.
2. **Quotes are public information, not clinical review.** NHS/NCCIH text
   takes no account of the reader's history, medicines, allergies or
   pregnancy; the page says so on every section and in `sources.note`.
3. **Strict herb linking costs coverage.** Hypoglycemia has no herb section
   although related fact sheets exist — an honest gap rather than an
   inference.
4. **NCCIH fact sheets publish no per-page review date**, so herb sources
   record the retrieval date (`fetched`) instead of `reviewed`.
5. **"Source names nothing" is not evidence of absence** — Arthritis having
   no medicines entry means the NHS page named none under the exclusion
   rules, not that no medicine applies.
6. **Truncation:** precautions ≤6, lifestyle ≤5, diet ≤6 per kind, herbs
   ≤6, medicines ≤6; the untruncated text stays at each row's `source_url`.
7. **No frontend unit-test framework exists**; UI verification is
   headless-Chrome e2e (light **and** dark, palette change asserted),
   `tsc --noEmit` and a production build.
8. Extract validation against live pages used locally cached fetches from
   2026-12-11/12; re-fetching later may show page edits (the quotes are
   recorded with their URLs and retrieval dates so a diff is possible).
