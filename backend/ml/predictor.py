"""Symptom -> possible-condition prediction on top of the shipped SVC.

Design notes
------------

The model itself is untouched: a linear ``SVC`` over a 132-bit symptom vector
with 25 integer classes.  This module only wraps it so the rest of the
application can use it safely:

* Feature order comes from the model's own ``feature_names_in_`` rather than a
  hand-maintained dict, so the vector can never be built in the wrong order.
* Integer classes are mapped back to condition names through
  ``models/class_labels.json``, which ``backend.ml.build_assets`` generates
  from ``datasets/processed/training.csv`` and cross-checks against
  ``main.diseases_list``.
* ``SVC(probability=True)`` was never used, so ``predict_proba`` does not
  exist.  The legacy code faked probabilities with a softmax over the decision
  function -- which is meaningless, because those raw scores are not on a
  probability scale.  We do not do that here.  Instead we report signals that
  *are* interpretable:

  ``stability``
      Fraction of leave-one-symptom-out variants that still produce the same
      top prediction.  Measured on this dataset, a prediction that survives
      every single removal was right ~98% of the time when 4 symptoms were
      missing, versus ~70% for one that did not -- so it carries real signal.
  ``coverage``
      Share of the candidate condition's typical symptoms the user actually
      reported.  Low coverage means the model had little to go on.
  ``information_level``
      ``limited`` / ``moderate`` / ``good`` derived from how many symptoms
      were reported and how stable the answer is.

  None of these is the probability that a person has a condition, and the
  payload says so explicitly.
"""

from __future__ import annotations

import json
import threading
import warnings
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

import numpy as np

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / "models"

# Conditions are ranked by score; we surface a handful of alternatives.
DEFAULT_TOP_K = 3

# One symptom on its own cannot be corroborated against anything: there is
# nothing for it to agree or disagree with.  Coherence (does one condition
# explain most of what was reported?) and discrimination (can the top
# candidate be separated from the runner-up?) both need at least two
# observations, so below this we refuse to rank at all.
MIN_SYMPTOMS_TO_CORROBORATE = 2

# The leading candidate must account for the majority of reported symptoms.
# Grounded in the data rather than chosen for convenience: every record in
# the training data is fully explained by its own label, so a candidate that
# explains only half of the input does not match how any training example
# looks.
MIN_SUPPORT_FRACTION = 0.5


class PredictionError(ValueError):
    """Raised when the input cannot be turned into a model input at all."""


class SymptomPredictor:
    """Lazy, thread-safe wrapper around the pickled SVC."""

    _lock = threading.Lock()
    _instance: Optional["SymptomPredictor"] = None

    def __init__(self) -> None:
        self._model = None
        self._feature_names: List[str] = []
        self._class_labels: Dict[int, str] = {}
        self._catalog: List[Dict[str, str]] = []
        self._typical: Dict[str, List[str]] = {}
        self._label_to_key: Dict[str, str] = {}
        self._validation_report: Dict[str, Any] = {}

    # ------------------------------------------------------------------ setup
    @classmethod
    def instance(cls) -> "SymptomPredictor":
        with cls._lock:
            if cls._instance is None:
                predictor = cls()
                predictor._load()
                cls._instance = predictor
            return cls._instance

    def _load(self) -> None:
        import pickle

        model_path = MODELS_DIR / "svc.pkl"
        if not model_path.exists():
            model_path = ROOT / "svc.pkl"
        if not model_path.exists():
            raise FileNotFoundError(
                "svc.pkl not found in models/ or the project root; the symptom "
                "predictor cannot start."
            )
        with open(model_path, "rb") as handle:
            self._model = pickle.load(handle)

        names = getattr(self._model, "feature_names_in_", None)
        if names is None:
            raise RuntimeError(
                "The model exposes no feature_names_in_, so symptom-to-feature "
                "mapping cannot be verified. Refusing to guess."
            )
        self._feature_names = [str(n) for n in names]

        if int(self._model.n_features_in_) != len(self._feature_names):
            raise RuntimeError(
                f"Model expects {self._model.n_features_in_} features but "
                f"feature_names_in_ has {len(self._feature_names)}."
            )

        labels_path = MODELS_DIR / "class_labels.json"
        if not labels_path.exists():
            raise FileNotFoundError(
                "models/class_labels.json is missing. Run "
                "`python -m backend.ml.build_assets` first."
            )
        raw_labels = json.loads(labels_path.read_text(encoding="utf-8"))
        self._class_labels = {int(k): str(v) for k, v in raw_labels.items()}

        expected = set(range(len(self._model.classes_)))
        if set(self._class_labels) != expected:
            raise RuntimeError(
                "class_labels.json does not cover every class the model can "
                f"emit (labels={sorted(self._class_labels)}, "
                f"model={sorted(int(c) for c in self._model.classes_)})."
            )

        catalog_path = MODELS_DIR / "symptom_catalog.json"
        if not catalog_path.exists():
            raise FileNotFoundError(
                "models/symptom_catalog.json is missing. Run "
                "`python -m backend.ml.build_assets` first."
            )
        self._catalog = json.loads(catalog_path.read_text(encoding="utf-8"))["symptoms"]
        if [entry["key"] for entry in self._catalog] != self._feature_names:
            raise RuntimeError(
                "symptom_catalog.json is out of sync with the model's feature "
                "order. Run `python -m backend.ml.build_assets`."
            )
        self._label_to_key = {
            entry["label"].lower(): entry["key"] for entry in self._catalog
        }

        self._typical = self._load_typical_symptoms()
        self._validation_report = self._load_validation_report()
        self._provenance = self._load_condition_provenance()

    @staticmethod
    def _load_condition_provenance() -> Dict[str, Any]:
        """Per-class provenance tier, so a client can label uncited classes.

        Optional by design: an older ``models/`` without the file still
        serves predictions -- it just cannot say which associations are
        citable, and reports an empty mapping rather than inventing tiers.
        """
        path = MODELS_DIR / "condition_provenance.json"
        if not path.exists():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):  # pragma: no cover
            return {}
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _load_validation_report() -> Dict[str, Any]:
        path = MODELS_DIR / "validation_report.json"
        if not path.exists():
            return {}
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):  # pragma: no cover
            return {}

    @staticmethod
    def _load_typical_symptoms() -> Dict[str, List[str]]:
        """Symptoms that appear in most rows of each condition, from the data.

        Used to explain *why* a condition was suggested and what is still
        missing -- not to score anything at inference time.
        """
        import pandas as pd

        path = ROOT / "datasets" / "processed" / "training.csv"
        if not path.exists():
            return {}
        frame = pd.read_csv(path)
        label_col = ("condition" if "condition" in frame.columns
                     else "prognosis")
        meta = {label_col, "prognosis", "source_row_count", "profile_id"}
        features = [c for c in frame.columns if c not in meta]
        typical: Dict[str, List[str]] = {}
        for disease, group in frame.groupby(label_col):
            share = (group[features] == 1).mean()
            # Core symptoms only: present in a clear majority of that
            # condition's rows.  Sorted by how defining they are.
            core = share[share >= 0.6].sort_values(ascending=False)
            typical[str(disease)] = [str(name) for name in core.index]
        return typical

    # --------------------------------------------------------------- accessors
    @property
    def feature_names(self) -> List[str]:
        return list(self._feature_names)

    @property
    def n_features(self) -> int:
        return len(self._feature_names)

    @property
    def conditions(self) -> List[str]:
        return [self._class_labels[i] for i in sorted(self._class_labels)]

    @property
    def catalog(self) -> List[Dict[str, str]]:
        return [dict(entry) for entry in self._catalog]

    @property
    def validation_report(self) -> Dict[str, Any]:
        return dict(self._validation_report)

    @property
    def condition_provenance(self) -> Dict[str, Any]:
        """Which conditions rest on a citable source, and which do not.

        Returned as a whole document (legend, counts, per-class tier) so a
        client can label an uncited candidate without having to know the
        tier vocabulary in advance.  Empty when the asset is absent.
        """
        data = self._provenance
        classes = data.get("classes") or {}
        return {
            "tiers": dict(data.get("tiers") or {}),
            "tier_counts": dict(data.get("tier_counts") or {}),
            "classes": {name: dict(entry)
                        for name, entry in classes.items()},
            "source": data.get("source"),
        }

    def symptom_label(self, key: str) -> str:
        for entry in self._catalog:
            if entry["key"] == key:
                return entry["label"]
        return key.replace("_", " ")

    def typical_symptoms(self, condition: str, limit: int = 10) -> List[str]:
        """Symptoms that appear in most training rows for a condition."""
        return list(self._typical.get(condition, []))[:limit]

    def resolve_symptom(self, term: str) -> Optional[str]:
        """Map a user-typed label or key onto a canonical feature key."""
        term = (term or "").strip().lower()
        if not term:
            return None
        if term in self._label_to_key:
            return self._label_to_key[term]
        for entry in self._catalog:
            if entry["key"].lower() == term:
                return entry["key"]
        # Fall back to a loose contains match so "chest" finds "Chest pain".
        for entry in self._catalog:
            if term in entry["label"].lower() or term in entry["key"].lower():
                return entry["key"]
        return None

    # --------------------------------------------------------------- predict
    def build_vector(self, symptom_keys: Sequence[str]) -> np.ndarray:
        vector = np.zeros(len(self._feature_names), dtype=float)
        index_of = {name: i for i, name in enumerate(self._feature_names)}
        hits = 0
        for key in symptom_keys:
            position = index_of.get(key)
            if position is not None:
                vector[position] = 1.0
                hits += 1
        if hits == 0:
            raise PredictionError(
                "None of the reported symptoms match a symptom the model was "
                "trained on, so no prediction can be made."
            )
        return vector

    def predict(
        self,
        symptom_keys: Sequence[str],
        top_k: int = DEFAULT_TOP_K,
    ) -> Dict[str, Any]:
        """Rank candidate conditions for a set of reported symptoms.

        Returns a plain dict ready to be serialised.  Never raises for
        "model is unsure" -- uncertainty is part of the answer.
        """
        unique_keys = list(dict.fromkeys(k for k in symptom_keys if k))
        if not unique_keys:
            raise PredictionError("At least one symptom is required.")

        unknown = [k for k in unique_keys if k not in set(self._feature_names)]
        known = [k for k in unique_keys if k in set(self._feature_names)]
        if not known:
            raise PredictionError(
                "None of the reported symptoms match a symptom the model was "
                "trained on, so no prediction can be made."
            )

        from backend.ml.evidence import get_evidence

        evidence = get_evidence()
        vector = self.build_vector(known)

        # The SVM's raw decision values are preserved for reference, but
        # they are NOT probabilities and they do NOT choose the ranking.
        # On sparse input they are dominated by class bias -- which is
        # exactly the defect being fixed (reports/phase1_pipeline_audit.md).
        # At most they order ties between conditions the evidence layer has
        # already accepted; they can never promote a condition past a gate.
        model_scores = np.asarray(
            self._model.decision_function(self._as_frame([vector]))[0],
            dtype=float,
        )
        classes = [int(c) for c in self._model.classes_]
        score_by_condition = {
            self._class_labels[classes[i]]: float(model_scores[i])
            for i in range(len(classes))
        }
        model_rank = {
            name: position
            for position, name in enumerate(
                sorted(score_by_condition,
                       key=lambda c: -score_by_condition[c]),
                start=1,
            )
        }

        # Symptom-support gates + evidence ranking (see backend.ml.evidence).
        evaluation = evidence.evaluate(known)
        ranked = list(evaluation["candidates"])
        ranked.sort(key=lambda c: (
            -c["score"], -score_by_condition.get(c["condition"], -1e9)))

        n_candidates = len(ranked)
        top = ranked[0] if ranked else None
        support_fraction = (
            len(top["matched"]) / len(known) if top else 0.0
        )

        # ---- abstention -------------------------------------------------
        # Every condition below is a logical consequence of the data, not a
        # tuned overlap cut-off.  They decide when we *refuse* to rank;
        # they are not, and are never presented as, clinical validation.
        reason = None
        if n_candidates == 0:
            # Nothing in the training data ever shows these symptoms.
            reason = "no_consistent_condition"
        elif len(known) < MIN_SYMPTOMS_TO_CORROBORATE:
            # A single symptom has nothing to corroborate it against, and
            # The training data never contains a record with fewer than
            # `symptoms_per_row_min` symptoms.
            reason = "too_few_symptoms"
        elif support_fraction <= MIN_SUPPORT_FRACTION:
            # The leading candidate does not account for the majority of
            # what was reported, so the symptoms do not form one pattern.
            reason = "symptoms_do_not_cohere"
        elif not evaluation["decisive"]:
            # Several conditions are supported almost equally; naming one
            # would present a coin-flip as a result.
            reason = "cannot_distinguish"

        prediction_status = (
            "ok" if reason is None else "insufficient_information"
        )
        insufficiency = None
        if reason is not None:
            insufficiency = self._describe_insufficiency(
                reason=reason,
                known=known,
                evidence=evidence,
                ranked=ranked,
                n_candidates=n_candidates,
                support_fraction=support_fraction,
            )
            insufficiency["suggested_labels"] = [
                self.symptom_label(key)
                for key in insufficiency["suggested_symptoms"]
            ]

        # Leave-one-symptom-out stability of the *evidence* ranking.
        stability = self._evidence_stability(known, evidence)

        candidates: List[Dict[str, Any]] = []
        for rank, candidate in enumerate(ranked[: max(1, top_k)], start=1):
            condition = candidate["condition"]
            typical = self._typical.get(condition, [])
            # matched: the condition's own rows contain this symptom.
            # unexplained: its rows never contain it -- a real conflict,
            # reported as such rather than quietly ignored.
            supporting = list(candidate["matched"])
            not_matching = list(candidate["unexplained"])
            missing = [k for k in typical if k not in known]
            coverage = (
                len([k for k in known if k in typical]) / len(typical)
                if typical else None
            )

            candidates.append({
                "rank": rank,
                "condition": condition,
                "score": round(float(candidate["score"]), 4),
                "model_score": round(
                    score_by_condition.get(condition, float("nan")), 4),
                "model_rank": model_rank.get(condition),
                "is_top_candidate": rank == 1,
                "support": candidate["support"],
                "support_fraction": round(len(supporting) / len(known), 3),
                "supporting_symptoms": supporting,
                "supporting_labels": [self.symptom_label(k)
                                      for k in supporting],
                "missing_symptoms": missing[:6],
                "missing_labels": [self.symptom_label(k)
                                   for k in missing[:6]],
                "missing_count": len(missing),
                "not_matching_symptoms": not_matching,
                "not_matching_labels": [self.symptom_label(k)
                                        for k in not_matching],
                "coverage": None if coverage is None else round(coverage, 3),
            })

        reported = len(known)
        top_coverage = candidates[0]["coverage"] if candidates else 0.0
        if (reason is not None
                or reported < evidence.symptoms_per_row_min
                or stability < 0.6):
            level = "limited"
        elif (reported < evidence.symptoms_per_row_median
              or stability < 0.9):
            level = "moderate"
        else:
            level = "good"

        return {
            "prediction_status": prediction_status,
            "insufficiency": insufficiency,
            "candidates": candidates,
            "reported_symptoms": known,
            "reported_labels": [self.symptom_label(k) for k in known],
            "unknown_symptoms": unknown,
            "symptom_count": reported,
            "symptom_support_fraction": round(support_fraction, 3),
            "symptoms_excluded_by_gate": evaluation["excluded_no_support"],
            "unsupported_symptoms": evaluation["unsupported_symptoms"],
            "uncertainty": {
                "stability": round(stability, 3),
                "coverage": top_coverage if top_coverage is not None else 0.0,
                "information_level": level,
                "symptom_count": reported,
                "candidate_count": n_candidates,
                "is_probability": False,
                "note": (
                    "The model was trained without probability calibration, so "
                    "no probability is shown. 'Stability' is how often the same "
                    "answer survives removing one symptom at a time; "
                    "'coverage' is how much of the leading condition's usual "
                    "symptom pattern you reported; 'information level' "
                    "describes how much the model had to work with. None of "
                    "these is the chance that you have a condition."
                ),
            },
            "model_context": {
                "decision_scores": {
                    name: round(value, 4)
                    for name, value in score_by_condition.items()
                },
                "model_top": [
                    name for name in sorted(
                        score_by_condition, key=lambda c: -score_by_condition[c]
                    )[:3]
                ],
                "evidence_top": [c["condition"] for c in ranked[:3]],
                "model_agrees_with_evidence": (
                    bool(ranked)
                    and model_rank.get(ranked[0]["condition"]) == 1
                ),
                "note": (
                    "Raw SVM decision-function values, kept for audit. They "
                    "are not probabilities and they do not set the ranking; "
                    "the ranking comes from symptom support measured in "
                    "datasets/processed/training.csv."
                ),
            },
            "model_info": self.model_info(),
        }

    def _evidence_stability(self, known: Sequence[str],
                            evidence: Any) -> float:
        """How often the top candidate survives dropping one symptom."""
        if len(known) <= 1:
            return 1.0
        base = evidence.evaluate(known)
        if not base["candidates"]:
            return 0.0
        top = base["candidates"][0]["condition"]
        holds = 0
        for index in range(len(known)):
            subset = list(known[:index]) + list(known[index + 1:])
            if not subset:
                continue
            trial = evidence.evaluate(subset)
            if trial["candidates"] and \
                    trial["candidates"][0]["condition"] == top:
                holds += 1
        return holds / len(known)

    @staticmethod
    def _describe_insufficiency(*, reason: str, known: Sequence[str],
                                evidence: Any, ranked: List[Dict[str, Any]],
                                n_candidates: int,
                                support_fraction: float) -> Dict[str, Any]:
        """Why we declined to rank, plus what would actually help.

        ``suggested_symptoms`` are symptoms that would split the surviving
        candidates as evenly as possible -- asked neutrally, never asserted.
        """
        messages = {
            "no_consistent_condition": (
                "None of the {n} conditions in the training data ever shows "
                "the symptoms you reported, so there is nothing consistent "
                "to rank. This is an honest 'we cannot tell', not a missing "
                "result."
            ),
            "too_few_symptoms": (
                "You reported {count} symptom. One symptom on its own cannot "
                "be checked against anything, and every record in the "
                "training data carries at least {min_training} symptoms, so "
                "we will not rank conditions from it."
            ),
            "symptoms_do_not_cohere": (
                "The closest-matching condition accounts for only "
                "{matched} of your {count} reported symptoms. Your symptoms "
                "do not fit a single pattern in the training data, so we are "
                "not presenting them as one."
            ),
            "cannot_distinguish": (
                "{n} conditions are supported almost equally by what you "
                "reported -- the top two are less than a factor of two apart. "
                "The training data does not separate them, so naming one "
                "would be guessing."
            ),
        }
        template = messages[reason]
        message = template.format(
            n=n_candidates,
            count=len(known),
            matched=int(round(support_fraction * len(known))),
            min_training=evidence.symptoms_per_row_min,
        )

        # Ask the user to split the remaining candidates, not to confirm a
        # favoured one: pick the symptom that divides them most evenly.
        suggested: List[str] = []
        if len(ranked) >= 2:
            total = len(ranked)
            options = []
            for symptom in evidence.features:
                if symptom in known:
                    continue
                carrying = sum(
                    1 for c in ranked
                    if evidence.p_given(symptom, c["condition"]) > 0
                )
                if 1 <= carrying < total:
                    options.append((abs(carrying - total / 2.0), carrying,
                                    symptom))
            options.sort()
            suggested = [symptom for _, _, symptom in options[:3]]

        return {
            "reason": reason,
            "message": message,
            "candidate_count": n_candidates,
            "support_fraction": round(support_fraction, 3),
            "suggested_symptoms": suggested,
            "note": (
                "We decline to rank rather than return a condition we cannot "
                "support. Adding detail never changes what your symptoms "
                "were -- it only lets the data narrow things down."
            ),
        }

    def _as_frame(self, rows) -> "pd.DataFrame":
        """Wrap raw vectors in a named DataFrame.

        The model was fit with named features, so handing it a bare ndarray
        makes scikit-learn warn (and forfeit its own column-order check).
        """
        import pandas as pd

        return pd.DataFrame(np.asarray(rows), columns=self._feature_names)

    def model_info(self) -> Dict[str, Any]:
        report = self._validation_report
        cv = report.get("grouped_cross_validation", {})
        leakage = report.get("leakage", {})
        return {
            "type": "SVC (linear kernel)",
            "n_features": self.n_features,
            "n_conditions": len(self._class_labels),
            "probability_calibrated": False,
            "random_split_accuracy_is_invalid": bool(
                report.get("random_split_accuracy_is_invalid", True)
            ),
            "grouped_cv_mean_accuracy": cv.get("mean_accuracy"),
            "unique_training_vectors": leakage.get("unique_feature_vectors"),
            "training_rows": leakage.get("rows"),
            "limitations": report.get("limitations", []),
            "robustness_curve": report.get("robustness_by_symptoms_removed", []),
            "generated_by": report.get("generated_by"),
            # How many of the ranked classes rest on a citable association
            # and how many are uncited legacy, so the caveat is visible
            # wherever the model is described, not only in the docs.
            "provenance_tiers": dict(
                (self._provenance or {}).get("tier_counts") or {}
            ),
        }


def get_predictor() -> SymptomPredictor:
    """Process-wide singleton."""
    return SymptomPredictor.instance()
