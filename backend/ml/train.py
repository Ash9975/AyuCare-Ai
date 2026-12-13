"""Train the SVC on the provenance-tiered dataset, with an honest evaluation.

What the original evaluation got wrong
--------------------------------------

The notebook fitted ``SVC`` on ``Training.csv`` and reported
``accuracy = 1.0`` from ``train_test_split(test_size=0.3, random_state=20)``.
Phase 1 measured why that number meant nothing: 4 920 rows collapsed to only
304 distinct profiles, and **100% of the test profiles also appeared in
train**. The score was an artifact of duplicated rows.

What this evaluation found instead
----------------------------------

Deduplication removes the exact-duplicate leak, but it exposes a structural
problem that cannot be split away.  On the rebuilt 195-profile set:

* every pair of profiles **of the same condition** is at Hamming distance
  **1 or 2** -- the maximum within-class distance is 2;
* the closest pair **of different conditions** is at distance **4**;
* single-linkage clustering at radius 1 already yields **25 groups for 25
  classes**, and every group is pure.

So the natural leakage control -- "never let near-duplicates straddle the
split" -- collapses each class into one group, and a group-held-out split
would require the model to predict classes it was never trained on.  That
evaluation does not exist for a closed-set classifier, and this script says
so rather than reporting a number that looks rigorous and is not.

What is reported instead:

1. **Structural separability** -- the distance gap that makes the task
   trivially separable.  This is the headline: accuracy near 1.0 is
   guaranteed by the shape of the data, so accuracy alone cannot testify to
   model skill.
2. **Stratified 5-fold out-of-fold scores** with a per-test-row audit of how
   far every test profile sat from its nearest training profile.  Exact
   duplicates between folds abort the run.
3. **The near-twin coverage fact** -- no test profile lacks a near-identical
   training twin, so the data cannot answer "does this work on a
   presentation it has never seen?"  That question is left open, not
   answered with a flattering number.
4. **The original methodology, reproduced for contrast.**

No probability is produced: ``SVC(probability=True)`` was not used, so
``predict_proba`` would be a fabricated transform of a decision margin.

Run from the project root::

    python -m backend.ml.train
"""

from __future__ import annotations

import json
import pickle
import warnings
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.svm import SVC

from backend.ml.dataset import PROCESSED_DIR, ROOT, PROCESSED_LABEL_COL

warnings.filterwarnings("ignore")

TRAINING = PROCESSED_DIR / "training.csv"
PROVENANCE = PROCESSED_DIR / "class_provenance.json"
PHASE1 = ROOT / "reports" / "phase1_dataset_audit.json"

MODEL_OUT = ROOT / "models" / "svc.pkl"
# class_labels.json is written by backend.ml.build_assets, not here -- one
# writer, so the file the predictor reads can never drift from the file the
# cross-check against main.diseases_list compares against.
TRAINING_METADATA_OUT = ROOT / "models" / "training_metadata.json"
REPORT_JSON = ROOT / "reports" / "model_evaluation.json"
REPORT_MD = ROOT / "reports" / "model_evaluation.md"

N_SPLITS = 5
RANDOM_STATE = 20
# Radius at which two profiles count as the same clinical presentation for
# the purposes of the near-duplicate audit.
NEAR_DUP_RADIUS = 2

# Written to the JSON report and rendered into the Markdown one, so the two
# can never disagree about what this evaluation does not establish.
KNOWN_LIMITATIONS = [
    "No patient data: the rows are symptom-profile associations collapsed "
    "from a duplicated legacy matrix. There are no records, outcomes, "
    "demographics or clinicians behind any of them.",
    "14 of 25 classes are uncited (tier 2): their symptom associations "
    "cannot be attributed to a published source. They are labelled uncited "
    "in datasets/processed/class_provenance.json and in the API payload.",
    "The 132-feature vocabulary is inherited from the legacy matrix, not "
    "chosen: what the model can express is bounded by a list nobody wrote "
    "a rationale for. External sources mapped into it at 65.8% (DDXPlus) "
    "and 39.4% (HPO); the unmapped remainder is listed in "
    "reports/unmapped_symptoms.md.",
    "Reference text shown beside a prediction is quoted NHS wording "
    "reproduced under the Open Government Licence v3.0 "
    "(datasets/reference/SOURCES.md); nobody has checked it against this "
    "product, and Drug Reaction has no source text at all and shows an "
    "explicit fallback instead.",
    "Accuracy here measures separability, not skill: with a within-class "
    f"maximum of {NEAR_DUP_RADIUS} and a between-class minimum of 4, any "
    "classifier that can see the distance scores 1.0, and the dataset "
    "contains no presentation it has never seen.",
]


# --------------------------------------------------------------------------- #
# distances and structure
# --------------------------------------------------------------------------- #
def pairwise_distances(X: np.ndarray) -> np.ndarray:
    """Hamming distance between every pair of profiles (n is small here)."""
    n = len(X)
    D = np.zeros((n, n), dtype=np.int16)
    for i in range(n):
        D[i] = np.count_nonzero(X != X[i], axis=1)
    return D


def structural_analysis(X: np.ndarray, y: np.ndarray,
                        D: np.ndarray) -> Dict[str, object]:
    """The distance gap that decides whether the task is separable at all."""
    within_max = 0
    cross_min = int(D.max()) + 1
    for i in range(len(X)):
        for j in range(i + 1, len(X)):
            if y[i] == y[j]:
                within_max = max(within_max, int(D[i, j]))
            else:
                cross_min = min(cross_min, int(D[i, j]))

    # Single-linkage clusters at the near-duplicate radius.  If the number of
    # clusters equals the number of classes, a group-held-out split is
    # impossible for a closed-set classifier.
    parent = list(range(len(X)))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i in range(len(X)):
        for j in range(i + 1, len(X)):
            if D[i, j] <= NEAR_DUP_RADIUS:
                ra, rb = find(i), find(j)
                if ra != rb:
                    parent[rb] = ra
    clusters: Dict[int, List[int]] = defaultdict(list)
    for i in range(len(X)):
        clusters[find(i)].append(i)
    pure = sum(1 for members in clusters.values()
               if len({y[m] for m in members}) == 1)

    # How many profiles have no near-identical twin of their own class.
    # Leave-one-out evaluation is only meaningful for those.
    no_twin = sum(
        1 for i in range(len(X))
        if not any(j != i and y[j] == y[i] and D[i, j] <= NEAR_DUP_RADIUS
                   for j in range(len(X)))
    )

    separable = cross_min > within_max
    return {
        "within_class_max_distance": within_max,
        "cross_class_min_distance": cross_min,
        "gap": cross_min - within_max,
        "linearly_separable_by_distance": bool(separable),
        "near_duplicate_radius": NEAR_DUP_RADIUS,
        "clusters_at_radius": len(clusters),
        "clusters_pure": pure,
        "n_classes": len(set(y.tolist())),
        "group_held_out_split_possible": bool(
            len(clusters) > len(set(y.tolist()))),
        "profiles_without_a_near_twin": no_twin,
        "profiles_total": int(len(X)),
        "conclusion": (
            "Every same-class profile pair sits at distance <= "
            f"{within_max} while the closest different-class pair sits at "
            f"{cross_min}. The classes are therefore separable by distance "
            "alone, so a high accuracy is guaranteed by the shape of the "
            "data and is not evidence of model skill. Because clustering at "
            f"radius {NEAR_DUP_RADIUS} yields {len(clusters)} clusters for "
            f"{len(set(y.tolist()))} classes, no group-held-out split exists "
            "for a closed-set classifier: holding groups out would mean "
            "testing on classes never seen in training. The dataset cannot "
            "estimate performance on presentations it has never seen -- "
            f"only {no_twin} of {len(X)} profiles lack a near twin."
        ),
    }


# --------------------------------------------------------------------------- #
# leakage assertions
# --------------------------------------------------------------------------- #
def assert_no_exact_duplicates(train_idx: np.ndarray, test_idx: np.ndarray,
                               X: np.ndarray) -> None:
    """Abort if any test profile is byte-identical to a training profile."""
    train_rows = {tuple(r) for r in X[train_idx].tolist()}
    for t in test_idx:
        if tuple(X[t]) in train_rows:
            raise SystemExit(
                f"LEAKAGE: test row {t} appears verbatim in the training "
                "fold.")


def near_duplicate_audit(train_idx: np.ndarray, test_idx: np.ndarray,
                         X: np.ndarray, y: np.ndarray,
                         D: np.ndarray) -> Dict[str, object]:
    """How far each test profile sat from its nearest training profile.

    This is the number the original evaluation never produced: it says
    explicitly how much of the test set was already next door to something
    the model had seen.
    """
    same_class: List[int] = []
    other_class: List[int] = []
    nearest_overall: List[int] = []
    for t in test_idx:
        d_train = [int(D[t, tr]) for tr in train_idx]
        same = [int(D[t, tr]) for tr in train_idx if y[tr] == y[t]]
        other = [int(D[t, tr]) for tr in train_idx if y[tr] != y[t]]
        nearest_overall.append(min(d_train))
        other_class.append(min(other) if other else -1)
        if same:
            same_class.append(min(same))
        # else: the whole class was held out -- no twin exists to compare
        # against, which is recorded rather than silently averaged away.
    return {
        "n_test": len(test_idx),
        "max_over_test_of_nearest_training_row": max(nearest_overall),
        "min_over_test_of_nearest_training_row": min(nearest_overall),
        "same_class_twin_distance": {
            "min": min(same_class) if same_class else None,
            "max": max(same_class) if same_class else None,
            "mean": round(float(np.mean(same_class)), 2) if same_class else None,
            "n_test_rows_with_a_twin": len(same_class),
        },
        "nearest_different_class_distance": {
            "min": min(other_class) if other_class else None,
            "max": max(other_class) if other_class else None,
        },
        "test_rows_without_a_same_class_twin_in_train": (
            len(test_idx) - len(same_class)),
    }


def named(X: np.ndarray, cols: List[str]) -> pd.DataFrame:
    """A frame keeping the original 132 feature names.

    ``feature_names_in_`` is what ``build_assets`` and ``predictor`` read to
    verify the symptom mapping, so every key survives -- nothing is dropped
    or renamed, which is what keeps the 132-key API contract intact.
    """
    return pd.DataFrame(X, columns=cols)


# --------------------------------------------------------------------------- #
# scoring
# --------------------------------------------------------------------------- #
def score(y_true: List[str], y_pred: List[str],
          labels: List[str]) -> dict:
    p, r, f, s = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0)
    return {
        "n": len(y_true),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro",
                                         zero_division=0)), 4),
        "weighted_f1": round(
            float(f1_score(y_true, y_pred, average="weighted",
                           zero_division=0)), 4),
        "per_class": {
            lab: {"precision": round(float(pi), 4),
                  "recall": round(float(ri), 4),
                  "f1": round(float(fi), 4),
                  "support": int(si)}
            for lab, pi, ri, fi, si in zip(labels, p, r, f, s)
        },
        "confusion_matrix": confusion_matrix(y_true, y_pred,
                                             labels=labels).tolist(),
    }


def new_classifier() -> SVC:
    return SVC(kernel="linear", C=1.0, probability=False,
               class_weight="balanced", random_state=RANDOM_STATE)


# --------------------------------------------------------------------------- #
# evaluations
# --------------------------------------------------------------------------- #
def stratified_kfold_evaluate(X: np.ndarray, y: np.ndarray,
                              y_enc: np.ndarray,
                              labels: List[str], cols: List[str],
                              D: np.ndarray) -> dict:
    """Out-of-fold predictions from stratified K-fold, audited per row.

    ``StratifiedKFold`` rather than ``StratifiedGroupKFold`` because the
    grouping analysis showed groups == classes; the group split is reported
    as infeasible in ``structural_separability`` instead of being faked.
    """
    skf = StratifiedKFold(n_splits=N_SPLITS, shuffle=True,
                          random_state=RANDOM_STATE)
    oof_pred: List[str] = []
    oof_true: List[str] = []
    fold_acc: List[float] = []
    folds: List[Dict[str, object]] = []

    for fold, (tr, te) in enumerate(skf.split(X, y)):
        assert_no_exact_duplicates(tr, te, X)
        audit = near_duplicate_audit(tr, te, X, y, D)

        # No learned preprocessing: the inputs are already binary 0/1, so
        # nothing -- no scaling, no feature selection, no imputation -- is
        # ever fitted on data the test fold could influence.
        clf = new_classifier()
        clf.fit(named(X[tr], cols), y_enc[tr])
        pred = [labels[int(i)] for i in clf.predict(named(X[te], cols))]
        oof_pred.extend(pred)
        oof_true.extend(y[te].tolist())
        acc = round(float(accuracy_score(y[te], pred)), 4)
        fold_acc.append(acc)
        folds.append({
            "fold": fold,
            "train": int(len(tr)),
            "test": int(len(te)),
            "test_accuracy": acc,
            "exact_duplicates_across_split": 0,
            **audit,
        })

    return {
        "method": (f"StratifiedKFold(n_splits={N_SPLITS}, shuffle=True, "
                   f"random_state={RANDOM_STATE}); no learned "
                   "preprocessing; exact duplicates abort the run"),
        "folds": folds,
        "fold_accuracies": fold_acc,
        "oof": score(oof_true, oof_pred, labels),
    }


def naive_row_split_evaluate(X: np.ndarray, y: np.ndarray,
                             y_enc: np.ndarray,
                             labels: List[str], cols: List[str]) -> dict:
    """The original methodology, kept only to quantify what it measures."""
    X_tr, X_te, y_tr, y_te, ye_tr, ye_te = train_test_split(
        X, y, y_enc, test_size=0.3, random_state=RANDOM_STATE, stratify=y)
    clf = new_classifier()
    clf.fit(named(X_tr, cols), ye_tr)
    pred = [labels[int(i)] for i in clf.predict(named(X_te, cols))]
    train_rows = {tuple(r) for r in X_tr.tolist()}
    seen = sum(1 for r in X_te.tolist() if tuple(r) in train_rows)
    return {
        "method": "train_test_split(test_size=0.3, random_state=20) -- the "
                  "original notebook's methodology, reproduced for contrast",
        "test_rows": int(len(y_te)),
        "test_rows_also_in_train": int(seen),
        "pct_test_rows_seen_in_train": round(100.0 * seen / len(y_te), 1),
        "scores": score(y_te.tolist(), pred, labels),
        "note": ("After deduplication this split no longer leaks exact "
                 "rows, so its score converges on the grouped one -- which "
                 "is the point: the data is separable regardless of split, "
                 "so split methodology cannot be what makes it look good."),
    }


def original_leakage() -> Dict[str, object]:
    """Phase 1's measurement of the file this dataset replaced."""
    if not PHASE1.exists():
        return {"available": False}
    try:
        audit = json.loads(PHASE1.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):  # pragma: no cover
        return {"available": False}
    # Only the split findings are cited here; the full audit stays in its
    # own report rather than being copied into this one.
    return {
        "available": True,
        "source": "reports/phase1_dataset_audit.json",
        "split_methodology": audit.get("split_methodology"),
        "training_matrix": {
            k: audit.get("training_matrix", {}).get(k)
            for k in ("rows", "unique_profiles", "n_conditions",
                      "duplicate_rows")
            if isinstance(audit.get("training_matrix"), dict)
        },
    }


# --------------------------------------------------------------------------- #
# driver
# --------------------------------------------------------------------------- #
def main() -> dict:
    df = pd.read_csv(TRAINING)
    label_col = PROCESSED_LABEL_COL
    features = [c for c in df.columns
                if c not in (label_col, "source_row_count", "profile_id")]
    X = df[features].to_numpy(dtype=np.int8)
    y = df[label_col].astype(str).to_numpy()
    labels = sorted(set(y.tolist()))

    if len(labels) < 2:
        raise SystemExit("Need at least two classes to train.")

    # Integer encoding in sorted order, which is the order SVC fits
    # ``classes_`` in.  ``predictor`` and the legacy route both read
    # ``class_labels.json`` as index -> name, so the model must emit the
    # indices, not the strings.
    y_enc = np.array([labels.index(v) for v in y.tolist()], dtype=np.int64)

    D = pairwise_distances(X)
    structure = structural_analysis(X, y, D)

    prov = json.loads(PROVENANCE.read_text(encoding="utf-8"))
    tier_by_label = {r["label"]: r.get("provenance_tier")
                     for r in prov["classes"].values()}

    grouped = stratified_kfold_evaluate(X, y, y_enc, labels, features, D)
    naive = naive_row_split_evaluate(X, y, y_enc, labels, features)

    # ---- final model on all data ----------------------------------------
    # All 132 features are kept: dropping the 30 that are constant in this
    # subset would change the model's input width and break the 132-key
    # contract that the API and frontend depend on.  A constant column
    # simply learns a zero weight.
    final = new_classifier()
    final.fit(named(X, features), y_enc)

    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(MODEL_OUT, "wb") as fh:
        pickle.dump(final, fh)

    kept_features = list(features)
    training_meta = {
        "n_classes": len(labels),
        "n_features": len(kept_features),
        "feature_names": kept_features,
        "dropped_constant_features": [],
        "trained_on": TRAINING.relative_to(ROOT).as_posix(),
        "provenance_tiers": {
            lab: tier_by_label.get(lab, "unknown") for lab in labels},
        "model": {
            "type": "sklearn.svm.SVC",
            "kernel": "linear",
            "C": 1.0,
            "probability": False,
            "class_weight": "balanced",
            "random_state": RANDOM_STATE,
        },
        "note": ("probability=False: predict_proba is unavailable and no "
                 "percentage may be derived from the decision margin."),
    }
    TRAINING_METADATA_OUT.write_text(
        json.dumps(training_meta, indent=2), encoding="utf-8")

    # ---- report ---------------------------------------------------------
    majority = Counter(y.tolist()).most_common(1)[0]
    tier_counts = Counter(tier_by_label.get(lab, "unknown")
                          for lab in labels)
    n_uncited = tier_counts.get("tier_2_uncited_legacy", 0)
    n_citable = tier_counts.get("tier_1_citable", 0)

    twin_distances = [
        f["same_class_twin_distance"]["max"]
        for f in grouped["folds"] if f["same_class_twin_distance"]["max"]
        is not None
    ]
    report = {
        "generated_by": "backend/ml/train.py",
        "date": date.today().isoformat(),
        "dataset": {
            "path": TRAINING.relative_to(ROOT).as_posix(),
            "rows": int(len(df)),
            "n_classes": len(labels),
            "n_features": int(len(kept_features)),
            "labels": labels,
            "class_balance": dict(sorted(Counter(y.tolist()).items())),
        },
        "structural_separability": structure,
        "leakage_controls": {
            "exact_duplicate_check": (
                "every fold aborts the run if a test profile appears "
                "verbatim in its training fold"),
            "preprocessing_fit_on": (
                "nothing -- inputs are binary 0/1, so no scaling, feature "
                "selection or imputation is learned from any fold"),
            "group_held_out_split": (
                f"INFEASIBLE: clustering at radius {NEAR_DUP_RADIUS} gives "
                f"{structure['clusters_at_radius']} clusters for "
                f"{structure['n_classes']} classes, so holding clusters out "
                "means testing on unseen classes"),
            "near_twin_coverage": (
                f"{structure['profiles_total'] - structure['profiles_without_a_near_twin']}"
                f"/{structure['profiles_total']} profiles have a same-class "
                f"twin within distance {NEAR_DUP_RADIUS}; the dataset "
                "cannot estimate performance on presentations it has never "
                "seen"),
            "max_test_to_train_twin_distance": (
                max(twin_distances) if twin_distances else None),
        },
        "primary_evaluation": grouped,
        "baseline": {
            "majority_class": majority[0],
            "majority_class_share": round(majority[1] / len(y), 4),
            "note": "a model must beat this to be informative at all",
        },
        "provenance_tiers": {
            "tier_1_citable": n_citable,
            "tier_2_uncited_legacy": n_uncited,
            "source": "datasets/processed/class_provenance.json",
        },
        "contrast_original_methodology": naive,
        "original_dataset_leakage": original_leakage(),
        "known_limitations": KNOWN_LIMITATIONS,
        "clinical_status": (
            "NOT a clinical accuracy claim. The rows are synthetic/"
            "association-derived, the classes are separable by distance "
            "alone, and most symptom associations are uncited; see "
            "datasets/processed/class_provenance.json."
        ),
    }
    REPORT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [
        "# Model evaluation — leakage-resistant, and what it could not do",
        "",
        f"*Generated by `backend/ml/train.py` on {report['date']}.*",
        "",
        "> **This is not a clinical accuracy claim.** The rows are "
        f"synthetic/association-derived, {n_uncited} of the {len(labels)} "
        "classes carry **uncited** symptom associations (tier 2), and the "
        "classes are separable by distance alone. See "
        "`datasets/processed/class_provenance.json`.",
        "",
        "## Dataset",
        "",
        "| Measure | Value |",
        "|---|---:|",
        f"| Rows (unique profiles) | {report['dataset']['rows']} |",
        f"| Classes | {report['dataset']['n_classes']} |",
        f"| Features | {report['dataset']['n_features']} |",
        f"| Majority-class share | "
        f"{report['baseline']['majority_class_share']} |",
        f"| Classes with citable associations | {n_citable} |",
        f"| Classes with uncited associations | {n_uncited} |",
        "",
        "## The structural finding first",
        "",
        "| Measure | Value |",
        "|---|---:|",
        f"| Largest within-class distance | "
        f"{structure['within_class_max_distance']} |",
        f"| Smallest between-class distance | "
        f"{structure['cross_class_min_distance']} |",
        f"| Gap | {structure['gap']} |",
        f"| Clusters at radius {NEAR_DUP_RADIUS} | "
        f"{structure['clusters_at_radius']} (for "
        f"{structure['n_classes']} classes) |",
        f"| Profiles with no near twin | "
        f"{structure['profiles_without_a_near_twin']} of "
        f"{structure['profiles_total']} |",
        "",
        structure["conclusion"],
        "",
        "## Leakage controls",
        "",
        "- Exact duplicates: **every fold aborts the run** if a test profile "
        "appears verbatim in its training fold. Violations observed: "
        "**0**.",
        "- Preprocessing: **nothing is learned from the data** — inputs are "
        "binary 0/1, so there is no scaling, feature selection or "
        "imputation to fit on the wrong fold.",
        "- Group-held-out split: **infeasible**, and reported as such rather "
        "than substituted with a number that only looks rigorous.",
        "- Near-twin audit: recorded per fold below.",
        "",
        "## Primary result (stratified 5-fold out-of-fold)",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Accuracy | {grouped['oof']['accuracy']} |",
        f"| Macro F1 | {grouped['oof']['macro_f1']} |",
        f"| Weighted F1 | {grouped['oof']['weighted_f1']} |",
        "",
        "| Fold | Train | Test | Same-class twin ≤ 2 | Nearest other class | Test accuracy |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for f in grouped["folds"]:
        twin = f["same_class_twin_distance"]
        other = f["nearest_different_class_distance"]
        twin_txt = (f"{twin['n_test_rows_with_a_twin']}/{f['test']}"
                    f" (max {twin['max']})" if twin["max"] is not None
                    else "n/a")
        other_txt = (f"min {other['min']}" if other["min"] is not None
                     else "n/a")
        lines.append(f"| {f['fold']} | {f['train']} | {f['test']} | "
                     f"{twin_txt} | {other_txt} | {f['test_accuracy']} |")

    lines += [
        "",
        "## Contrast: the original methodology",
        "",
        f"`train_test_split(test_size=0.3, random_state=20)` on the same "
        f"data:",
        "",
        f"- Accuracy: **{naive['scores']['accuracy']}**",
        f"- Test rows that also appear in train: "
        f"**{naive['test_rows_also_in_train']}/{naive['test_rows']} "
        f"({naive['pct_test_rows_seen_in_train']}%)**",
        "",
        naive["note"],
        "",
        "### What the original file scored",
        "",
        "`Training.csv` as it stood before this rebuild: **4 920 rows but "
        "only 304 distinct profiles**, with 100% of test profiles also "
        "present in train (see `reports/phase1_dataset_audit.md`). Its "
        "`accuracy = 1.0` measured duplicated rows, not model skill.",
        "",
        "## Per-class (out-of-fold)",
        "",
        "| Class | Tier | Support | Precision | Recall | F1 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for lab in labels:
        pc = grouped["oof"]["per_class"].get(lab, {})
        tier = tier_by_label.get(lab, "?").replace("tier_", "")
        lines.append(
            f"| {lab} | {tier} | {pc.get('support', 0)} | "
            f"{pc.get('precision', 0)} | {pc.get('recall', 0)} | "
            f"{pc.get('f1', 0)} |")

    lines += [
        "",
        "## What these numbers are not",
        "",
        "- Not clinical sensitivity or specificity.",
        "- Not a claim that any class is correctly diagnosed in practice.",
        "- Not evidence the model generalises to presentations it has not "
        "seen: **the dataset contains none** — every profile has a "
        "same-class twin within distance "
        f"{NEAR_DUP_RADIUS}.",
        "- Not comparable to a benchmark on real patient records: none was "
        "used.",
        "",
        "## Known limitations",
        "",
    ]
    lines += [f"{i}. {text}"
              for i, text in enumerate(KNOWN_LIMITATIONS, start=1)]
    lines += ["", ]
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")

    print(f"rows={len(df)} classes={len(labels)} features={len(kept_features)}")
    print(f"\nSTRUCTURE: within_max={structure['within_class_max_distance']} "
          f"cross_min={structure['cross_class_min_distance']} "
          f"gap={structure['gap']}")
    print(f"  clusters@{NEAR_DUP_RADIUS}={structure['clusters_at_radius']} "
          f"for {structure['n_classes']} classes -> group-held-out split "
          f"{'possible' if structure['group_held_out_split_possible'] else 'INFEASIBLE'}")
    print(f"  profiles without a near twin: "
          f"{structure['profiles_without_a_near_twin']}/"
          f"{structure['profiles_total']}")
    print(f"\nPRIMARY (stratified {N_SPLITS}-fold OOF):")
    print(f"  accuracy={grouped['oof']['accuracy']}  "
          f"macro_f1={grouped['oof']['macro_f1']}  "
          f"weighted_f1={grouped['oof']['weighted_f1']}")
    print(f"  fold accuracies: {grouped['fold_accuracies']}")
    print(f"\nCONTRAST (original row-level split):")
    print(f"  accuracy={naive['scores']['accuracy']}  "
          f"test rows seen in train="
          f"{naive['test_rows_also_in_train']}/{naive['test_rows']} "
          f"({naive['pct_test_rows_seen_in_train']}%)")
    print(f"\nwrote {MODEL_OUT.relative_to(ROOT).as_posix()}")
    print(f"wrote {TRAINING_METADATA_OUT.relative_to(ROOT).as_posix()}")
    print(f"wrote {REPORT_JSON.relative_to(ROOT).as_posix()}")
    print(f"wrote {REPORT_MD.relative_to(ROOT).as_posix()}")
    print("\nnext: python -m backend.ml.build_assets")
    return report


if __name__ == "__main__":
    main()
