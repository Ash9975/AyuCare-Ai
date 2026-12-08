# Phase 5 — Validation Report
All numbers below are produced by running the real `svc.pkl` against real `Training.csv` rows. **No number here is a claim of clinical accuracy.**
## 5.1 Duplicate and leakage analysis
| Metric | Value |
|---|---|
| Total rows | 4920 |
| **Unique feature vectors** | **304** |
| Exact duplicate rows | 4616 (93.8%) |
| Rows in duplicate groups | 4920 |
| Distinct labels per unique vector (max) | 1 (0 contradictions) |
| Model training rows (`shape_fit_`) | 3444 |
**A random row-level split cannot produce a clean test set here.** With only 304 distinct vectors across 4920 rows, any row-level split places the identical vector in both train and test. This is the classic leakage that makes reported accuracy meaningless.
### Leakage demonstration (random 80/20 row split)
- test rows: 984
- test rows whose vector **also appears in train**: **984 (100.0%)**
## 5.2 Leakage-free grouped (unique-vector) validation
A fresh linear SVC (same hyper-parameters) trained with **unique vectors** kept entirely on one side of an 80/20 split:
| Metric | Train | Grouped test |
|---|---|---|
| Top-1 accuracy | 1.000 | **1.000** |
| Top-3 accuracy | 1.000 | **1.000** |
- **Macro F1: 1.000**
- Macro precision: 1.000  |  Macro recall: 1.000
### Per-condition precision / recall (grouped test)
| Condition | support | precision | recall | F1 |
|---|---|---|---|---|
| Acne | 12 | 1.00 | 1.00 | 1.00 |
| Alcoholic hepatitis | 24 | 1.00 | 1.00 | 1.00 |
| Allergy | 12 | 1.00 | 1.00 | 1.00 |
| Arthritis | 102 | 1.00 | 1.00 | 1.00 |
| Bronchial Asthma | 30 | 1.00 | 1.00 | 1.00 |
| Cervical spondylosis | 18 | 1.00 | 1.00 | 1.00 |
| Chicken pox | 72 | 1.00 | 1.00 | 1.00 |
| Chronic cholestasis | 12 | 1.00 | 1.00 | 1.00 |
| Dengue | 18 | 1.00 | 1.00 | 1.00 |
| Diabetes  | 6 | 1.00 | 1.00 | 1.00 |
| Dimorphic hemmorhoids(piles) | 6 | 1.00 | 1.00 | 1.00 |
| Drug Reaction | 12 | 1.00 | 1.00 | 1.00 |
| Fungal infection | 24 | 1.00 | 1.00 | 1.00 |
| Gastroenteritis | 6 | 1.00 | 1.00 | 1.00 |
| Hepatitis B | 72 | 1.00 | 1.00 | 1.00 |
| Hepatitis C | 78 | 1.00 | 1.00 | 1.00 |
| Hepatitis D | 12 | 1.00 | 1.00 | 1.00 |
| Hepatitis E | 6 | 1.00 | 1.00 | 1.00 |
| Hypertension  | 18 | 1.00 | 1.00 | 1.00 |
| Hyperthyroidism | 6 | 1.00 | 1.00 | 1.00 |
| Hypoglycemia | 18 | 1.00 | 1.00 | 1.00 |
| Hypothyroidism | 24 | 1.00 | 1.00 | 1.00 |
| Jaundice | 12 | 1.00 | 1.00 | 1.00 |
| Malaria | 78 | 1.00 | 1.00 | 1.00 |
| Migraine | 24 | 1.00 | 1.00 | 1.00 |
| Osteoarthristis | 90 | 1.00 | 1.00 | 1.00 |
| Paralysis (brain hemorrhage) | 78 | 1.00 | 1.00 | 1.00 |
| Pneumonia | 6 | 1.00 | 1.00 | 1.00 |
| Psoriasis | 6 | 1.00 | 1.00 | 1.00 |
| Tuberculosis | 12 | 1.00 | 1.00 | 1.00 |
| Urinary tract infection | 30 | 1.00 | 1.00 | 1.00 |
| hepatitis A | 12 | 1.00 | 1.00 | 1.00 |
## 5.3 Class imbalance
- classes: 41
- rows per class: min 120, max 120, **perfectly balanced** (1 distinct count(s))
- Imbalance is **not** a problem in this dataset; over-representation is the opposite problem — each class contributes only **7.4 unique vectors on average**.
## 5.4 Confusion matrix (grouped test)
Stored as JSON in `reports/confusion_matrix.json` (`labels`, `matrix`).
### Most frequent confusions
No cross-class confusions on the grouped test set.
## 5.5 Performance on incomplete / ambiguous inputs
Taking each unique test vector and **dropping symptoms at random** to simulate a user who reports only some of what they have:
| symptoms retained | top-1 accuracy |
|---|---|
| 2 | 0.510 |
| 3 | 0.545 |
| 4 | 0.606 |
| 6 | 0.802 |
| 8 | 0.948 |
## 5.6 Behaviour on a single generic symptom
| single symptom | model top-1 | #distinct conditions across all 132 single-symptom inputs |
|---|---|---|
| cough | AIDS | — |
| fatigue | AIDS | — |
| headache | Paralysis (brain hemorrhage) | — |
| high_fever | AIDS | — |
| vomiting | Heart attack | — |
Distinct top-1 conditions across the 5 generic single symptoms: **3** (AIDS, Heart attack, Paralysis (brain hemorrhage)). A model that answers 'AIDS' to cough, fever and vomiting alike is not using the symptom.
## 5.7 Calibration
`svc.pkl` was fitted with **`probability=False`**, so it exposes no predict_proba. Any percentage shown to a user would be a fabricated transformation of a decision-function margin. The pipeline therefore reports **no probabilities at all** — only qualitative signals (`information_level`, leave-one-out `stability`).
Calibration analysis (reliability diagrams, Brier score, ECE) is **not applicable** until a model is trained with calibrated probabilities on leakage-free, clinically sourced data.
## 5.8 Can clinical accuracy be established?
**No.** Clinical accuracy cannot be established from this repository:
1. The dataset has **no cited source** — it is an unattributed symptom→disease matrix with no patient-level records, no demographics, no outcomes and no provenance.
2. It carries only **304 unique vectors** behind 4,920 rows, so the apparent sample size is inflated ~16×.
3. The original hold-out is **gone** (`shape_fit_`=3,444, no `Testing.csv`).
4. There is **no external, independent, clinically labelled cohort** to evaluate against.
Top-1 / top-3 / macro-F1 numbers above describe **agreement with this dataset's own labels**, not diagnostic correctness. Treating them as medical performance would be a misrepresentation.