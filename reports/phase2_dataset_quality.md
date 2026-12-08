# Phase 2 — Dataset Quality Report

Computed from `Training.csv`, `datasets/symtoms_df.csv`, `input.csv`, `datasets/Symptom-severity.csv` and `models/class_labels.json`.

## 2.1 Provenance and data source

| Question | Finding |
|---|---|
| Cited source in repository | **None.** `PROJECT_AUDIT.md` describes `Training.csv` only as *"Additional training data"*. |
| Patient-level records | **No.** The unit of observation is a symptom→disease feature row, not a patient encounter. |
| Demographics (age/sex/comorbidity) | **Absent.** |
| Outcomes / follow-up | **Absent.** |
| Label provenance (who, and by what criteria, assigned `prognosis`) | **Absent.** |
| Date of collection | **Absent.** |

**Consequence:** the dataset cannot be traced, re-derived, or checked against a source of truth. Any accuracy figure computed from it measures agreement with an unattributed labelling process and nothing more.

## 2.2 The long-form source is truncated

`datasets/symtoms_df.csv` and `input.csv` are byte-identical (md5 `ed4b0d92d353…`) and carry only 4 symptom columns (`Symptom_1`…`Symptom_4`).

| Metric | Value |
|---|---|
| Rows where long-form symptoms ⊆ `Training.csv` symptoms | **4920/4920** |
| `Training.csv` rows with more than 4 symptoms | **3714/4920** |
| Extra symptoms held only by `Training.csv` (median) | **2** (max 13) |

`Training.csv` is therefore the **authoritative** matrix; the long-form files are a partial view and must not be used to reconstruct or re-derive it. Row *i* of the long-form file does contain the same disease label as row *i* of `Training.csv` (verified: 0 mismatches), so the two were generated together and then the long form was cut down.

## 2.3 Composition

| Metric | Value |
|---|---|
| Rows | 4920 |
| Symptom features | 132 |
| Disease classes | 41 |
| Rows per class | 120 – 120 (**perfectly balanced**) |
| Unique feature vectors | **304** |
| Exact duplicate rows | **4616 (93.8%)** |
| Symptoms per row (min / median / max) | 3 / 6 / 17 |
| Rows with ≤2 symptoms | 0 |

Every class contributes exactly 120 rows but only 7.4 unique vectors on average. The apparent sample size is inflated ~16× by repetition.

## 2.4 Feature health

| Finding | Count | Detail |
|---|---|---|
| **Dead features** (present in 0 classes, always 0) | **1** | `fluid_overload` |
| **Signature features** (present in exactly 1 class) | **80** | 61% of all features |
| Symptoms in ≥30 classes | 0 | |

80 of 132 symptoms occur in **exactly one** disease class. These make the classes linearly separable and are the reason a leakage-free grouped split still scores 1.000 (see `phase5_validation.md` §5.2): the model can identify a class from a single signature token rather than learning a clinical pattern.

`fluid_overload` is shipped as a selectable feature in the symptom catalogue yet is always 0 in training — selecting it contributes literally nothing to the model.

## 2.5 Duplicates and contradictions

| Check | Result |
|---|---|
| Identical vectors carrying **different** labels (contradictions) | **0** |
| Distinct labels per unique vector (max) | 1 |
| Duplicate rows | 4616 (93.8%) |
| Largest single duplicated group | 90 identical rows |

There are **no contradictory labels**, which is itself suspicious: real clinical data contains label noise. A dataset where the same symptom vector always maps to exactly one disease is characteristic of rows generated *from* a disease→symptom definition rather than observed from patients.

## 2.6 Per-disease detail

Columns: **rows** = records; **uniq** = distinct symptom combinations; **dupes** = rows beyond the first of a repeated vector; **core** = symptoms present in ≥99% of the class's rows; **pool** = distinct symptoms ever used; **top** = most frequent symptoms; **rarest** = symptoms used in ≤10% of the class's rows; **confusable with** = classes whose symptom pool overlaps most (Jaccard).

| Disease | rows | uniq | dupes | core | pool | common (≥50%) | rare (≤10%) | confusable with | J |
|---|---:|---:|---:|---:|---:|---|---|---|---:|
| (vertigo) Paroymsal  Positional Vertigo | 120 | 7 | 113 | 0 | 6 | headache, loss_of_balance, nausea, spinning_movements, unsteadiness, vomiting | — | Malaria | 0.273 |
| AIDS | 120 | 5 | 115 | 0 | 4 | extra_marital_contacts, high_fever, muscle_wasting, patches_in_throat | — | Impetigo | 0.125 |
| Acne | 120 | 5 | 115 | 0 | 4 | blackheads, pus_filled_pimples, scurring, skin_rash | — | Fungal infection | 0.143 |
| Alcoholic hepatitis | 120 | 8 | 112 | 0 | 7 | abdominal_pain, distention_of_abdomen, fluid_overload.1, history_of_alcohol_consumption, swelling_of_stomach, vomiting, yellowish_skin | — | Chronic cholestasis | 0.273 |
| Allergy | 120 | 5 | 115 | 0 | 4 | chills, continuous_sneezing, shivering, watering_from_eyes | — | Common Cold | 0.105 |
| Arthritis | 120 | 6 | 114 | 0 | 5 | movement_stiffness, muscle_weakness, painful_walking, stiff_neck, swelling_joints | — | Osteoarthristis | 0.222 |
| Bronchial Asthma | 120 | 7 | 113 | 0 | 6 | breathlessness, cough, family_history, fatigue, high_fever, mucoid_sputum | — | Pneumonia | 0.308 |
| Cervical spondylosis | 120 | 6 | 114 | 0 | 5 | back_pain, dizziness, loss_of_balance, neck_pain, weakness_in_limbs | — | Hypertension  | 0.25 |
| Chicken pox | 120 | 10 | 110 | 2 | 11 | fatigue, headache, high_fever, itching, lethargy, loss_of_appetite, malaise, mild_fever, red_spots_over_body, skin_rash, swelled_lymph_nodes | — | Dengue | 0.389 |
| Chronic cholestasis | 120 | 8 | 112 | 0 | 7 | abdominal_pain, itching, loss_of_appetite, nausea, vomiting, yellowing_of_eyes, yellowish_skin | — | Hepatitis D | 0.6 |
| Common Cold | 120 | 9 | 111 | 9 | 17 | chest_pain, chills, congestion, continuous_sneezing, cough, fatigue, headache, high_fever, loss_of_smell, malaise, muscle_pain, phlegm, redness_of_eyes, runny_nose, sinus_pressure, swelled_lymph_nodes, throat_irritation | — | Pneumonia | 0.333 |
| Dengue | 120 | 10 | 110 | 5 | 14 | back_pain, chills, fatigue, headache, high_fever, joint_pain, loss_of_appetite, malaise, muscle_pain, nausea, pain_behind_the_eyes, red_spots_over_body, skin_rash, vomiting | — | Chicken pox | 0.389 |
| Diabetes  | 120 | 9 | 111 | 2 | 10 | blurred_and_distorted_vision, excessive_hunger, fatigue, increased_appetite, irregular_sugar_level, lethargy, obesity, polyuria, restlessness, weight_loss | — | Hyperthyroidism | 0.235 |
| Dimorphic hemmorhoids(piles) | 120 | 6 | 114 | 0 | 5 | bloody_stool, constipation, irritation_in_anus, pain_during_bowel_movements, pain_in_anal_region | — | Typhoid | 0.067 |
| Drug Reaction | 120 | 6 | 114 | 0 | 5 | burning_micturition, itching, skin_rash, spotting_ urination, stomach_pain | — | Fungal infection | 0.286 |
| Fungal infection | 120 | 5 | 115 | 0 | 4 | dischromic _patches, itching, nodal_skin_eruptions, skin_rash | — | Drug Reaction | 0.286 |
| GERD | 120 | 7 | 113 | 0 | 6 | acidity, chest_pain, cough, stomach_pain, ulcers_on_tongue, vomiting | — | Heart attack | 0.25 |
| Gastroenteritis | 120 | 5 | 115 | 0 | 4 | dehydration, diarrhoea, sunken_eyes, vomiting | — | Malaria | 0.2 |
| Heart attack | 120 | 5 | 115 | 0 | 4 | breathlessness, chest_pain, sweating, vomiting | — | GERD | 0.25 |
| Hepatitis B | 120 | 9 | 111 | 4 | 12 | abdominal_pain, dark_urine, fatigue, itching, lethargy, loss_of_appetite, malaise, receiving_blood_transfusion, receiving_unsterile_injections, yellow_urine, yellowing_of_eyes, yellowish_skin | — | Hepatitis D | 0.4 |
| Hepatitis C | 120 | 7 | 113 | 0 | 6 | family_history, fatigue, loss_of_appetite, nausea, yellowing_of_eyes, yellowish_skin | — | Hepatitis D | 0.5 |
| Hepatitis D | 120 | 10 | 110 | 0 | 9 | abdominal_pain, dark_urine, fatigue, joint_pain, loss_of_appetite, nausea, vomiting, yellowing_of_eyes, yellowish_skin | — | Hepatitis E | 0.692 |
| Hepatitis E | 120 | 9 | 111 | 5 | 13 | abdominal_pain, acute_liver_failure, coma, dark_urine, fatigue, high_fever, joint_pain, loss_of_appetite, nausea, stomach_bleeding, vomiting, yellowing_of_eyes, yellowish_skin | — | Hepatitis D | 0.692 |
| Hypertension  | 120 | 6 | 114 | 0 | 5 | chest_pain, dizziness, headache, lack_of_concentration, loss_of_balance | — | Cervical spondylosis | 0.25 |
| Hyperthyroidism | 120 | 9 | 111 | 3 | 11 | abnormal_menstruation, diarrhoea, excessive_hunger, fast_heart_rate, fatigue, irritability, mood_swings, muscle_weakness, restlessness, sweating, weight_loss | — | Diabetes  | 0.235 |
| Hypoglycemia | 120 | 9 | 111 | 4 | 12 | anxiety, blurred_and_distorted_vision, drying_and_tingling_lips, excessive_hunger, fatigue, headache, irritability, nausea, palpitations, slurred_speech, sweating, vomiting | — | Malaria | 0.25 |
| Hypothyroidism | 120 | 8 | 112 | 6 | 13 | abnormal_menstruation, brittle_nails, cold_hands_and_feets, depression, dizziness, enlarged_thyroid, fatigue, irritability, lethargy, mood_swings, puffy_face_and_eyes, swollen_extremeties, weight_gain | — | Hyperthyroidism | 0.2 |
| Impetigo | 120 | 6 | 114 | 0 | 5 | blister, high_fever, red_sore_around_nose, skin_rash, yellow_crust_ooze | — | Chicken pox | 0.143 |
| Jaundice | 120 | 9 | 111 | 0 | 8 | abdominal_pain, dark_urine, fatigue, high_fever, itching, vomiting, weight_loss, yellowish_skin | — | Hepatitis D | 0.417 |
| Malaria | 120 | 8 | 112 | 1 | 8 | chills, diarrhoea, headache, high_fever, muscle_pain, nausea, sweating, vomiting | — | Typhoid | 0.462 |
| Migraine | 120 | 10 | 110 | 0 | 9 | acidity, blurred_and_distorted_vision, depression, excessive_hunger, headache, indigestion, irritability, stiff_neck, visual_disturbances | — | Hypoglycemia | 0.235 |
| Osteoarthristis | 120 | 7 | 113 | 0 | 6 | hip_joint_pain, joint_pain, knee_pain, neck_pain, painful_walking, swelling_joints | — | Arthritis | 0.222 |
| Paralysis (brain hemorrhage) | 120 | 5 | 115 | 0 | 4 | altered_sensorium, headache, vomiting, weakness_of_one_body_side | — | (vertigo) Paroymsal  Positional Vertigo | 0.25 |
| Peptic ulcer diseae | 120 | 7 | 113 | 0 | 6 | abdominal_pain, indigestion, internal_itching, loss_of_appetite, passage_of_gases, vomiting | — | Chronic cholestasis | 0.3 |
| Pneumonia | 120 | 9 | 111 | 3 | 11 | breathlessness, chest_pain, chills, cough, fast_heart_rate, fatigue, high_fever, malaise, phlegm, rusty_sputum, sweating | — | Tuberculosis | 0.5 |
| Psoriasis | 120 | 7 | 113 | 0 | 6 | inflammatory_nails, joint_pain, silver_like_dusting, skin_peeling, skin_rash, small_dents_in_nails | — | Acne | 0.111 |
| Tuberculosis | 120 | 9 | 111 | 8 | 16 | blood_in_sputum, breathlessness, chest_pain, chills, cough, fatigue, high_fever, loss_of_appetite, malaise, mild_fever, phlegm, sweating, swelled_lymph_nodes, vomiting, weight_loss, yellowing_of_eyes | — | Pneumonia | 0.5 |
| Typhoid | 120 | 9 | 111 | 3 | 11 | abdominal_pain, belly_pain, chills, constipation, diarrhoea, fatigue, headache, high_fever, nausea, toxic_look_(typhos), vomiting | — | Malaria | 0.462 |
| Urinary tract infection | 120 | 5 | 115 | 0 | 4 | bladder_discomfort, burning_micturition, continuous_feel_of_urine, foul_smell_of urine | — | Drug Reaction | 0.125 |
| Varicose veins | 120 | 8 | 112 | 0 | 7 | bruising, cramps, fatigue, obesity, prominent_veins_on_calf, swollen_blood_vessels, swollen_legs | — | Diabetes  | 0.133 |
| hepatitis A | 120 | 9 | 111 | 3 | 11 | abdominal_pain, dark_urine, diarrhoea, joint_pain, loss_of_appetite, mild_fever, muscle_pain, nausea, vomiting, yellowing_of_eyes, yellowish_skin | — | Hepatitis D | 0.667 |

### 2.6.1 Distinct symptom combinations per disease

| Disease | unique combinations | combinations covering the 120 rows |
|---|---:|---|
| (vertigo) Paroymsal  Positional Vertigo | 7 | 17× repetition |
| AIDS | 5 | 24× repetition |
| Acne | 5 | 24× repetition |
| Alcoholic hepatitis | 8 | 15× repetition |
| Allergy | 5 | 24× repetition |
| Arthritis | 6 | 20× repetition |
| Bronchial Asthma | 7 | 17× repetition |
| Cervical spondylosis | 6 | 20× repetition |
| Chicken pox | 10 | 12× repetition |
| Chronic cholestasis | 8 | 15× repetition |
| Common Cold | 9 | 13× repetition |
| Dengue | 10 | 12× repetition |
| Diabetes  | 9 | 13× repetition |
| Dimorphic hemmorhoids(piles) | 6 | 20× repetition |
| Drug Reaction | 6 | 20× repetition |
| Fungal infection | 5 | 24× repetition |
| GERD | 7 | 17× repetition |
| Gastroenteritis | 5 | 24× repetition |
| Heart attack | 5 | 24× repetition |
| Hepatitis B | 9 | 13× repetition |
| Hepatitis C | 7 | 17× repetition |
| Hepatitis D | 10 | 12× repetition |
| Hepatitis E | 9 | 13× repetition |
| Hypertension  | 6 | 20× repetition |
| Hyperthyroidism | 9 | 13× repetition |
| Hypoglycemia | 9 | 13× repetition |
| Hypothyroidism | 8 | 15× repetition |
| Impetigo | 6 | 20× repetition |
| Jaundice | 9 | 13× repetition |
| Malaria | 8 | 15× repetition |
| Migraine | 10 | 12× repetition |
| Osteoarthristis | 7 | 17× repetition |
| Paralysis (brain hemorrhage) | 5 | 24× repetition |
| Peptic ulcer diseae | 7 | 17× repetition |
| Pneumonia | 9 | 13× repetition |
| Psoriasis | 7 | 17× repetition |
| Tuberculosis | 9 | 13× repetition |
| Typhoid | 9 | 13× repetition |
| Urinary tract infection | 5 | 24× repetition |
| Varicose veins | 8 | 15× repetition |
| hepatitis A | 9 | 13× repetition |

## 2.7 Is each disease association clinically plausible?

**This cannot be determined from the repository, and this report does not guess.** Clinical plausibility requires (a) a cited source for the symptom lists and (b) review by a qualified clinician. Neither exists here. What *can* be assessed automatically is **structural** quality, below — a structural pass is not a clinical endorsement.

| Structural check | Result |
|---|---|
| Classes with ≤4 distinct symptoms (under-specified) | **8**: AIDS, Acne, Allergy, Fungal infection, Gastroenteritis, Heart attack, Paralysis (brain hemorrhage), Urinary tract infection |
| Classes with ≥13 distinct symptoms (broad/over-general) | **5**: Common Cold, Dengue, Hepatitis E, Hypothyroidism, Tuberculosis |
| Classes with **no** symptom present in all rows (no stable core) | **27/41** |
| Classes whose symptom pool is ≥50% shared with another class | **7**: Chronic cholestasis, Hepatitis C, Hepatitis D, Hepatitis E, Pneumonia, Tuberculosis, hepatitis A |

Additional structural observations:

- **Every class has exactly 120 rows** — a synthetic balance that does not occur by chance in real cohorts.
- **0 label contradictions** across 304 unique vectors (§2.5) — real clinical data would show some.
- **Symptom sets are nested subsets of a small pool**: e.g. `Common Cold` draws from 17 symptoms across 120 rows, and no row contains a symptom outside that pool.
- The four hepatitis classes plus `Chronic cholestasis` and `Jaundice` share 41–69% of their symptom pools, yet are labelled as distinct classes with no discriminating feature recorded (no lab results, no duration, no exposure history) — the dataset contains **no information by which a clinician could separate them**.

## 2.8 What this dataset can and cannot support

| Use | Supported? | Why |
|---|---|---|
| Demonstrating a symptom→candidate pipeline end-to-end | **Yes** | Labels are self-consistent and the mapping is unambiguous. |
| Reporting 'accuracy' as clinical performance | **No** | No provenance, no independent test set, no patient-level records. |
| Training a model for real medical decisions | **No** | See above; also only 304 distinct inputs. |
| Ranking conditions for a user with 1–2 symptoms | **No** | Rows carry ≥3 symptoms (median 6); 1–2 symptom inputs are out-of-distribution. |
| Providing reference descriptions / care guidance | **Partly** | `description.csv` and `precautions_df.csv` exist but are themselves unattributed — they must be re-sourced (Phase 6). |

## 2.9 Recommended replacement data sources

In ascending order of evidential value:

1. **Clinician-adjudicated local cohort** — prospectively collected presenting complaints with a confirmed diagnosis, split by *patient* (not by row) into train/validation/**frozen external test** sets. This is the only route to a defensible clinical accuracy claim, and it requires ethics/IRB approval.
2. **MIMIC-IV / MIMIC-III (PhysioNet)** — de-identified real ICU and emergency records with ICD-coded diagnoses. Requires credentialing and a data-use agreement. Suitable for extracting symptom→ICD associations with genuine provenance.
3. **i2b2 / n2c2 challenge corpora** — de-identified clinical text with shared, published annotation guidelines; useful for validating that symptom extraction works on real notes.
4. **NHANES (CDC)** — population-level symptom and condition prevalence; useful for calibrating how common a symptom is in the background population (the `P(s)` term an evidence score needs).
5. **Synthea** — an *openly documented* synthetic patient generator. Valuable for testing pipeline plumbing with known ground truth, but **it is synthetic and must never be described as clinical data**.
6. **Published, citable symptom-differential benchmarks** (e.g. SymCat-derived sets used in the diagnostic-reasoning literature) — gives a citable reference point instead of an unattributed CSV.

**Regardless of source, three properties are mandatory before any accuracy number is published:**

- patient-level (or source-level) separation so identical vectors cannot straddle train and test;
- a held-out external test set that is never touched during development;
- label provenance recorded alongside every row.

---

*Generated by `backend/ml/audit_phase2_dataset.py`. No medical facts were invented and no synthetic patient records were created.*