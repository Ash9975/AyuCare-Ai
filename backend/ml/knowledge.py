"""Condition knowledge assembled from the reference datasets shipped in the repo.

Everything here is **reference data, not a treatment protocol**.  It is used to
explain a model suggestion in plain English and to describe sensible next
steps.  Two datasets are deliberately *not* surfaced:

``datasets/medications.csv``
    Drug names.  Presenting a list of medicines as a suggestion would amount
    to prescribing, which this product must not do.  Medication decisions belong
    with a licensed clinician who knows the patient's history.

``datasets/workout_df.csv``
    Misnamed: its ``workout`` column actually holds diet and general lifestyle
    lines.  It is loaded as ``lifestyle_tips`` so it is never presented as an
    exercise plan.

Disease keys are whitespace-normalised on both sides because several datasets
disagree about trailing spaces (``"Diabetes "`` vs ``"Diabetes"``).
"""

from __future__ import annotations

import ast
import json
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATASETS = ROOT / "datasets"

# The date every reference file below was last read and checked for
# attribution.  Bump this whenever the files are re-reviewed -- a source
# list without a review date is just a claim.
REVIEW_DATE = "2026-12-08"

# Where each piece of displayed text actually comes from.  Attribution is
# recorded honestly: these files ship in the repository without an author,
# citation, licence or version, which is itself a limitation the user is
# entitled to see.  Nothing here is a clinical source, and nothing here is
# invented to look like one.
SOURCE_CATALOG = [
    {
        "file": "datasets/description.csv",
        "used_for": "Condition descriptions shown on result cards",
        "attribution": "None recorded in this repository (no author, citation "
                       "or version)",
        "reviewed_on": REVIEW_DATE,
        "limitation": "Unattributed plain text; not reviewed by a clinician "
                      "and not a substitute for a medical reference.",
    },
    {
        "file": "datasets/precautions_df.csv",
        "used_for": "Next steps on result cards",
        "attribution": "None recorded in this repository",
        "reviewed_on": REVIEW_DATE,
        "limitation": "General self-care wording only; it does not know your "
                      "history, medicines or allergies.",
    },
    {
        "file": "datasets/diets.csv",
        "used_for": "Diet suggestions in care guidance",
        "attribution": "None recorded in this repository",
        "reviewed_on": REVIEW_DATE,
        "limitation": "General food suggestions; not individualised nutrition "
                      "advice.",
    },
    {
        "file": "datasets/workout_df.csv",
        "used_for": "Lifestyle suggestions in care guidance",
        "attribution": "None recorded in this repository",
        "reviewed_on": REVIEW_DATE,
        "limitation": "The file is misnamed: its 'workout' column holds diet "
                      "and lifestyle lines. Loaded as lifestyle, never as an "
                      "exercise prescription.",
    },
    {
        "file": "datasets/ayurvedic.csv",
        "used_for": "Optional complementary Ayurvedic notes",
        "attribution": "None recorded in this repository",
        "reviewed_on": REVIEW_DATE,
        "limitation": "Wellness text only. It is never presented as a "
                      "treatment, never personalised, and never a reason to "
                      "start, change or stop any medicine.",
    },
    {
        "file": "datasets/Symptom-severity.csv",
        "used_for": "Relative weight shown for reported symptoms",
        "attribution": "None recorded in this repository",
        "reviewed_on": REVIEW_DATE,
        "limitation": "A numeric weight from an unattributed file; it is not "
                      "a clinical severity score.",
    },
    {
        "file": "Training.csv + models/svc.pkl",
        "used_for": "Which conditions the model can suggest at all, and how "
                    "symptoms are associated with them",
        "attribution": "None recorded in this repository",
        "reviewed_on": REVIEW_DATE,
        "limitation": "4920 rows but only 304 unique symptom combinations, "
                      "with no patient-level or clinical provenance. Accuracy "
                      "on this file cannot be read as clinical accuracy "
                      "(reports/phase2_dataset_quality.md).",
    },
]

# Independent organisations a person can read for general health
# information.  These are *not* the source of anything shown on this page --
# they are where to go instead of trusting a screen.  Top-level URLs only:
# linking to a specific article would imply we checked that page.
REFERENCE_ORGANISATIONS = [
    {"name": "World Health Organization", "url": "https://www.who.int",
     "note": "General health information and health-system guidance."},
    {"name": "NHS (United Kingdom)", "url": "https://www.nhs.uk",
     "note": "Symptom-based self-care and when to seek care."},
    {"name": "MedlinePlus (US National Library of Medicine)",
     "url": "https://medlineplus.gov",
     "note": "Plain-language summaries of conditions and tests."},
]

# Generic, safe advice that applies regardless of what the model suggested.
MONITORING_ADVICE = [
    "Write down when symptoms started and what makes them better or worse.",
    "Track temperature, fluid intake, and how much you can eat each day.",
    "Note whether symptoms are improving, unchanged, or worsening day by day.",
    "Keep a list of any medicines you take, including doses.",
]

GENERAL_ESCALATION = [
    "Symptoms are getting noticeably worse instead of better.",
    "You develop a high fever, confusion, fainting, or trouble breathing.",
    "Symptoms persist beyond a week without improvement.",
    "Symptoms are interfering with eating, drinking, sleeping, or working.",
]


def _normalise(name: Any) -> str:
    """Trim and collapse whitespace so dataset keys line up."""
    if name is None or (isinstance(name, float) and pd.isna(name)):
        return ""
    return re.sub(r"\s+", " ", str(name)).strip().lower()


def _parse_list(value: Any) -> List[str]:
    """Datasets store lists as python-literal strings."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    if not text:
        return []
    try:
        parsed = ast.literal_eval(text)
        if isinstance(parsed, (list, tuple)):
            return [str(v).strip() for v in parsed if str(v).strip()]
    except (ValueError, SyntaxError):
        pass
    # Fall back on a semicolon / comma split.
    parts = re.split(r"[;,]", text)
    return [p.strip() for p in parts if p.strip()]


class ConditionKnowledge:
    """Read-only lookups over the reference CSVs, loaded once per process."""

    _lock = threading.Lock()
    _instance: Optional["ConditionKnowledge"] = None

    def __init__(self) -> None:
        self._descriptions: Dict[str, str] = {}
        self._precautions: Dict[str, List[str]] = {}
        self._diets: Dict[str, List[str]] = {}
        self._lifestyle: Dict[str, List[str]] = {}
        self._ayurvedic: Dict[str, List[str]] = {}
        self._severity: Dict[str, int] = {}
        self._missing: List[str] = []

    @classmethod
    def instance(cls) -> "ConditionKnowledge":
        with cls._lock:
            if cls._instance is None:
                knowledge = cls()
                knowledge._load()
                cls._instance = knowledge
            return cls._instance

    # ------------------------------------------------------------------ load
    def _read(self, name: str) -> Optional[pd.DataFrame]:
        path = DATASETS / name
        if not path.exists():
            self._missing.append(name)
            return None
        try:
            return pd.read_csv(path)
        except Exception:  # pragma: no cover - corrupt reference file
            self._missing.append(name)
            return None

    def _load(self) -> None:
        descriptions = self._read("description.csv")
        if descriptions is not None:
            for _, row in descriptions.iterrows():
                key = _normalise(row.get("Disease"))
                if key:
                    self._descriptions[key] = str(row.get("Description") or "").strip()

        precautions = self._read("precautions_df.csv")
        if precautions is not None:
            columns = [c for c in precautions.columns if str(c).startswith("Precaution")]
            for _, row in precautions.iterrows():
                key = _normalise(row.get("Disease"))
                if not key:
                    continue
                items = [str(row[c]).strip() for c in columns
                         if c in row and isinstance(row[c], str) and row[c].strip()]
                self._precautions[key] = items

        diets = self._read("diets.csv")
        if diets is not None:
            for _, row in diets.iterrows():
                key = _normalise(row.get("Disease"))
                if key:
                    self._diets[key] = _parse_list(row.get("Diet"))

        # Misnamed column: these are diet/lifestyle lines, not workouts.
        lifestyle = self._read("workout_df.csv")
        if lifestyle is not None and "workout" in lifestyle.columns:
            for _, row in lifestyle.iterrows():
                key = _normalise(row.get("disease"))
                if not key:
                    continue
                item = str(row.get("workout") or "").strip()
                if item:
                    self._lifestyle.setdefault(key, []).append(item)

        ayurvedic = self._read("ayurvedic.csv")
        if ayurvedic is not None:
            for _, row in ayurvedic.iterrows():
                key = _normalise(row.get("Disease"))
                value = str(row.get("Ayurvedic Medicines") or "").strip()
                if key and value:
                    self._ayurvedic[key] = [
                        part.strip() for part in value.split(";") if part.strip()
                    ]

        severity = self._read("Symptom-severity.csv")
        if severity is not None:
            for _, row in severity.iterrows():
                key = str(row.get("Symptom") or "").strip()
                if key:
                    try:
                        self._severity[key] = int(row.get("weight"))
                    except (TypeError, ValueError):
                        continue

    # -------------------------------------------------------------- lookups
    @property
    def missing_datasets(self) -> List[str]:
        return list(self._missing)

    def description(self, condition: str) -> str:
        return self._descriptions.get(_normalise(condition), "")

    def precautions(self, condition: str) -> List[str]:
        return list(self._precautions.get(_normalise(condition), []))

    def diet(self, condition: str) -> List[str]:
        return list(self._diets.get(_normalise(condition), []))

    def lifestyle(self, condition: str) -> List[str]:
        return list(self._lifestyle.get(_normalise(condition), []))

    def ayurvedic(self, condition: str) -> List[str]:
        return list(self._ayurvedic.get(_normalise(condition), []))

    def symptom_severity(self, symptom_key: str) -> Optional[int]:
        return self._severity.get(symptom_key)

    def highest_severity_symptoms(self, symptom_keys: List[str]) -> List[Dict[str, Any]]:
        """Reported symptoms ranked by how weighty the reference data says."""
        scored = []
        for key in symptom_keys:
            weight = self._severity.get(key)
            if weight is not None:
                scored.append({"symptom": key, "weight": int(weight)})
        scored.sort(key=lambda item: item["weight"], reverse=True)
        return scored

    def condition_payload(self, condition: str) -> Dict[str, Any]:
        """Everything the results page shows for one candidate condition."""
        description = self.description(condition)
        return {
            "condition": condition,
            "description": description or "No reference description is available "
                                          "for this condition.",
            "precautions": self.precautions(condition),
            "diet": self.diet(condition),
            "lifestyle": self.lifestyle(condition),
            "ayurvedic": self.ayurvedic(condition),
            "has_reference_data": bool(description or self.precautions(condition)),
            "source_files": self.condition_sources(condition),
        }

    # -------------------------------------------------------------- sources
    @staticmethod
    def sources() -> Dict[str, Any]:
        """Provenance for everything on the result page, with review dates."""
        return {
            "reviewed_on": REVIEW_DATE,
            "local_files": [dict(entry) for entry in SOURCE_CATALOG],
            "independent_references": [dict(entry)
                                       for entry in REFERENCE_ORGANISATIONS],
            "note": (
                "Each section of this page is built from a different place: "
                "the model suggests conditions, the files above supply the "
                "plain-English text and next steps, the safety screen decides "
                "whether to run at all, and the AI explanation only restates "
                "what is already on this page. The local files carry no "
                "citation or clinical review, so their wording is general "
                "information, not medical advice. The independent "
                "organisations listed are where to read more -- nothing on "
                "this page was taken from them."
            ),
        }

    def condition_sources(self, condition: str) -> List[str]:
        """Which local files contributed text shown for one condition."""
        key = _normalise(condition)
        files = []
        if key in self._descriptions:
            files.append("datasets/description.csv")
        if key in self._precautions:
            files.append("datasets/precautions_df.csv")
        if key in self._diets:
            files.append("datasets/diets.csv")
        if key in self._lifestyle:
            files.append("datasets/workout_df.csv")
        if key in self._ayurvedic:
            files.append("datasets/ayurvedic.csv")
        return files


def get_knowledge() -> ConditionKnowledge:
    return ConditionKnowledge.instance()
