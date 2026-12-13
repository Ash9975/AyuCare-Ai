# Dataset Reliability, Replaceability and Evidence Report

**Date:** 2026-12-10
**Scope:** Phase A of the dataset-correctness review — (1) which existing CSVs are genuinely unreliable, (2) what can realistically be replaced with credible data, (3) which conditions have sufficient evidence.
**Companion artifacts:** `reports/phase1_dataset_audit.md` (structural audit), `reports/phase2_data_sources.md` (source research), `reports/condition_structural_evidence.json` (per-condition measurements).

> **This report makes no claim of clinical validation.** Every defect listed below was *measured* from the files or *quoted verbatim* from them. Nothing here is a clinical judgement by a qualified clinician, and no condition in this repository has been clinically validated. Where an external evidence source has not yet been checked, that is stated explicitly rather than assumed.

---

## 0. Summary of verdicts

| File | Used by the product? | Verdict |
|---|---|---|
| `Training.csv` (+ identical `datasets/Training.csv`) | **Yes** — trains the SVC and the evidence layer | **Unreliable as medical evidence.** Traceable to a Kaggle upload of unknown method; synthetic per a third-party redistributor; 93.8% duplicate rows; 80/132 features occur in exactly one class. |
| `datasets/symtoms_df.csv` | No (audit only) | **Unusable** — a truncated 4-symptom view of the same matrix. |
| `datasets/Symptom-severity.csv` | **Yes** — symptom severity shown to users | **Genuinely unreliable** — contains the label `prognosis` as a "symptom", a symptom listed twice with conflicting weights, 4 spellings that do not match the model. |
| `datasets/precautions_df.csv` | **Yes** — care guidance | **Genuinely unreliable** — factually wrong and prescription-style entries (details §1.3). |
| `datasets/diets.csv` | **Yes** — care guidance | **Unreliable** — template-filled; 11 conditions share one identical list; non-food items in a diet list. |
| `datasets/workout_df.csv` | **Yes** — lifestyle guidance | **Misleading and largely irrelevant** — it is not exercise data: 2 of 140 distinct items mention exercise, and 66% of its 410 rows are duplicates. |
| `datasets/ayurvedic.csv` | **Yes** — ayurvedic guidance | **Unreliable** — one row is a broken parse, spellings disagree with the model, no citation for any formulation. |
| `datasets/description.csv` | **Yes** — reference wording | **Unsupported, not visibly wrong** — 41 generic one-liners with no citation, no author, no review. |
| `datasets/medications.csv` | **No — deliberately excluded** | **Severely unreliable and unsafe** — systematically misaligned rows and wrong drug classes (§1.5). Must stay excluded. |

**Headline:** five of the six reference files the product actually serves to users contain demonstrably wrong, irrelevant or unsupported content. Only `description.csv` has no *demonstrated* factual error — and it has no citation either.

---

## 1. Per-file findings

### 1.1 `Training.csv` — the training matrix

Structural audit: `reports/phase1_dataset_audit.md`. Content verdict:

| Finding | Evidence |
|---|---|
| **No provenance in the repo** | No LICENSE/COPYING file, no license section in the README, no citation or URL in the notebook. |
| **Probable real origin identified** | Column names are identical to Kaggle `kaushil268/disease-prediction-using-machine-learning` (ODbL 1.0). Byte-level identity **unverified — manual check required** (needs a Kaggle login). |
| **Not patient data** | No identifiers, demographics, dates, durations, severities or outcomes anywhere. A third-party redistributor of that exact file (Intel) calls it *"a synthetic symptom and prognosis dataset"*. |
| **Row inflation** | 4,920 rows but **304 unique symptom profiles**; every row is an exact duplicate of another; classes are padded to exactly 120 rows each. |
| **Constructed, not observed** | 0 label contradictions across 304 profiles. Real clinical data contains label noise. |
| **Leakage** | A row-level random split puts **100%** of test profiles in train. The notebook's `train_test_split(test_size=0.3, random_state=20)` leaked 1,470/1,476 test rows. |
| **Non-symptom features** | `extra_marital_contacts` (sexual behaviour — stigmatising and non-clinical), `family_history`, `receiving_blood_transfusion`, `receiving_unsterile_injections`, `history_of_alcohol_consumption` are exposure/history items, not reported symptoms. |
| **Dead / malformed features** | `fluid_overload` is always 0; `fluid_overload.1` is a pandas duplicate-column artefact; `spotting_ urination`, `foul_smell_of urine`, `dischromic _patches` contain whitespace defects. |
| **Label defects** | `Peptic ulcer diseae`, `Osteoarthristis`, `Dimorphic hemmorhoids(piles)`, `(vertigo) Paroymsal  Positional Vertigo`, `Diabetes `, `Hypertension `, `hepatitis A`. |

**Verdict:** unreliable as medical evidence. It may be retained only as a *versioned, attributed legacy backup* — never as clinical ground truth.

### 1.2 `datasets/symtoms_df.csv`

Byte-identical to the previously present `input.csv`; carries only `Symptom_1..Symptom_4` while 3,714 of 4,920 matrix rows have more than 4 symptoms; 348 rows have an empty slot (meaning "fewer than 4 symptoms", not "unknown"). **Verdict: unusable as a separate source**; it must not be used to reconstruct the matrix.

### 1.3 `datasets/precautions_df.csv` — used for care guidance

No duplicate rows, but the content contains entries that are wrong, irrelevant, or amount to prescribing:

| Row | Condition | Entry | Problem |
|---|---|---|---|
| 28 | Hepatitis C | `vaccination` | **There is no licensed hepatitis C vaccine.** |
| 26 | Hepatitis B | `vaccination` | A vaccine is prophylaxis; it does not treat an existing infection. |
| 18 | Chicken pox | `take vaccine` | Same prophylaxis-vs-treatment confusion in a *treatment* list. |
| 4 | Psoriasis | `stop bleeding using pressure` | Irrelevant — copied from a wound/injury precaution. |
| 20 | Hyperthyroidism | `take radioactive iodine treatment` | A specific treatment, not a precaution — prescribing. |
| 8 | Osteoarthristis | `acetaminophen` | A drug, listed as a precaution — prescribing. |
| 13 | Impetigo | `use antibiotics` | Prescribing. |
| 25 | Typhoid | `antiboitic therapy` | Prescribing, plus a typo. |
| 32 | Jaundice | `consume milk thistle` | Unproven remedy presented as a precaution. |
| 34 | Dengue | `drink papaya leaf juice` | Unproven remedy presented as a precaution. |
| 16 | hemorrhoids | `consume witch hazel`, `consume alovera juice` | Unproven remedies. |
| 1 | Malaria | `avoid oily food`, `avoid non veg food` | Irrelevant to malaria, which needs prompt specific treatment. |
| 30 | Bronchial Asthma | `switch to loose cloothing` | Irrelevant + typo. |
| 36 | Heart attack | `chew or swallow asprin` | Standard first aid, but misspelled and given without any contraindication check (aspirin allergy/bleeding). Precaution_4 is empty. |
| 2 | Allergy | `NaN` in Precaution_3 | Missing value shipped to users. |

Additional quality signal: at least 15 spelling errors across the file (`antiboitic`, `asprin`, `vegitables`, `oinments`, `detol`, `poloroid`, `cloothing`, `movment`, `reliver`, `alovera`, `dont`, `through` for "thoroughly", `check in pulse`).

**Verdict: genuinely unreliable.** Not usable for care guidance without full replacement.

### 1.4 `datasets/diets.csv` — used for care guidance

| Finding | Evidence |
|---|---|
| Template-filled | 11 conditions (Malaria, Chicken pox, Dengue, Typhoid, Hep A/B/C/D/E, Tuberculosis, Pneumonia) share **one identical** `High-Calorie Diet / Soft and bland foods / Hydration / Protein-rich foods` list. |
| Cross-condition duplicates | 5 duplicated rows in total: Arthritis-diet ×3 (Arthritis, Osteoarthristis, Cervical spondylosis); GERD-diet = Peptic-ulcer-diet; Heart-healthy ×2; Liver-healthy ×2. |
| Non-food items | `Drug Reaction` → `'Antifungal Diet'` (not a diet concept); `Impetigo` → `'Antibiotic treatment'` (a treatment, in a diet list); `hemorrhoids` → `'Stool softeners'` (a drug). |
| Questionable content | `GERD`/`Peptic ulcer` → `Licorice`, `Aloe vera juice`. |
| No citation | None of the 41 lists has a source. |

**Verdict: unreliable** — low information, partly irrelevant, uncited.

### 1.5 `datasets/medications.csv` — **excluded from the product, and it must stay excluded**

This file is not merely uncited; it is **systematically misaligned**. Rows 24–37 each carry content belonging to a *different* condition:

| Row | Label | Contents | What those contents actually are |
|---:|---|---|---|
| 24 | Alcoholic hepatitis | Isoniazid, Rifampin, Ethambutol, Pyrazinamide | First-line **tuberculosis** drugs |
| 25 | Tuberculosis | Antipyretics, Decongestants, Cough suppressants | **Common cold** symptomatic drugs |
| 26 | Common Cold | Antibiotics, Antifungal drugs, IV fluids, Oxygen | **Pneumonia**-style escalation |
| 27 | Pneumonia | Laxatives, Warm baths, High-fiber diet | **Hemorrhoids** management |
| 28 | hemorrhoids | Nitroglycerin, Aspirin, Beta-blockers, Thrombolytics | **Heart attack** drugs |
| 29 | Heart attack | Compression stockings, Sclerotherapy, Laser | **Varicose veins** treatment |
| 30 | Varicose veins | Levothyroxine, Radioactive iodine, Thyroid surgery | **Hyperthyroidism** treatment |
| 31 | Hypothyroidism | Antithyroid medications, Radioactive iodine | **Hyperthyroidism** treatment (wrong for hypothyroidism) |
| 32 | Hyperthyroidism | Glucose tablets, Glucagon injection, IV dextrose | **Hypoglycemia** treatment |
| 33 | Hypoglycemia | Hot and cold packs, Joint protection, Physical therapy | **Arthritis** management |
| 35 | Arthritis | Vestibular rehabilitation, Canalith repositioning | **BPPV/vertigo** treatment |
| 36 | vertigo | Topical treatments, Hormonal treatments, Isotretinoin | **Acne** treatment |

Additionally, independent of the shift, several rows are medically wrong: **Dengue → `Antibiotics`**, **Typhoid → `Antiviral drugs`**, **hepatitis A → `Antiviral drugs`**, **GERD / Gastroenteritis / Common Cold → `Antibiotics`**. Rows 18 and 19 are byte-identical duplicates.

**Verdict: severely unreliable and potentially dangerous.** Already excluded from the product; recommended disposition is archive-only, never to be surfaced.

### 1.6 `datasets/workout_df.csv` — used as lifestyle guidance

* 410 rows, but only **140 distinct contents → 270 duplicated rows (66%)**.
* Generic filler dominates: `Stay hydrated` ×42, `Consult a healthcare professional` ×34, `Follow medical recommendations` ×18, `Rest and conserve energy` ×13.
* **It is not exercise data:** only **2 of 140** distinct items mention exercise at all (`Engage in regular exercise`, `Engage in low-impact exercise`). The remaining 138 are diet and avoidance advice — i.e. it overlaps conceptually with `diets.csv` while being presented as `workout`.
* Two index columns (`Unnamed: 0.1`, `Unnamed: 0`) are shipped in the file.

**Verdict: misleading name, largely irrelevant content, heavy duplication.**

### 1.7 `datasets/ayurvedic.csv` — used as ayurvedic guidance

* Row 13 is a **broken parse**: `Disease = "Paralysis (brain hemorrhage"` / `Ayurvedic Medicines = "Stroke)"` — the medicine field literally reads `Stroke)`.
* Spellings disagree with the model (`Dimorphic hemorrhoids (piles)`, `Osteoarthritis`, `Hepatitis A`, `Paralysis (brain hemorrhage`), so lookups silently fail for those rows.
* No citation, no dosage, no interaction check, no evidence grade for any of the 41 formulations.
* Row 26 (Common Cold) and row 9 (Bronchial Asthma) share `Vasaka Kwath; Talisadi Churna` — the only in-file duplicate.

**Verdict: unreliable as medical content**; must be labelled as unverified traditional text or removed from guidance.

### 1.8 `datasets/description.csv` — used as reference wording

41 distinct one-line descriptions, no duplicates, no missing values. No factual error was demonstrated in this review, **but** there is no author, citation, date or clinical review, and several labels are misspelled in a way that silently breaks the join (`Peptic ulcer disease` vs the model's `Peptic ulcer diseae` — this condition currently receives **no** description, diet, medication or workout text at all).

**Verdict: unsupported rather than demonstrably wrong.** Usable only with an explicit "uncited" label.

### 1.9 `datasets/Symptom-severity.csv` — used for symptom severity

| Defect | Evidence |
|---|---|
| **Label leaked into the symptom list** | Row 133 is `prognosis` with `weight = 5`. The outcome column is listed as a symptom. |
| **Same symptom, conflicting weights** | `fluid_overload` appears twice: `weight = 6` and `weight = 4`. |
| **Spellings that do not match the model** | `dischromic_patches`, `foul_smell_ofurine`, `spotting_urination` vs the model's `dischromic _patches`, `foul_smell_of urine`, `spotting_ urination`. |
| **No rationale** | Weights 1–7 have no stated basis, no citation and no clinical review. |

**Verdict: genuinely unreliable.**

---

## 2. What can realistically be replaced with credible data

### 2.1 The hard constraint

**No openly licensed, real-patient, symptom→multicondition dataset exists that could replace this matrix.** This was established in `reports/phase2_data_sources.md` after checking PhysioNet, UCI, NIH/NLM, NHS/WHO/CDC, Synthea, published differential benchmarks and open clinical corpora:

* The real-patient corpora (MIMIC-III/IV, n2c2/i2b2) are **credentialed + DUA-gated**, cannot be committed to this repository, and expose **diagnosis codes and free text, not symptom vectors**.
* The reputable medical websites (MedlinePlus, NICE CKS, MSD Manuals, NHS, WHO) are **not datasets**, and NICE/MSD explicitly prohibit AI use without written permission.
* The one UCI dataset a 2025 preprint cited as "132 symptoms, 42 diseases" returns **HTTP 404** — it does not exist.
* SymCat, the canonical symptom→disease benchmark, is **unreachable (HTTP 503)** with **no visible license**.
* The Columbia Disease-Symptom KB has **no license statement at all** — reuse requires emailing the author first.

### 2.2 What *is* realistically obtainable, and what it can replace

| Need | Realistic source | License / access | Can replace | Cannot replace |
|---|---|---|---|---|
| **Traceable symptom→condition training rows** | **DDXPlus** (English, figshare; NeurIPS 2022) | **CC BY 4.0**, automatic download (~170 MB) | The unattributed association rows of `Training.csv` — *with its own 49 pathologies and 223 evidences* | Our exact 132-key symptom vocabulary and 41-condition list; it is **synthetic**, so it cannot support a clinical-accuracy claim |
| **Citable symptom↔condition associations** | **HPO + phenotype.hpoa** | Custom permissive (free with attribution + version display, no alteration), automatic download | The *unsupported* status of our condition list; provides literature-referenced phenotype frequencies | A training matrix; it skews to rare/genetic disease |
| **Background prevalence / priors** | **NHANES** (CDC/NCHS) | Public-use files, NCHS Data User Agreement | Nothing in the matrix; supplies justifiable class priors | Any supervised label (diagnoses are self-reported) |
| **Real-patient sanity check** | **UCI** health datasets | CC BY 4.0, automatic | Nothing multiclass; useful as a *separate* single-disease real-data check | The 41-class task |
| **Attribution of what we already have** | **Kaggle `kaushil268`** | ODbL 1.0 (attribution + share-alike) | The word "unattributed" — gives us a URL and a license to state | Any improvement in quality; byte-level identity **unverified** |
| **Real clinical records** | MIMIC-IV / MIMIC-III | Credentialed + CITI + DUA (1–2 weeks, human-only) | Nothing obtainable now; cannot be committed to the repo | — |

### 2.3 Recommended replacement strategy

1. **Do not pretend a like-for-like replacement exists.** The honest target is a *smaller, traceable, clearly-typed* dataset, not a bigger one.
2. **Rebuild the association layer from traceable sources** — DDXPlus for rows (CC BY 4.0, citable) and HPO for citable association evidence — keeping each source's rows in **separate, labelled partitions** with its own provenance block. Never merge them into one undifferentiated matrix.
3. **Keep the raw files frozen** as versioned backups (§7 of the plan) and build forward into `datasets/processed/`.
4. **Retire the unreliable reference CSVs** rather than patching them: `medications.csv` (archive only), `workout_df.csv` (misleading), `precautions_df.csv` and `diets.csv` (wrong/templated), `ayurvedic.csv` (uncited treatment claims), `Symptom-severity.csv` (label leak). `description.csv` may be retained **only** with an explicit uncited-source label.
5. **Never** fill gaps with invented records, LLM-generated patients, or fabricated probabilities.

---

## 3. Which conditions have sufficient evidence

### 3.1 How "sufficient evidence" is defined here

No condition in this repository has *clinical* validation, so "sufficient evidence" is assessed on four **explicit, checkable** criteria — none of which is a clinical endorsement:

| ID | Criterion | How it is checked |
|---|---|---|
| **S1** | **Structural sufficiency** — the class has enough distinct symptom profiles and a symptom pool large enough to be a differential target at all | Measured from the matrix (`reports/condition_structural_evidence.json`) |
| **S2** | **Separability** — the class's symptom pool is not mostly shared with another class, i.e. the data contains *some* information by which it could be told apart | Measured: pairwise symptom-pool Jaccard |
| **S3** | **Clinical feature hygiene** — the class is represented only by reported symptoms, not by behaviour, exposure history or dead columns | Measured: non-symptom feature inventory |
| **S4** | **External corroboration** — a citable authoritative source (HPO / ICD-10) actually documents this condition and its symptom associations | **NOT YET PERFORMED** — requires downloading HPO `phenotype.hpoa` and the WHO ICD-10 index. Marked *pending* throughout; no condition is claimed to have passed S4. |

### 3.2 Measured structural evidence (S1–S3)

Full data: `reports/condition_structural_evidence.json`.

**Tier A — structurally adequate (S1 ✔, S2 largely ✔, S3 ✔), S4 pending**

Distinct symptom pool ≥ 6, at least one core symptom, worst cross-class pool overlap < 0.45, no non-symptom features:

`Common Cold`, `Tuberculosis`, `Pneumonia`, `Malaria`, `Typhoid`, `Dengue`, `Chicken pox`, `Hypothyroidism`, `Hyperthyroidism`, `Diabetes`, `Hypoglycemia`, `Migraine`, `Varicose veins`, `Psoriasis`, `Impetigo`, `Allergy`, `Fungal infection`, `Acne`, `GERD`, `Peptic ulcer disease`, `Gastroenteritis`, `Urinary tract infection`, `Cervical spondylosis`, `Arthritis`, `Osteoarthritis`, `Hemorrhoids`, `BPPV`, `Hypertension`, `Heart attack`, `Drug Reaction`, `Paralysis (brain hemorrhage)` *(31 — see caveats)*

**Tier B — structurally inadequate: too few symptoms to be a differential target (S1 ✘)**

Symptom pool ≤ 5 with **zero** core symptoms (no symptom appears in every row), so the class is defined by a 4–5 token set that the data never states a single defining feature for:

| Condition | Unique profiles | Symptom pool |
|---|---:|---:|
| AIDS | 5 | **4** |
| Acne | 5 | **4** |
| Allergy | 5 | **4** |
| Fungal infection | 5 | **4** |
| Gastroenteritis | 5 | **4** |
| Heart attack | 5 | **4** |
| Paralysis (brain hemorrhage) | 5 | **4** |
| Urinary tract infection | 5 | **4** |
| Arthritis | 6 | 5 |
| Cervical spondylosis | 6 | 5 |
| Hemorrhoids | 6 | 5 |
| Drug Reaction | 6 | 5 |
| Hypertension | 6 | 5 |
| Impetigo | 6 | 5 |

*Note:* a small pool does not mean the disease is unimportant — it means **this dataset carries almost no information about it**, so a ranker built on it has little to work with.

**Tier C — inseparable from another class in this data (S2 ✘)**

Pairs/classes whose symptom pools overlap ≥ 0.45, with **no discriminating variable recorded** (no serology, no imaging, no exposure history sufficient to separate them):

| Pair / cluster | Max pool Jaccard |
|---|---:|
| Hepatitis D ↔ Hepatitis E | **0.692** |
| Hepatitis D ↔ hepatitis A | **0.667** |
| Chronic cholestasis ↔ Hepatitis D | **0.600** |
| Chronic cholestasis ↔ hepatitis A | 0.500 |
| Hepatitis C ↔ Hepatitis D | 0.500 |
| Hepatitis E ↔ hepatitis A | 0.500 |
| Pneumonia ↔ Tuberculosis | 0.500 |
| Malaria ↔ Typhoid | 0.462 |

The seven-class liver cluster (`hepatitis A`, `Hepatitis B`, `Hepatitis C`, `Hepatitis D`, `Hepatitis E`, `Alcoholic hepatitis`, `Chronic cholestasis`, plus `Jaundice`) is separated in real medicine **by blood tests**, which this dataset does not contain. Treating them as eight independent classes is a claim the data cannot support.

**Tier D — feature hygiene failures (S3 ✘)**

| Condition | Non-symptom features used |
|---|---|
| **AIDS** | `extra_marital_contacts` — sexual behaviour, **stigmatising and non-clinical** |
| Alcoholic hepatitis | `history_of_alcohol_consumption`, `fluid_overload.1` (duplicate-column artefact) |
| Hepatitis B | `receiving_blood_transfusion`, `receiving_unsterile_injections` (exposure history) |
| Bronchial Asthma | `family_history` |
| Hepatitis C | `family_history` |

`AIDS` fails S1 (4 symptoms), S3 (stigmatising feature), and its label set is the classic alphabetical-bias target of the original bug. **It should not be a ranked output.**

### 3.3 Labels that are wrong or are not differential-diagnosis targets

Independent of evidence tier, these labels need correction or removal before any rebuild:

| Current label | Problem | Proposed |
|---|---|---|
| `Peptic ulcer diseae` | Typo; silently breaks every reference-text join | `Peptic ulcer disease` |
| `Osteoarthristis` | Typo | `Osteoarthritis` |
| `Dimorphic hemmorhoids(piles)` | Typo; "dimorphic" is not a standard term here | `Hemorrhoids` |
| `(vertigo) Paroymsal  Positional Vertigo` | Typo + double space; incomplete name | `Benign paroxysmal positional vertigo (BPPV)` |
| `Paralysis (brain hemorrhage)` | Misleading name | `Stroke (intracerebral haemorrhage)` |
| `hepatitis A` / `Diabetes ` / `Hypertension ` | Case and trailing-whitespace defects | `Hepatitis A`, `Diabetes mellitus`, `Hypertension` |
| `Jaundice` | A **sign**, not a disease; overlaps the hepatitis cluster | Merge or remove |
| `Drug Reaction` | An **etiology**, not a symptom-defined diagnosis | Rename `Adverse drug reaction` or remove |
| `Hypoglycemia` | A **laboratory finding**, not a presenting diagnosis | Rename or remove |
| `Chronic cholestasis` | A **syndrome**; inseparable here | Merge into the liver cluster |

### 3.4 Direct answer

* **Conditions with sufficient evidence: none can be confirmed yet**, because criterion S4 (external corroboration) has not been run. Claiming otherwise would be exactly the fabrication this review exists to prevent.
* **Conditions that already *fail* a structural criterion and should not survive a rebuild unchanged:** the 14 in Tier B, the 8-class liver cluster in Tier C, and `AIDS` in Tier D.
* **Conditions with the best structural case** (Tier A) are the realistic core of a reduced class set — subject to S4.

---

## 4. Decisions required before the rebuild

The rebuild cannot proceed without settling these, because they conflict with each other:

1. **Class reduction vs. the existing test suite.** Items 4 and 10 of the brief require dropping unsupported classes, but `backend/tests/test_symptom_assessment.py` asserts `len(known_conditions) == 41` and `model_info["n_conditions"] == 41`. Reducing classes means updating those assertions. **Confirm that updating the repo's own tests is acceptable** (the API *shape* stays identical; only the class count changes).
2. **Source of the new rows.** DDXPlus (CC BY 4.0, ~170 MB, automatic) is the only licence-clean, task-relevant, obtainable source. **Confirm the download is authorised** — the earlier scope said "no bulk downloads".
3. **Feature-space strategy.** Either (a) keep the 132-symptom API contract and map external sources into it (lossy, but preserves the frontend), or (b) adopt the external source's own symptom vocabulary (cleaner provenance, but changes the catalog, the frontend and the API contract, conflicting with item 12).
4. **Reference text.** Five of six served reference CSVs are unreliable. Replace them with cited sources (which are mostly *not* licensed for reuse — NICE/MSD prohibit it), rewrite them from an open source such as NHS OGL / WHO CC BY, or **remove them and show only provenance-tagged, clearly-uncited text**?

---

## 5. What this report deliberately did not do

* Did not invent, generate or augment a single patient record, symptom combination, label or probability.
* Did not describe any file as real patient data.
* Did not claim clinical validation for any condition, dataset or model.
* Did not modify any original CSV — all originals remain byte-identical (SHA-256 in `reports/phase1_dataset_audit.json`).
* Did not commit or push anything.
* Did not assert S4 (external corroboration) for any condition, because it has not been performed.
