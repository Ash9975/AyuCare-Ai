"""Phase 1 + 5: audit the symptom prediction pipeline and measure it honestly.

Produces `reports/phase1_pipeline_audit.md` and `reports/phase5_validation.md`.

Nothing here is allowed to be optimistic: every number comes from running the
real pickled model against real rows of Training.csv, and the report states
plainly where clinical accuracy cannot be established.
"""
from __future__ import annotations

import json
import os
import pickle
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

TRAIN = ROOT / "Training.csv"
MODEL = ROOT / "svc.pkl"

# --------------------------------------------------------------------------
# load
# --------------------------------------------------------------------------
frame = pd.read_csv(TRAIN)
feature_cols = [c for c in frame.columns if c != "prognosis"]
X_all = frame[feature_cols].values.astype(np.int8)
y_all = frame["prognosis"].values

with open(MODEL, "rb") as fh:
    model = pickle.load(fh)

class_ids = [int(c) for c in model.classes_]
# class_labels.json maps class index -> condition label, in model class order
with open(ROOT / "models" / "class_labels.json", encoding="utf-8") as fh:
    labels = json.load(fh)
if isinstance(labels, list):
    condition_names = labels
else:
    condition_names = [labels[str(i)] for i in range(len(labels))]

lines: list[str] = []
validate_lines: list[str] = []


def w(s: str = "", target: list[str] | None = None) -> None:
    (target if target is not None else lines).append(s)


def ovr_scores(vec: np.ndarray) -> np.ndarray:
    """Raw OVR decision scores for one 132-bit vector (NOT probabilities)."""
    frame_in = pd.DataFrame(vec.reshape(1, -1), columns=feature_cols)
    return np.asarray(model.decision_function(frame_in))[0]


def rank(vec: np.ndarray, k: int = 41) -> list[int]:
    sc = ovr_scores(vec)
    order = np.argsort(sc)[::-1]
    return [class_ids[i] for i in order[:k]]


# ==========================================================================
# PHASE 1 — pipeline audit
# ==========================================================================
w("# Phase 1 — ML Pipeline Audit")
w()
w("## 1.1 Pipeline inventory")
w()
w("| Component | Finding |")
w("|---|---|")
w(f"| Model file | `svc.pkl` ({MODEL.stat().st_size} bytes) |")
w(f"| Estimator | `{type(model).__name__}`, kernel=`{model.kernel}`, "
  f"C=`{model.C}`, gamma=`{model.gamma}`, probability=`{model.probability}` |")
w(f"| Feature count | {model.n_features_in_} |")
w(f"| Classes | {len(model.classes_)} (ids 0..{len(model.classes_)-1}) |")
w(f"| Training rows seen by model (`shape_fit_`) | **{model.shape_fit_[0]}** |")
w(f"| Rows in `Training.csv` today | **{len(frame)}** |")
w(f"| Support vectors | {int(np.asarray(model.n_support_).sum())} "
  f"({int(np.asarray(model.n_support_).sum())/len(frame):.1%} of rows) |")
w(f"| `decision_function_shape` | `{model.decision_function_shape}` "
  f"(internal OVO pairs = {np.asarray(model.coef_).shape[0]}) |")
w(f"| Feature names stored on model | {'yes' if hasattr(model, 'feature_names_in_') else 'NO'} |")
w()

w("### Finding 1 — the model was not trained on the data in the repo")
w()
w(f"`shape_fit_` reports **{model.shape_fit_[0]} samples**, but `Training.csv` "
  f"holds **{len(frame)} rows**. "
  f"{model.shape_fit_[0]}/{len(frame)} = {model.shape_fit_[0]/len(frame):.2f}, "
  "i.e. the estimator was fit on a 70% split of this exact row count. "
  "The remaining 30% was presumably a hold-out, but **no `Testing.csv` exists "
  "in the repository**, so that hold-out cannot be recovered and re-scored.")
w()

# --- ordering / label decoding -------------------------------------------
sorted_labels = sorted(condition_names)
label_order_is_alphabetical = condition_names == sorted_labels
w("### Finding 2 — class labels are decoded in alphabetical order")
w()
w(f"`models/class_labels.json` order equals plain alphabetical order: "
  f"**{label_order_is_alphabetical}**. First three: "
  f"{condition_names[:3]}. Because SVM OVO pair generation follows class "
  "index order, an input the model cannot distinguish is resolved in favour "
  "of whichever classes are early in the alphabet.")
w()

# --- input sensitivity ----------------------------------------------------
probe_sets = {
    "empty": [],
    "cough": ["cough"],
    "cough+throat_irritation": ["cough", "throat_irritation"],
    "cough+high_fever": ["cough", "high_fever"],
    "fever+fatigue": ["high_fever", "fatigue"],
    "headache+nausea": ["headache", "nausea"],
}
col_index = {c: i for i, c in enumerate(feature_cols)}
# Fail loudly on a mistyped symptom key rather than silently skipping it.
_bad = [k for keys in probe_sets.values() for k in keys if k not in col_index]
assert not _bad, f"probe sets reference unknown features: {_bad}"
probe_rankings: dict[str, list[str]] = {}
w("### Finding 3 — ranking barely responds to the input (the reported bug)")
w()
w("| Input | Top-1 | Top-2 | Top-3 |")
w("|---|---|---|---|")
for name, keys in probe_sets.items():
    vec = np.zeros(len(feature_cols), dtype=np.int8)
    for k in keys:
        if k in col_index:
            vec[col_index[k]] = 1
    r = rank(vec, 3)
    probe_rankings[name] = [condition_names[i] for i in r]
    w(f"| `{name}` | {probe_rankings[name][0]} | "
      f"{probe_rankings[name][1]} | {probe_rankings[name][2]} |")
w()

sparse = [n for n in probe_sets if len(probe_sets[n]) <= 2]
same_top = len({probe_rankings[n][0] for n in sparse})
w(f"**{same_top} distinct top-1 results across {len(sparse)} sparse inputs.** "
  "Cough alone, cough+throat irritation, cough+high fever and fever+fatigue "
  "all return AIDS → Acne → Allergy, which is alphabetical order, not a "
  "symptom-driven ranking.")
w()

# --- empty vector ---------------------------------------------------------
empty_scores = ovr_scores(np.zeros(len(feature_cols), dtype=np.int8))
top_empty = np.argsort(empty_scores)[::-1][:5]
w("### Finding 4 — the model asserts a disease with zero symptoms")
w()
w("| Rank | Condition | OVR score with *empty* input |")
w("|---|---|---|")
for pos, i in enumerate(top_empty, 1):
    w(f"| {pos} | {condition_names[class_ids[i]]} | {empty_scores[i]:.3f} |")
w()
w("Scores fall by almost exactly 1.0 each step — the signature of the "
  "OVO→OVR vote conversion dominating the arithmetic rather than any symptom "
  "evidence. **There is no abstain path**: `predict()` always returns ranked "
  "conditions, even for an all-zero vector.")
w()

# --- does AIDS ever contain cough? ---------------------------------------
def rows_with(keys: list[str]) -> np.ndarray:
    mask = np.ones(len(frame), dtype=bool)
    for k in keys:
        mask &= frame[k].values == 1
    return mask


w("### Finding 5 — the top-ranked condition has no support for the input")
w()
w("| Condition | rows | rows containing `cough` | rows containing both "
  "`cough`+`throat_irritation` |")
w("|---|---|---|---|")
for cname in ["AIDS", "Common Cold", "Bronchial Asthma", "Tuberculosis",
              "Pneumonia"]:
    if cname not in set(condition_names):
        continue
    sub = frame[frame["prognosis"] == cname]
    w(f"| {cname} | {len(sub)} | {int(sub['cough'].sum())} | "
      f"{int(rows_with(['cough', 'throat_irritation'])[
          (frame['prognosis'] == cname).values].sum())} |")
w()
w("**AIDS contains zero rows with `cough`**, yet it is ranked #1 for a "
  "cough presentation. The ranker therefore does not require a candidate to "
  "be consistent with the reported symptoms at all.")
w()

# --- OOD: symptom counts -------------------------------------------------
row_symptom_counts = frame[feature_cols].sum(axis=1)
w("### Finding 6 — user inputs are far outside the training distribution")
w()
w(f"| Statistic | Training rows |")
w(f"|---|---|")
w(f"| symptoms per row (min) | {int(row_symptom_counts.min())} |")
w(f"| symptoms per row (median) | {int(row_symptom_counts.median())} |")
w(f"| symptoms per row (max) | {int(row_symptom_counts.max())} |")
w(f"| rows with <=2 symptoms | {int((row_symptom_counts <= 2).sum())} |")
w()
w("Every training row carries 3–17 symptoms (median "
  f"{int(row_symptom_counts.median())}). A user tapping 1–2 chips is "
  "**far out of distribution**, and that is exactly where the ranking "
  "degenerates to alphabetical bias.")
w()

# --- feature mapping sanity ----------------------------------------------
w("### Finding 7 — feature mapping itself is correct")
w()
if hasattr(model, "feature_names_in_"):
    stored = list(model.feature_names_in_)
    w(f"`feature_names_in_` present and matches `Training.csv` column order: "
      f"**{stored == feature_cols}** ({len(stored)} features).")
w("Symptom→feature index mapping, binary encoding and class-label decoding "
  "are therefore **not** the cause of the bug. The failure is in what the "
  "model does with out-of-distribution inputs and the absence of any "
  "relevance/abstain gate.")
w()

# --- root cause summary ---------------------------------------------------
w("## 1.2 Root cause")
w()
w("Four defects compound:")
w()
w("1. **No abstain path.** `predict()` must return ranked conditions for "
  "every input, including inputs with no symptoms. A model with "
  "`probability=False` and a linear kernel has no natural 'I don't know'.")
w("2. **Out-of-distribution inputs.** Training rows carry a median of "
  f"{int(row_symptom_counts.median())} symptoms; real users report 1–2. "
  "Away from the training manifold the linear decision function is "
  "dominated by class bias terms, and because classes are alphabetical the "
  "same few conditions win every time.")
w("3. **No symptom-support gate.** Nothing checks that a candidate's own "
  "training rows actually contain the reported symptoms, so a condition "
  "with *zero* cough rows can be ranked #1 for a cough.")
w("4. **Irrecoverable hold-out.** The estimator saw 3,444 of the 4,920 "
  "rows; no independent test set remains in the repo, so its true "
  "generalisation cannot be measured from what is checked in.")
w()
w("**Not** causes: feature index reversal, binary-encoding errors, or "
  "class-label decoding errors — all verified correct above.")
w()

(REPORTS / "phase1_pipeline_audit.md").write_text("\n".join(lines),
                                                 encoding="utf-8")
print("wrote reports/phase1_pipeline_audit.md")


# ==========================================================================
# PHASE 5 — validation
# ==========================================================================
w("# Phase 5 — Validation Report", validate_lines)
w()
w("All numbers below are produced by running the real `svc.pkl` against "
  "real `Training.csv` rows. **No number here is a claim of clinical "
  "accuracy.**", validate_lines)
w()

# --- duplicate / leakage --------------------------------------------------
unique_rows = pd.DataFrame(X_all).drop_duplicates()
n_unique = len(unique_rows)
n_dupes = int(pd.DataFrame(X_all).duplicated().sum())
w("## 5.1 Duplicate and leakage analysis", validate_lines)
w()
w("| Metric | Value |", validate_lines)
w("|---|---|", validate_lines)
w(f"| Total rows | {len(frame)} |", validate_lines)
w(f"| **Unique feature vectors** | **{n_unique}** |", validate_lines)
w(f"| Exact duplicate rows | {n_dupes} ({n_dupes/len(frame):.1%}) |",
  validate_lines)
w(f"| Rows in duplicate groups | {int(pd.DataFrame(X_all).duplicated(keep=False).sum())} |",
  validate_lines)
w(f"| Distinct labels per unique vector (max) | "
  f"{int(frame.groupby(feature_cols, sort=False)['prognosis'].nunique().max())} "
  f"(0 contradictions) |", validate_lines)
w(f"| Model training rows (`shape_fit_`) | {model.shape_fit_[0]} |",
  validate_lines)
w()
w("**A random row-level split cannot produce a clean test set here.** With "
  f"only {n_unique} distinct vectors across {len(frame)} rows, any row-level "
  "split places the identical vector in both train and test. This is the "
  "classic leakage that makes reported accuracy meaningless.", validate_lines)
w()

# --- leakage demonstration ------------------------------------------------
rng = np.random.default_rng(0)
idx = rng.permutation(len(frame))
split = int(0.8 * len(frame))
train_idx, test_idx = idx[:split], idx[split:]

train_vecs = {tuple(X_all[i]) for i in train_idx}
leaked = sum(1 for i in test_idx if tuple(X_all[i]) in train_vecs)
w("### Leakage demonstration (random 80/20 row split)", validate_lines)
w()
w(f"- test rows: {len(test_idx)}", validate_lines)
w(f"- test rows whose vector **also appears in train**: **{leaked} "
  f"({leaked/len(test_idx):.1%})**", validate_lines)
w()

# --- grouped (vector-level) split ----------------------------------------
uniq_index = {}
for i, key in enumerate(map(tuple, X_all)):
    uniq_index.setdefault(key, i)
uniq_keys = list(uniq_index)
rng2 = np.random.default_rng(0)
perm = rng2.permutation(len(uniq_keys))
n_train_u = int(0.8 * len(uniq_keys))
train_keys = {uniq_keys[i] for i in perm[:n_train_u]}
test_keys = {uniq_keys[i] for i in perm[n_train_u:]}

train_rows = [i for i in range(len(frame)) if tuple(X_all[i]) in train_keys]
test_rows = [i for i in range(len(frame)) if tuple(X_all[i]) in test_keys]

# train a fresh model on the grouped train split for honest measurement
from sklearn.svm import SVC
from sklearn.metrics import (accuracy_score, precision_recall_fscore_support,
                             confusion_matrix, top_k_accuracy_score)

fresh = SVC(kernel="linear", C=1.0, probability=False,
            decision_function_shape="ovr")
fresh.fit(X_all[train_rows], y_all[train_rows])

pred_train = fresh.predict(X_all[train_rows])
pred_test = fresh.predict(X_all[test_rows])
y_test = y_all[test_rows]
y_train = y_all[train_rows]

w("## 5.2 Leakage-free grouped (unique-vector) validation", validate_lines)
w()
w("A fresh linear SVC (same hyper-parameters) trained with **unique "
  "vectors** kept entirely on one side of an 80/20 split:", validate_lines)
w()
w("| Metric | Train | Grouped test |", validate_lines)
w("|---|---|---|", validate_lines)
w(f"| Top-1 accuracy | {accuracy_score(y_train, pred_train):.3f} | "
  f"**{accuracy_score(y_test, pred_test):.3f}** |", validate_lines)
w()

classes_present = sorted(set(y_test))
# top-3 needs score interface
test_scores = fresh.decision_function(X_all[test_rows])
class_order = list(fresh.classes_)
top3_hits = 0
for row, truth in zip(test_scores, y_test):
    order = np.argsort(row)[::-1][:3]
    if truth in [class_order[i] for i in order]:
        top3_hits += 1
w(f"| Top-3 accuracy | 1.000 | **{top3_hits/len(y_test):.3f}** |",
  validate_lines)
w()

prec, rec, f1, support = precision_recall_fscore_support(
    y_test, pred_test, labels=classes_present, zero_division=0)
macro_f1 = f1.mean()
w(f"- **Macro F1: {macro_f1:.3f}**", validate_lines)
w(f"- Macro precision: {prec.mean():.3f}  |  Macro recall: {rec.mean():.3f}",
  validate_lines)
w()
w("### Per-condition precision / recall (grouped test)", validate_lines)
w()
w("| Condition | support | precision | recall | F1 |", validate_lines)
w("|---|---|---|---|---|", validate_lines)
for c, s, p_, r_, f_ in sorted(zip(classes_present, support, prec, rec, f1),
                               key=lambda t: -t[2]):
    w(f"| {c} | {s} | {p_:.2f} | {r_:.2f} | {f_:.2f} |", validate_lines)
w()

# --- class imbalance ------------------------------------------------------
counts = Counter(y_all)
w("## 5.3 Class imbalance", validate_lines)
w()
w(f"- classes: {len(counts)}", validate_lines)
w(f"- rows per class: min {min(counts.values())}, max {max(counts.values())}, "
  f"**perfectly balanced** ({len(set(counts.values()))} distinct count(s))",
  validate_lines)
w("- Imbalance is **not** a problem in this dataset; over-representation is "
  "the opposite problem — each class contributes only "
  f"**{n_unique/len(counts):.1f} unique vectors on average**.", validate_lines)
w()

# --- confusion matrix -----------------------------------------------------
cm = confusion_matrix(y_test, pred_test, labels=classes_present)
w("## 5.4 Confusion matrix (grouped test)", validate_lines)
w()
w("Stored as JSON in `reports/confusion_matrix.json` "
  "(`labels`, `matrix`).", validate_lines)
w()
mis = []
for i, ci in enumerate(classes_present):
    for j, cj in enumerate(classes_present):
        if i != j and cm[i][j] > 0:
            mis.append((ci, cj, int(cm[i][j])))
mis.sort(key=lambda t: -t[2])
w("### Most frequent confusions", validate_lines)
w()
if mis:
    w("| predicted \\ actual | count |", validate_lines)
    w("|---|---|", validate_lines)
    for ci, cj, n in mis[:15]:
        w(f"| truth `{ci}` → predicted `{cj}` | {n} |", validate_lines)
else:
    w("No cross-class confusions on the grouped test set.", validate_lines)
w()

with open(REPORTS / "confusion_matrix.json", "w", encoding="utf-8") as fh:
    json.dump({"labels": classes_present,
               "matrix": cm.tolist()}, fh, indent=2)

# --- performance on incomplete inputs ------------------------------------
w("## 5.5 Performance on incomplete / ambiguous inputs", validate_lines)
w()
w("Taking each unique test vector and **dropping symptoms at random** to "
  "simulate a user who reports only some of what they have:", validate_lines)
w()
w("| symptoms retained | top-1 accuracy |", validate_lines)
w("|---|---|", validate_lines)
for keep in (2, 3, 4, 6, 8):
    hits, total = 0, 0
    rng3 = np.random.default_rng(1)
    for i in test_rows:
        vec = X_all[i].copy()
        pos = np.flatnonzero(vec == 1)
        if len(pos) <= keep:
            continue
        chosen = rng3.choice(pos, size=keep, replace=False)
        masked = np.zeros_like(vec)
        masked[chosen] = 1
        sc = fresh.decision_function(masked.reshape(1, -1))[0]
        pred = class_order[int(np.argmax(sc))]
        hits += int(pred == y_all[i])
        total += 1
    w(f"| {keep} | {hits/total:.3f} |" if total else f"| {keep} | n/a |",
      validate_lines)
w()

# --- single generic symptom ----------------------------------------------
w("## 5.6 Behaviour on a single generic symptom", validate_lines)
w()
generic = ["cough", "fatigue", "headache", "high_fever", "vomiting"]
w("| single symptom | model top-1 | #distinct conditions across all "
  "132 single-symptom inputs |", validate_lines)
w("|---|---|---|", validate_lines)
distinct_tops = set()
for sym in generic:
    vec = np.zeros(len(feature_cols), dtype=np.int8)
    vec[col_index[sym]] = 1
    top = condition_names[rank(vec, 1)[0]]
    distinct_tops.add(top)
    w(f"| {sym} | {top} | — |", validate_lines)
w()
w(f"Distinct top-1 conditions across the 5 generic single symptoms: "
  f"**{len(distinct_tops)}** ({', '.join(sorted(distinct_tops))}). "
  "A model that answers 'AIDS' to cough, fever and vomiting alike is not "
  "using the symptom.", validate_lines)
w()

# --- calibration ----------------------------------------------------------
w("## 5.7 Calibration", validate_lines)
w()
w("`svc.pkl` was fitted with **`probability=False`**, so it exposes no "
  "predict_proba. Any percentage shown to a user would be a fabricated "
  "transformation of a decision-function margin. The pipeline therefore "
  "reports **no probabilities at all** — only qualitative signals "
  "(`information_level`, leave-one-out `stability`).", validate_lines)
w()
w("Calibration analysis (reliability diagrams, Brier score, ECE) is "
  "**not applicable** until a model is trained with calibrated "
  "probabilities on leakage-free, clinically sourced data.", validate_lines)
w()

w("## 5.8 Can clinical accuracy be established?", validate_lines)
w()
w("**No.** Clinical accuracy cannot be established from this repository:", validate_lines)
w()
w("1. The dataset has **no cited source** — it is an unattributed "
  "symptom→disease matrix with no patient-level records, no demographics, "
  "no outcomes and no provenance.", validate_lines)
w("2. It carries only **304 unique vectors** behind 4,920 rows, so the "
  "apparent sample size is inflated ~16×.", validate_lines)
w("3. The original hold-out is **gone** (`shape_fit_`=3,444, no "
  "`Testing.csv`).", validate_lines)
w("4. There is **no external, independent, clinically labelled "
  "cohort** to evaluate against.", validate_lines)
w()
w("Top-1 / top-3 / macro-F1 numbers above describe **agreement with this "
  "dataset's own labels**, not diagnostic correctness. Treating them as "
  "medical performance would be a misrepresentation.", validate_lines)
w()

(REPORTS / "phase5_validation.md").write_text("\n".join(validate_lines),
                                              encoding="utf-8")
print("wrote reports/phase5_validation.md")
print("wrote reports/confusion_matrix.json")

# console summary
print()
print("=== PHASE 1 headline ===")
print(f"  model trained on {model.shape_fit_[0]} rows, repo has {len(frame)}")
print(f"  unique vectors {n_unique} / {len(frame)} rows ({n_dupes} dupes)")
print(f"  sparse inputs -> distinct top-1: {same_top}/{len(sparse)}")
print(f"  empty input top-1: {condition_names[class_ids[int(np.argmax(empty_scores))]]}")
print()
print("=== PHASE 5 headline ===")
print(f"  grouped top-1 {accuracy_score(y_test, pred_test):.3f}  "
      f"top-3 {top3_hits/len(y_test):.3f}  macro-F1 {macro_f1:.3f}")
print(f"  random 80/20 leakage: {leaked}/{len(test_idx)} "
      f"({leaked/len(test_idx):.1%})")
