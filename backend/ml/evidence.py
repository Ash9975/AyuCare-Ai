"""Symptom/condition evidence layer derived from the training data.

Why this exists
---------------

The shipped SVC ranks by its own decision function.  On sparse input (1-2
symptoms) that function is dominated by class bias terms, so it answers
``AIDS -> Acne -> Allergy`` for a cough -- alphabetical order, not evidence.
Nothing in the old path asked whether a condition was even *consistent* with
the symptoms the user reported.

This module supplies the missing question, using only quantities measured
from the training data (``datasets/processed/training.csv``):

``P(s | c)``
    Of the training rows labelled ``c``, the share that contain symptom ``s``.
``P(s)``
    Of all training rows, the share that contain ``s`` -- how common the
    symptom is in the background.
``log-lift(s, c) = log( P(s|c) / P(s) )``
    How much more often ``s`` shows up under ``c`` than it does overall.
    ``> 0`` means the symptom is evidence *for* ``c``; ``< 0`` means it is
    evidence *against*; ``0`` means it says nothing.

Scoring rule
------------

Only symptoms the user actually reported contribute::

    score(c) = sum over reported s with P(s|c) > 0 of  log-lift(s, c)

Unreported symptoms contribute **nothing**.  That is deliberate: an
unreported symptom is *unknown*, not confirmed absent, so it is never
counted against a condition.

Two gates then run before anything is ranked:

``support``
    A condition must exhibit at least one reported symptom somewhere in its
    own training rows.  This is what stops AIDS (0 rows containing ``cough``)
    from ranking first for a cough.
``enrichment``
    A condition must have a total score > 0, i.e. the reported symptoms must
    be *more* likely under it than in the background.  If nothing clears
    this, the honest answer is "cannot narrow this down".

Both gates are data-derived (they are counts and ratios from the dataset),
not hand-tuned overlap thresholds.  They are still **engineering** gates for
consistency and abstention -- they are not, and must not be presented as,
clinical validation.

No symptom overlap count, score, or lift in this module is a probability
that a person has a condition.
"""

from __future__ import annotations

import json
import math
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / "models"
STATS_PATH = MODELS_DIR / "evidence_stats.json"
PROCESSED_TRAINING = ROOT / "datasets" / "processed" / "training.csv"

# A condition's "common" symptoms: present in at least this share of its own
# training rows.  Descriptive only -- used to say what is still unknown.
# 0.6 matches the cut-off ``predictor._load_typical_symptoms`` has always
# used, so "common symptoms" and "missing symptoms" cannot disagree.
COMMON_SYMPTOM_SHARE = 0.6

# ln(2): the top candidate must be at least twice as well supported as the
# runner-up before we call the ranking decisive rather than a tie.
DECISIVE_MARGIN = math.log(2.0)


class EvidenceError(RuntimeError):
    """Raised when the evidence asset is missing or inconsistent."""


class EvidenceModel:
    """Symptom/condition association statistics read from the training data."""

    _lock = threading.Lock()
    _instance: Optional["EvidenceModel"] = None

    def __init__(self, stats: Dict[str, Any]) -> None:
        self.total_rows = int(stats["total_rows"])
        self.features: List[str] = list(stats["features"])
        self.classes: List[str] = list(stats["classes"])
        self.source = str(stats.get("generated_from", "unknown"))

        self._symptom_rows: Dict[str, int] = {
            str(k): int(v) for k, v in stats["symptom_rows"].items()
        }
        self._class_rows: Dict[str, int] = {
            str(k): int(v) for k, v in stats["class_rows"].items()
        }
        self._joint: Dict[str, Dict[str, int]] = {
            str(cls): {str(k): int(v) for k, v in row.items()}
            for cls, row in stats["class_symptom_rows"].items()
        }

        per_row = stats.get("symptoms_per_row") or {}
        self.symptoms_per_row_min = int(per_row.get("min", 0))
        self.symptoms_per_row_median = int(per_row.get("median", 0))
        self.symptoms_per_row_max = int(per_row.get("max", 0))

        missing = [c for c in self.classes if c not in self._joint]
        if missing:
            raise EvidenceError(
                f"evidence_stats.json has no rows for: {missing[:3]} ..."
            )

    # ------------------------------------------------------------- builders
    @classmethod
    def build_stats(cls, csv_path: Optional[Path] = None) -> Dict[str, Any]:
        """Derive the association counts straight from the training data.

        Defaults to the rebuilt dataset (``datasets/processed/training.csv``).
        The legacy ``Training.csv`` can still be passed explicitly for
        comparison, but it is no longer the source: its 41 labels include
        conditions the model no longer emits.
        """
        import pandas as pd

        path = csv_path or (PROCESSED_TRAINING)
        if not path.exists():
            raise EvidenceError(f"training data not found at {path}")

        frame = pd.read_csv(path)
        label_col = ("condition" if "condition" in frame.columns
                     else "prognosis")
        meta = {label_col, "prognosis", "source_row_count", "profile_id"}
        features = [c for c in frame.columns if c not in meta]
        y = frame[label_col].astype(str)

        symptom_rows = {f: int(frame[f].sum()) for f in features}
        class_rows = {str(k): int(v) for k, v in y.value_counts().items()}
        joint: Dict[str, Dict[str, int]] = {}
        for cls, group in frame.groupby(y):
            joint[str(cls)] = {f: int(group[f].sum()) for f in features}

        per_row = frame[features].sum(axis=1)
        return {
            "generated_from": str(path.name),
            "total_rows": int(len(frame)),
            "features": features,
            "classes": sorted(joint),
            "symptom_rows": symptom_rows,
            "class_rows": class_rows,
            "class_symptom_rows": joint,
            # How many symptoms a single training record carries.  Used to
            # say when a user's input is below anything the model ever saw.
            "symptoms_per_row": {
                "min": int(per_row.min()),
                "median": int(per_row.median()),
                "max": int(per_row.max()),
            },
        }

    @classmethod
    def write_stats(cls, csv_path: Optional[Path] = None) -> Path:
        stats = cls.build_stats(csv_path)
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        STATS_PATH.write_text(json.dumps(stats, indent=1), encoding="utf-8")
        return STATS_PATH

    @classmethod
    def load(cls) -> "EvidenceModel":
        with cls._lock:
            if cls._instance is None:
                if not STATS_PATH.exists():
                    raise EvidenceError(
                        "models/evidence_stats.json is missing. Run "
                        "`python -m backend.ml.evidence --build` first."
                    )
                cls._instance = cls(json.loads(
                    STATS_PATH.read_text(encoding="utf-8")))
            return cls._instance

    # ----------------------------------------------------------- probability
    def p_symptom(self, symptom: str) -> float:
        """P(s) across the whole training set."""
        if self.total_rows == 0:
            return 0.0
        return self._symptom_rows.get(symptom, 0) / self.total_rows

    def p_given(self, symptom: str, condition: str) -> float:
        """P(s | c) -- share of the condition's own rows containing s."""
        rows = self._class_rows.get(condition, 0)
        if rows == 0:
            return 0.0
        return self._joint.get(condition, {}).get(symptom, 0) / rows

    def log_lift(self, symptom: str, condition: str) -> Optional[float]:
        """log(P(s|c) / P(s)), or ``None`` when the term is undefined.

        ``None`` means either the condition never exhibits the symptom
        (evidence against / unsupported) or the symptom never appears in
        training at all (a dead feature, so it carries no information).
        """
        p_s = self.p_symptom(symptom)
        if p_s <= 0.0:
            return None
        p_sc = self.p_given(symptom, condition)
        if p_sc <= 0.0:
            return None
        return math.log(p_sc / p_s)

    def symptom_in_n_classes(self, symptom: str) -> int:
        """How many of the 41 conditions ever exhibit this symptom."""
        return sum(
            1 for cls in self.classes
            if self._joint.get(cls, {}).get(symptom, 0) > 0
        )

    # -------------------------------------------------------------- evaluate
    def evaluate(self, reported: Sequence[str]) -> Dict[str, Any]:
        """Score and gate candidate conditions for the reported symptoms.

        Returns a dict with:

        ``candidates``
            Conditions passing both gates, best-supported first.
        ``excluded_no_support``
            Conditions whose own training rows contain *none* of the
            reported symptoms.
        ``excluded_no_enrichment``
            Conditions that do exhibit a reported symptom but for which the
            symptoms are not more likely than background (score <= 0).
        ``unsupported_symptoms``
            Reported symptoms that never appear in training at all, so they
            cannot inform any condition.
        """
        reported = [s for s in dict.fromkeys(reported) if s]
        in_features = set(self.features)
        known = [s for s in reported if s in in_features]
        unsupported = [s for s in reported if s not in in_features
                       or self.p_symptom(s) <= 0.0]

        scored: List[Dict[str, Any]] = []
        no_support: List[str] = []
        no_enrichment: List[str] = []

        for condition in self.classes:
            matched: List[str] = []
            unexplained: List[str] = []
            total = 0.0

            for symptom in known:
                if self.p_given(symptom, condition) <= 0.0:
                    # Condition never exhibits this symptom in training.
                    unexplained.append(symptom)
                    continue
                matched.append(symptom)
                lift = self.log_lift(symptom, condition)
                if lift is not None:
                    total += lift

            if not matched:
                no_support.append(condition)
                continue
            if total <= 0.0:
                no_enrichment.append(condition)
                continue

            common = [
                s for s in self.features
                if self.p_given(s, condition) >= COMMON_SYMPTOM_SHARE
            ]
            scored.append({
                "condition": condition,
                "score": total,
                "matched": matched,
                "unexplained": unexplained,
                "common_symptoms": common,
                "missing_common": [s for s in common if s not in known],
                "support": "full" if not unexplained else "partial",
            })

        scored.sort(key=lambda c: (-c["score"], c["condition"]))

        if len(scored) >= 2:
            margin = scored[0]["score"] - scored[1]["score"]
        else:
            margin = None

        return {
            "candidates": scored,
            "excluded_no_support": no_support,
            "excluded_no_enrichment": no_enrichment,
            "unsupported_symptoms": unsupported,
            "reported": known,
            "margin": margin,
            "decisive": (
                len(scored) == 1
                or (margin is not None and margin >= DECISIVE_MARGIN)
            ),
        }

    # ------------------------------------------------------------- helpers
    def common_symptoms(self, condition: str,
                        limit: int = 10) -> List[str]:
        rows = self._joint.get(condition, {})
        n = self._class_rows.get(condition, 0)
        if n == 0:
            return []
        pairs = [(s, c / n) for s, c in rows.items()
                 if c / n >= COMMON_SYMPTOM_SHARE]
        pairs.sort(key=lambda t: -t[1])
        return [s for s, _ in pairs[:limit]]

    def summary(self) -> Dict[str, Any]:
        dead = [s for s in self.features if self.p_symptom(s) <= 0.0]
        return {
            "total_rows": self.total_rows,
            "n_features": len(self.features),
            "n_classes": len(self.classes),
            "dead_features": dead,
            "symptoms_per_row": {
                "min": self.symptoms_per_row_min,
                "median": self.symptoms_per_row_median,
                "max": self.symptoms_per_row_max,
            },
            "source": self.source,
            "note": (
                "Association counts measured from the training set. They "
                "describe how symptoms co-occur with labels in that file; "
                "they are not clinical probabilities."
            ),
        }


def get_evidence() -> EvidenceModel:
    """Process-wide singleton."""
    return EvidenceModel.load()


if __name__ == "__main__":  # pragma: no cover
    import sys

    if "--build" in sys.argv:
        out = EvidenceModel.write_stats()
        model = EvidenceModel.load()
        print(f"wrote {out}")
        print(model.summary())
    else:
        print("usage: python -m backend.ml.evidence --build")
        sys.exit(2)
