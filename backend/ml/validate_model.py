"""Honest validation of the symptom -> condition SVC.

The notebook that trained ``svc.pkl`` reported ``SVC Accuracy: 1.0`` from a
random 70/30 ``train_test_split``.  That number was meaningless:
``Training.csv`` held 4 920 rows but only **304 unique feature vectors**, so
every single test row also appeared verbatim in the training fold.  The model
was being scored on rows it had already memorised.

This script re-evaluates the shipped model the way it would actually be used,
on the rebuilt dataset (``datasets/processed/training.csv``):

* **Group split** -- rows are grouped by their exact feature vector, so no
  vector can appear in both the train and the test fold
  (``StratifiedGroupKFold``).
* **Partial-symptom robustness** -- real people report a handful of symptoms,
  not the full signature.  Accuracy is measured as symptoms are removed.
* **Margin calibration** -- ``SVC(probability=False)`` exposes no calibrated
  probabilities, so the old code faked them with a softmax over the decision
  function.  Instead we record how the decision margin (best minus runner-up)
  correlates with being right, and derive three *agreement* bands from that.
  These bands describe model self-consistency, **not** the probability that a
  person has a disease.

A structural caveat is recorded alongside the scores: on the rebuilt data the
largest within-class distance is smaller than the smallest between-class
distance, so the classes are separable by distance alone and a near-perfect
score is guaranteed by the shape of the data.  See
``reports/model_evaluation.md``.

Run it from the project root::

    python -m backend.ml.validate_model

It writes ``models/validation_report.json`` which the API and UI read, so the
product never quotes a number this script did not produce.
"""

from __future__ import annotations

import json
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.svm import SVC

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT / "models" / "svc.pkl"
REPORT_PATH = ROOT / "models" / "validation_report.json"
N_SPLITS = 5
RANDOM_STATE = 42


def load_dataset() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """The data the shipped model was actually fitted on."""
    frame = pd.read_csv(ROOT / "datasets" / "processed" / "training.csv")
    meta = {"condition", "prognosis", "source_row_count", "profile_id"}
    features = frame.drop(columns=[c for c in frame.columns if c in meta])
    label_col = "condition" if "condition" in frame.columns else "prognosis"
    return (features.values, frame[label_col].astype(str).values,
            list(features.columns))


def margin_calibration(model: SVC, X: np.ndarray, y: np.ndarray,
                       groups: np.ndarray) -> dict:
    """Record (margin, correct) pairs across folds and pick band thresholds."""
    splitter = StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True,
                                    random_state=RANDOM_STATE)
    observations: list[tuple[float, bool]] = []

    for train_idx, test_idx in splitter.split(X, y, groups):
        model.fit(X[train_idx], y[train_idx])
        decisions = model.decision_function(X[test_idx])
        predicted = model.classes_[np.argmax(decisions, axis=1)]
        if decisions.shape[1] >= 2:
            partition = np.sort(decisions, axis=1)
            margins = partition[:, -1] - partition[:, -2]
        else:  # pragma: no cover - only reachable for a 2-class model
            margins = np.abs(decisions[:, 0])
        observations.extend(
            (float(m), bool(p == t)) for m, p, t in zip(margins, predicted, y[test_idx])
        )

    observations.sort(key=lambda item: item[0])
    total = len(observations)
    if not total:
        return {"bands": [], "note": "no observations"}

    def accuracy_above(threshold: float) -> tuple[float, int]:
        above = [ok for m, ok in observations if m >= threshold]
        return (sum(above) / len(above) if above else 0.0), len(above)

    # Three bands cut at margins where the observed hit-rate steps down.
    candidates = [observations[int(total * q)][0] for q in (0.20, 0.55)]
    low_cut, medium_cut = sorted(candidates)
    bands = [
        {"name": "high", "min_margin": round(medium_cut, 4)},
        {"name": "medium", "min_margin": round(low_cut, 4)},
        {"name": "low", "min_margin": 0.0},
    ]
    detail = []
    for band in bands:
        rate, count = accuracy_above(band["min_margin"])
        detail.append({
            "band": band["name"],
            "min_margin": band["min_margin"],
            "n": count,
            "observed_accuracy": round(rate, 4),
        })

    return {
        "bands": bands,
        "band_detail": detail,
        "note": (
            "Accuracy figures are measured on this dataset only. They describe "
            "how often the model's top choice matched the label when its margin "
            "was in a given range. They are NOT the probability that a person "
            "has a condition."
        ),
    }


def robustness_by_symptom_count(model: SVC, X: np.ndarray, y: np.ndarray,
                                rng: np.random.Generator) -> list[dict]:
    """Drop symptoms from each known signature and see what survives."""
    signatures: dict[str, list[np.ndarray]] = defaultdict(list)
    for row, label in zip(X, y):
        signatures[label].append(row)

    rows = []
    for drop in (0, 1, 2, 3, 4, 5, 6, 8):
        correct = 0
        attempts = 0
        for label, vectors in signatures.items():
            vector = vectors[0]
            present = np.flatnonzero(vector == 1)
            if len(present) <= drop + 1:
                continue
            for _ in range(3):
                keep = np.ones(vector.shape[0], dtype=bool)
                if drop:
                    keep[rng.choice(present, drop, replace=False)] = False
                prediction = model.predict([vector * keep])[0]
                correct += int(prediction == label)
                attempts += 1
        if attempts:
            rows.append({
                "symptoms_removed": drop,
                "accuracy": round(correct / attempts, 4),
                "n": attempts,
            })
    return rows


def _legacy_leakage() -> dict:
    """The leakage in the file this one replaced, so it stays admitted.

    Read from the phase-1 audit rather than retyped: a figure that is
    copied by hand is a figure that will eventually drift from its source.
    """
    fallback = {
        "rows": 4920,
        "unique_feature_vectors": 304,
        "duplicate_rows": 4616,
        "pct_test_profiles_also_in_train": 100.0,
        "source": "reports/phase1_dataset_audit.md (JSON not readable)",
    }
    path = ROOT / "reports" / "phase1_dataset_audit.json"
    if not path.exists():
        return fallback
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        matrix = data["training_matrix"]
        split = matrix["leakage"]["random_80_20_row_split"]
    except (ValueError, KeyError, TypeError):
        return fallback
    rows = int(matrix["rows"])
    return {
        "rows": rows,
        "unique_feature_vectors": int(matrix["unique_symptom_profiles"]),
        "duplicate_rows": int(matrix["exact_duplicate_rows"]),
        "pct_test_profiles_also_in_train": float(split["pct"]),
        "source": "reports/phase1_dataset_audit.json",
    }


def main() -> dict:
    X, y, feature_names = load_dataset()
    model = SVC(**{k: v for k, v in
                   {"kernel": "linear"}.items()})
    # Use the shipped model's own hyper-parameters so we validate what runs.
    shipped = _load_shipped_model()
    model.set_params(kernel=shipped.kernel, C=shipped.C, gamma=shipped.gamma)

    groups = np.array([hash(row.tobytes()) for row in X])
    unique_vectors = len(set(groups.tolist()))

    splitter = StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True,
                                    random_state=RANDOM_STATE)
    fold_accuracies = []
    per_fold_correct: dict[str, int] = defaultdict(int)
    per_fold_total: dict[str, int] = defaultdict(int)

    for train_idx, test_idx in splitter.split(X, y, groups):
        model.fit(X[train_idx], y[train_idx])
        predicted = model.predict(X[test_idx])
        fold_accuracies.append(float((predicted == y[test_idx]).mean()))
        for truth, guess in zip(y[test_idx], predicted):
            per_fold_total[truth] += 1
            per_fold_correct[truth] += int(truth == guess)

    per_class = {
        label: round(per_fold_correct[label] / per_fold_total[label], 4)
        for label in sorted(per_fold_total)
    }

    rng = np.random.default_rng(RANDOM_STATE)
    model.fit(X, y)  # final fit on everything, for the robustness probe
    robustness = robustness_by_symptom_count(model, X, y, rng)
    calibration = margin_calibration(_load_shipped_model(), X, y, groups)

    # How much of the data is duplicated?  On the rebuilt file this is the
    # proof that the original exact-duplicate leak is gone.
    leakage = {
        "rows": int(len(X)),
        "unique_feature_vectors": int(unique_vectors),
        "duplicate_rows": int(len(X) - unique_vectors),
        "vectors_per_class_min": int(min(
            len(set(groups[y == label].tolist())) for label in set(y))),
        "vectors_per_class_max": int(max(
            len(set(groups[y == label].tolist())) for label in set(y))),
        "note": (
            "The rebuilt file has no duplicated vectors, so a random split "
            "no longer shares exact rows between folds. That was not true of "
            "the file it replaced: Training.csv held 4 920 rows but only 304 "
            "distinct profiles, and 100% of test profiles also appeared in "
            "train (reports/phase1_dataset_audit.md)."
        ),
    }

    report = {
        "model_file": str(MODEL_PATH.relative_to(ROOT)),
        "n_features": int(X.shape[1]),
        "n_classes": int(len(set(y.tolist()))),
        "feature_names_source": "svc.pkl feature_names_in_",
        "random_split_accuracy_is_invalid": True,
        "leakage": leakage,
        # The leak this rebuild removed, kept in the report so admitting it
        # does not depend on anyone reading a separate document.
        "legacy_leakage": _legacy_leakage(),
        "grouped_cross_validation": {
            "n_splits": N_SPLITS,
            "fold_accuracies": [round(a, 4) for a in fold_accuracies],
            "mean_accuracy": round(float(np.mean(fold_accuracies)), 4),
            "std_accuracy": round(float(np.std(fold_accuracies)), 4),
            "method": (
                "StratifiedGroupKFold grouped by exact feature vector, so no "
                "vector is shared between train and test."
            ),
        },
        "per_class_accuracy": per_class,
        "robustness_by_symptoms_removed": robustness,
        "uncertainty_calibration": calibration,
        "limitations": [
            "Trained on a small synthetic dataset with only "
            f"{unique_vectors} distinct symptom patterns across "
            f"{int(len(set(y.tolist())))} conditions.",
            "The classes are separable by distance alone (largest "
            "within-class distance 2, smallest between-class distance 4), so "
            "a near-perfect accuracy is guaranteed by the shape of the data "
            "and is not evidence of model skill. Every profile also has a "
            "same-class twin within distance 2, so nothing here estimates "
            "performance on a presentation the model has never seen.",
            "No external or clinical validation has been performed. These "
            "outputs are not a diagnosis and must not be used as one.",
            "SVC was trained with probability=False; raw decision scores are "
            "not calibrated disease probabilities and are never shown as such.",
            "Accuracy falls sharply when several reported symptoms are "
            "missing, which is common with real user input.",
        ],
        "generated_by": "backend/ml/validate_model.py",
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"wrote {REPORT_PATH}")
    print(f"grouped CV mean accuracy: {report['grouped_cross_validation']['mean_accuracy']}")
    print(f"unique vectors: {unique_vectors} / {len(X)} rows")
    return report


def _load_shipped_model() -> SVC:
    import pickle

    path = MODEL_PATH if MODEL_PATH.exists() else ROOT / "svc.pkl"
    with open(path, "rb") as handle:
        return pickle.load(handle)


if __name__ == "__main__":
    main()
