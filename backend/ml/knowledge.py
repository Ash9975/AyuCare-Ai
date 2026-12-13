"""Condition knowledge assembled from the open-licensed reference file.

Everything here is **reference data, not a treatment protocol**.  It is used to
explain a model suggestion in plain English and to describe sensible next
steps.

What it reads
-------------

``datasets/reference/conditions.csv``
    One row per condition the model can emit.  ``description`` and
    ``lifestyle`` are **verbatim extracts** from the NHS page named in that
    row's ``source_url``; ``precautions`` holds the source's own "see a
    doctor if" escalation wording.  Every row carries its licence and the
    source page's last-reviewed date, so any sentence on a result card can be
    traced back to a page a reader can open.  See ``datasets/reference/SOURCES.md``.

``datasets/reference/guidance.json``
    The five condition-specific sections of the care-guidance block --
    precautions, diet, ayurvedic herbs, medicines and lifestyle -- each as
    ``{available, items, source, note}`` with its own provenance.  Built by
    ``backend/ml/build_guidance.py`` from the four verbatim extracts; every
    item is a quotation, and ``available: false`` is the honest empty state
    for a condition no open-licensed source covers.

What it deliberately does not read
----------------------------------

``datasets/medications.csv``
    Drug names from the retired unattributed file.  The medicine section of
    the guidance block now comes instead from
    ``datasets/reference/source_extracts_medicines.json`` -- verbatim NHS
    treatment-page wording with no dose, no frequency and no instruction to
    start, stop or change anything.  Medication decisions belong with a
    licensed clinician who knows the patient's history.

``datasets/diets.csv``, ``datasets/workout_df.csv``, ``datasets/ayurvedic.csv``
    Unattributed, unlicensed text with no citation, author or version.  They
    were retired to ``datasets/archive/v1_unattributed_originals/`` rather
    than rewritten, because there is no honest way to attribute them.  The
    diet and ayurvedic-herb sections now come from
    ``datasets/reference/source_extracts_diet.json`` and
    ``datasets/reference/source_extracts_herbs.json`` instead.

``datasets/Symptom-severity.csv``
    Hand-assigned weights with no stated rationale (and two known defects:
    a row literally named ``prognosis``, and ``fluid_overload`` appearing
    twice with conflicting weights).  Retired; nothing in the product shows a
    numeric severity score any more.

``datasets/description.csv``, ``datasets/precautions_df.csv``
    Replaced by ``datasets/reference/conditions.csv`` for the same reason:
    no licence, no author, no way to check a single sentence.

Disease keys are whitespace-normalised on both sides because the legacy files
disagreed about trailing spaces (``"Diabetes "`` vs ``"Diabetes"``).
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
REFERENCE_DIR = DATASETS / "reference"
CONDITIONS_CSV = REFERENCE_DIR / "conditions.csv"
GUIDANCE_JSON = REFERENCE_DIR / "guidance.json"

# The date the reference file below was last read and re-checked against its
# sources.  Bump this whenever the files are re-reviewed -- a source list
# without a review date is just a claim.
REVIEW_DATE = "2026-12-13"

# Where each piece of displayed text actually comes from.  Attribution is
# recorded per file *and* per row: ``conditions.csv`` carries a
# ``source_url``/``source_license`` pair on every condition, so the claim
# below can be checked row by row rather than taken on trust.  Nothing here
# is a clinical source, and nothing here is invented to look like one.
SOURCE_CATALOG = [
    {
        "file": "datasets/reference/conditions.csv",
        "used_for": "Condition descriptions and next steps shown on result "
                    "cards",
        "attribution": "Verbatim extracts from NHS.uk condition pages, "
                       "reproduced under the Open Government Licence v3.0 "
                       "(Crown copyright, NHS). Every row records its own "
                       "source URL, licence and the page's last-reviewed "
                       "date.",
        "reviewed_on": REVIEW_DATE,
        "limitation": "Plain-language public information quoted from the "
                      "source. It has not been reviewed by a clinician for "
                      "this product and takes no account of your history, "
                      "medicines or allergies.",
        "url": "https://www.nhs.uk",
        "license": "Open Government Licence v3.0 (Crown copyright, NHS)",
        "retrieved_on": "2026-12-11",
        "covers": "All 25 model conditions where an NHS condition page "
                  "exists (24 of 25); sections: description, precautions, "
                  "lifestyle",
    },
    {
        "file": "datasets/reference/guidance.json",
        "used_for": "The five condition-specific care-guidance sections: "
                    "precautions, diet, ayurvedic herbs, medicines and "
                    "lifestyle",
        "attribution": "Built by backend/ml/build_guidance.py from verbatim "
                       "NHS.uk extracts reproduced under the Open "
                       "Government Licence v3.0 (Crown copyright, NHS) and "
                       "verbatim NCCIH extracts in the public domain. Every "
                       "section records its own source URL, licence and "
                       "attribution.",
        "reviewed_on": REVIEW_DATE,
        "limitation": "Public information quoted from the sources. It has "
                      "not been reviewed by a clinician for this product, "
                      "takes no account of your history, medicines or "
                      "allergies, and is not a recommendation: no dose and "
                      "no instruction to start, stop or change any medicine "
                      "or herb appears in it.",
        "url": "https://www.nhs.uk / https://www.nccih.nih.gov",
        "license": "Open Government Licence v3.0 (NHS text); public domain "
                   "(NCCIH text)",
        "retrieved_on": "2026-12-12",
        "covers": "25 conditions; sections: precautions, diet, ayurvedic, "
                  "medications, lifestyle",
    },
    {
        "file": "datasets/reference/source_extracts_diet.json",
        "used_for": "Raw verbatim NHS dietary harvest guidance.json is "
                    "built from -- kept so every diet quote can be "
                    "re-checked against the fetched page",
        "attribution": "NHS website, quoted verbatim under the Open "
                       "Government Licence v3.0",
        "reviewed_on": REVIEW_DATE,
        "limitation": "16 of 25 conditions have a matching NHS dietary "
                      "page; the other 9 are recorded as not_found rather "
                      "than filled from another page. No quantities, "
                      "portion sizes or numeric targets were recorded.",
        "url": "https://www.nhs.uk",
        "license": "Open Government Licence v3.0 (Crown copyright, NHS)",
        "retrieved_on": "2026-12-12",
        "covers": "16 conditions; section: diet",
    },
    {
        "file": "datasets/reference/source_extracts_medicines.json",
        "used_for": "Raw verbatim NHS treatment-page harvest for the "
                    "medicines section -- names, stated purposes and "
                    "warnings only",
        "attribution": "NHS website, quoted verbatim under the Open "
                       "Government Licence v3.0",
        "reviewed_on": REVIEW_DATE,
        "limitation": "24 of 25 conditions have a matching NHS treatment "
                      "page. By documented rule the file contains no dose "
                      "amount, unit, frequency or treatment duration, and "
                      "no instruction to start, continue, finish or adjust "
                      "a medicine. It is a quotation of what the source "
                      "says, not a prescription.",
        "url": "https://www.nhs.uk",
        "license": "Open Government Licence v3.0 (Crown copyright, NHS)",
        "retrieved_on": "2026-12-12",
        "covers": "24 conditions; section: medicines",
    },
    {
        "file": "datasets/reference/source_extracts_herbs.json",
        "used_for": "Raw verbatim NCCIH herb fact-sheet harvest for the "
                    "ayurvedic herbs section, with evidence classification "
                    "and safety wording",
        "attribution": "NCCIH (National Institutes of Health), quoted "
                       "verbatim",
        "reviewed_on": REVIEW_DATE,
        "limitation": "15 of 25 conditions have at least one NCCIH fact "
                      "sheet that itself discusses the condition; the "
                      "other 10 are recorded as not_found rather than "
                      "linked by inference. Evidence labels describe what "
                      "the source says about the evidence, not clinical "
                      "effectiveness for you.",
        "url": "https://www.nccih.nih.gov",
        "license": "Public domain: text on the NCCIH website is not "
                   "copyrighted (https://nccih.nih.gov/tools/privacy); US "
                   "Government work under 17 U.S.C. 105",
        "retrieved_on": "2026-12-12",
        "covers": "15 conditions; section: ayurvedic",
    },
    {
        "file": "datasets/processed/training.csv",
        "used_for": "Which conditions the model can suggest at all, and how "
                    "symptoms are associated with them",
        "attribution": "None recorded in this repository (no author, "
                       "citation or version)",
        "reviewed_on": REVIEW_DATE,
        "limitation": "195 rows over 25 conditions, derived from an "
                      "unattributed legacy matrix with no patient-level or "
                      "clinical provenance. The classes are separable by "
                      "distance alone, so accuracy on this file cannot be "
                      "read as clinical accuracy "
                      "(reports/model_evaluation.md).",
    },
    {
        "file": "datasets/archive/v1_unattributed_originals/datasets/"
                "description.csv",
        "used_for": "RETIRED -- no longer read by the product; listed only "
                    "so the replacement is auditable",
        "attribution": "None recorded in this repository (no author, "
                       "citation or version)",
        "reviewed_on": REVIEW_DATE,
        "limitation": "Stands for the unattributed reference files removed "
                      "from datasets/ (description, precautions_df, diets, "
                      "workout_df, ayurvedic, medications, "
                      "Symptom-severity). None carried a licence or a "
                      "citation, so they were archived rather than reused.",
    },
]

# Independent organisations a person can read for general health
# information.  Note that NHS.uk *also* supplies the quoted text in
# ``conditions.csv`` -- that is recorded per row in the CSV and in
# SOURCE_CATALOG above, not hidden here.  These are where to read more, not
# the sole source of anything on the page.  Top-level URLs only: linking to a
# specific article would imply we checked that page.
REFERENCE_ORGANISATIONS = [
    {"name": "World Health Organization", "url": "https://www.who.int",
     "note": "General health information and health-system guidance."},
    {"name": "NHS (United Kingdom)", "url": "https://www.nhs.uk",
     "note": "Symptom-based self-care and when to seek care. Its condition "
             "pages are the quoted source for the descriptions on this page."},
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
    "Do not start, stop or change a prescribed medicine without talking to "
    "the person who prescribed it.",
]

GENERAL_ESCALATION = [
    "Symptoms are getting noticeably worse instead of better.",
    "You develop a high fever, confusion, fainting, or trouble breathing.",
    "Symptoms persist beyond a week without improvement.",
    "Symptoms are interfering with eating, drinking, sleeping, or working.",
]

# Columns the reference file must have.  A missing optional column degrades to
# an empty value rather than raising, so a partial file still serves the
# conditions it does cover.
_LIST_COLUMNS = ("precautions", "lifestyle")

# The five condition-specific sections served from guidance.json, in the
# order the result page shows them.
GUIDANCE_SECTIONS = ("precautions", "diet", "ayurvedic", "medications",
                     "lifestyle")


def _normalise(name: Any) -> str:
    """Trim and collapse whitespace so dataset keys line up."""
    if name is None or (isinstance(name, float) and pd.isna(name)):
        return ""
    return re.sub(r"\s+", " ", str(name)).strip().lower()


def _parse_list(value: Any) -> List[str]:
    """Reference cells store lists as JSON arrays (legacy: python literals)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
        if isinstance(parsed, (list, tuple)):
            return [str(v).strip() for v in parsed if str(v).strip()]
    except (ValueError, TypeError):
        pass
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
    """Read-only lookups over the reference file, loaded once per process."""

    _lock = threading.Lock()
    _instance: Optional["ConditionKnowledge"] = None

    def __init__(self) -> None:
        self._descriptions: Dict[str, str] = {}
        self._precautions: Dict[str, List[str]] = {}
        self._lifestyle: Dict[str, List[str]] = {}
        self._sources: Dict[str, Dict[str, str]] = {}
        self._guidance: Dict[str, Dict[str, Any]] = {}
        self._guidance_meta: Dict[str, Any] = {}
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
    def _load(self) -> None:
        if not CONDITIONS_CSV.exists():
            self._missing.append("datasets/reference/conditions.csv")
            return
        try:
            frame = pd.read_csv(CONDITIONS_CSV)
        except Exception:  # pragma: no cover - corrupt reference file
            self._missing.append("datasets/reference/conditions.csv")
            return

        for _, row in frame.iterrows():
            key = _normalise(row.get("condition"))
            if not key:
                continue

            description = str(row.get("description") or "").strip()
            if description:
                self._descriptions[key] = description

            for column in _LIST_COLUMNS:
                items = _parse_list(row.get(column))
                if not items:
                    continue
                if column == "precautions":
                    self._precautions[key] = items
                else:
                    self._lifestyle[key] = items

            # Per-row provenance.  A row with no URL is recorded as
            # unsourced rather than inheriting a blanket claim.
            url = str(row.get("source_url") or "").strip()
            self._sources[key] = {
                "name": str(row.get("source_name") or "").strip(),
                "url": url,
                "section": str(row.get("source_section") or "").strip(),
                "license": str(row.get("source_license") or "").strip(),
                "attribution": str(row.get("source_attribution") or "").strip(),
                "reviewed": str(row.get("source_reviewed") or "").strip(),
                "file": "datasets/reference/conditions.csv",
            }

        self._load_guidance()

    def _load_guidance(self) -> None:
        """Read the five guidance sections built by build_guidance.py."""
        if not GUIDANCE_JSON.exists():
            self._missing.append("datasets/reference/guidance.json")
            return
        try:
            data = json.loads(GUIDANCE_JSON.read_text(encoding="utf-8"))
        except Exception:  # pragma: no cover - corrupt guidance file
            self._missing.append("datasets/reference/guidance.json")
            return
        if not isinstance(data, dict):
            self._missing.append("datasets/reference/guidance.json")
            return
        self._guidance_meta = dict(data.get("_meta") or {})
        for key, value in data.items():
            if key == "_meta" or not isinstance(value, dict):
                continue
            self._guidance[_normalise(key)] = value

    # -------------------------------------------------------------- lookups
    @property
    def missing_datasets(self) -> List[str]:
        return list(self._missing)

    @property
    def condition_count(self) -> int:
        return len(set(self._descriptions) | set(self._precautions)
                   | set(self._lifestyle))

    def description(self, condition: str) -> str:
        return self._descriptions.get(_normalise(condition), "")

    def precautions(self, condition: str) -> List[str]:
        """The source's own escalation wording: when to get seen."""
        return list(self._precautions.get(_normalise(condition), []))

    def lifestyle(self, condition: str) -> List[str]:
        """The source's own self-care wording: what to do at home."""
        return list(self._lifestyle.get(_normalise(condition), []))

    def diet(self, condition: str) -> List[str]:
        """Dietary item texts for the condition, or ``[]``.

        Read from ``datasets/reference/guidance.json`` (built from the NHS
        dietary extract).  Empty means either that no open-licensed source
        covers this condition or that the source names nothing -- use
        ``guidance_sections`` to tell those two apart.
        """
        section = self.guidance_sections(condition).get("diet") or {}
        return [str(item.get("text", ""))
                for item in section.get("items") or []
                if isinstance(item, dict) and item.get("text")]

    def guidance_sections(self, condition: str) -> Dict[str, Any]:
        """The five condition-specific guidance sections for one label.

        Each section is ``{available, items, source, note}``.  A condition
        with no row in ``guidance.json`` gets every section in its honest
        empty state rather than text borrowed from another condition.
        """
        record = self._guidance.get(_normalise(condition))
        out: Dict[str, Any] = {}
        for key in GUIDANCE_SECTIONS:
            section = (record or {}).get(key)
            if isinstance(section, dict):
                out[key] = dict(section)
            else:
                out[key] = {
                    "available": False,
                    "items": [],
                    "source": {},
                    "note": "No open-licensed reference data is available "
                            "for this condition.",
                }
        return out

    def guidance_meta(self) -> Dict[str, Any]:
        """Build provenance for guidance.json: inputs, method, coverage."""
        return dict(self._guidance_meta)

    def guidance_coverage(self) -> Dict[str, Any]:
        """Per-section counts of available / empty / unavailable."""
        return dict(self._guidance_meta.get("coverage") or {})

    def condition_payload(self, condition: str) -> Dict[str, Any]:
        """Everything the results page shows for one candidate condition."""
        description = self.description(condition)
        precautions = self.precautions(condition)
        return {
            "condition": condition,
            "description": description or "No reference description is available "
                                          "for this condition.",
            "precautions": precautions,
            # No open-licensed source was transcribed for diet, so the
            # caller supplies its generic fallback.
            "diet": [],
            "lifestyle": self.lifestyle(condition),
            # Retired along with datasets/ayurvedic.csv; the key stays so
            # the payload shape does not change.
            "ayurvedic": [],
            "has_reference_data": bool(description or precautions),
            "source_files": self.condition_sources(condition),
            "source": self.condition_source(condition),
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
                "the model suggests conditions; the plain-English "
                "descriptions and next steps are quoted verbatim from the "
                "NHS pages named on each row of "
                "datasets/reference/conditions.csv and reproduced under the "
                "Open Government Licence v3.0; the care-guidance sections "
                "(precautions, diet, ayurvedic herbs, medicines and "
                "lifestyle) are quoted verbatim in "
                "datasets/reference/guidance.json from NHS pages under the "
                "Open Government Licence v3.0 and from NCCIH herb fact "
                "sheets in the public domain, with the page named on every "
                "section; the safety screen decides whether to run at all; "
                "and the AI explanation only restates what is already on "
                "this page. Nothing on this page has been clinically "
                "reviewed, and none of it is a diagnosis. The independent "
                "organisations listed are where to read more in general."
            ),
        }

    def condition_sources(self, condition: str) -> List[str]:
        """Which local files contributed text shown for one condition."""
        entry = self._sources.get(_normalise(condition))
        if not entry:
            return []
        return [entry["file"]]

    def condition_source(self, condition: str) -> Dict[str, str]:
        """Row-level provenance: the exact page a sentence was taken from.

        Returns an empty dict when the condition has no reference row, so
        the caller can tell "no text" from "text with no citation".
        """
        return dict(self._sources.get(_normalise(condition), {}))


def get_knowledge() -> ConditionKnowledge:
    return ConditionKnowledge.instance()
