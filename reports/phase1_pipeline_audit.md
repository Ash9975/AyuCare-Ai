# Phase 1 — ML Pipeline Audit

## 1.1 Pipeline inventory

| Component | Finding |
|---|---|
| Model file | `svc.pkl` (389293 bytes) |
| Estimator | `SVC`, kernel=`linear`, C=`1.0`, gamma=`scale`, probability=`False` |
| Feature count | 132 |
| Classes | 41 (ids 0..40) |
| Training rows seen by model (`shape_fit_`) | **3444** |
| Rows in `Training.csv` today | **4920** |
| Support vectors | 267 (5.4% of rows) |
| `decision_function_shape` | `ovr` (internal OVO pairs = 820) |
| Feature names stored on model | yes |

### Finding 1 — the model was not trained on the data in the repo

`shape_fit_` reports **3444 samples**, but `Training.csv` holds **4920 rows**. 3444/4920 = 0.70, i.e. the estimator was fit on a 70% split of this exact row count. The remaining 30% was presumably a hold-out, but **no `Testing.csv` exists in the repository**, so that hold-out cannot be recovered and re-scored.

### Finding 2 — class labels are decoded in alphabetical order

`models/class_labels.json` order equals plain alphabetical order: **True**. First three: ['(vertigo) Paroymsal  Positional Vertigo', 'AIDS', 'Acne']. Because SVM OVO pair generation follows class index order, an input the model cannot distinguish is resolved in favour of whichever classes are early in the alphabet.

### Finding 3 — ranking barely responds to the input (the reported bug)

| Input | Top-1 | Top-2 | Top-3 |
|---|---|---|---|
| `empty` | AIDS | Acne | Allergy |
| `cough` | AIDS | Acne | Allergy |
| `cough+throat_irritation` | AIDS | Acne | Allergy |
| `cough+high_fever` | AIDS | Bronchial Asthma | Impetigo |
| `fever+fatigue` | AIDS | Bronchial Asthma | Impetigo |
| `headache+nausea` | Paralysis (brain hemorrhage) | (vertigo) Paroymsal  Positional Vertigo | Hypertension  |

**2 distinct top-1 results across 6 sparse inputs.** Cough alone, cough+throat irritation, cough+high fever and fever+fatigue all return AIDS → Acne → Allergy, which is alphabetical order, not a symptom-driven ranking.

### Finding 4 — the model asserts a disease with zero symptoms

| Rank | Condition | OVR score with *empty* input |
|---|---|---|
| 1 | AIDS | 40.313 |
| 2 | Acne | 39.313 |
| 3 | Allergy | 38.313 |
| 4 | Fungal infection | 37.314 |
| 5 | Heart attack | 36.316 |

Scores fall by almost exactly 1.0 each step — the signature of the OVO→OVR vote conversion dominating the arithmetic rather than any symptom evidence. **There is no abstain path**: `predict()` always returns ranked conditions, even for an all-zero vector.

### Finding 5 — the top-ranked condition has no support for the input

| Condition | rows | rows containing `cough` | rows containing both `cough`+`throat_irritation` |
|---|---|---|---|
| AIDS | 120 | 0 | 0 |
| Common Cold | 120 | 114 | 114 |
| Bronchial Asthma | 120 | 108 | 0 |
| Tuberculosis | 120 | 114 | 0 |
| Pneumonia | 120 | 114 | 0 |

**AIDS contains zero rows with `cough`**, yet it is ranked #1 for a cough presentation. The ranker therefore does not require a candidate to be consistent with the reported symptoms at all.

### Finding 6 — user inputs are far outside the training distribution

| Statistic | Training rows |
|---|---|
| symptoms per row (min) | 3 |
| symptoms per row (median) | 6 |
| symptoms per row (max) | 17 |
| rows with <=2 symptoms | 0 |

Every training row carries 3–17 symptoms (median 6). A user tapping 1–2 chips is **far out of distribution**, and that is exactly where the ranking degenerates to alphabetical bias.

### Finding 7 — feature mapping itself is correct

`feature_names_in_` present and matches `Training.csv` column order: **True** (132 features).
Symptom→feature index mapping, binary encoding and class-label decoding are therefore **not** the cause of the bug. The failure is in what the model does with out-of-distribution inputs and the absence of any relevance/abstain gate.

## 1.2 Root cause

Four defects compound:

1. **No abstain path.** `predict()` must return ranked conditions for every input, including inputs with no symptoms. A model with `probability=False` and a linear kernel has no natural 'I don't know'.
2. **Out-of-distribution inputs.** Training rows carry a median of 6 symptoms; real users report 1–2. Away from the training manifold the linear decision function is dominated by class bias terms, and because classes are alphabetical the same few conditions win every time.
3. **No symptom-support gate.** Nothing checks that a candidate's own training rows actually contain the reported symptoms, so a condition with *zero* cough rows can be ranked #1 for a cough.
4. **Irrecoverable hold-out.** The estimator saw 3,444 of the 4,920 rows; no independent test set remains in the repo, so its true generalisation cannot be measured from what is checked in.

**Not** causes: feature index reversal, binary-encoding errors, or class-label decoding errors — all verified correct above.
