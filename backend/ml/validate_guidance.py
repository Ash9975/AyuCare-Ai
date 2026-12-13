"""Validate ``datasets/reference/guidance.json`` against its extracts.

Why this exists
---------------

``build_guidance.py`` copies quotations out of four harvest files.  This
script is the cheap, network-free check that it did exactly that and
nothing else, so a future edit to the builder (or to the file itself)
fails loudly instead of shipping an unsourced sentence.

What it checks
--------------

1. **Structure** -- every condition has all five sections, each shaped
   ``{available, items, source, note}``, with the honest empty state
   (no items, no source, a note) whenever ``available`` is false.
2. **Provenance** -- an available section with items must carry a source
   with a name, an https URL, a licence and an attribution; NHS sections
   must say "Open Government Licence", the herb section must be NCCIH
   public domain.
3. **Verbatim** -- every displayed string must appear (whitespace
   normalised) in the extract the section was built from.  The build
   step may not paraphrase.
4. **No dosing, no prescribing** -- no dose unit, frequency or treatment
   duration anywhere, no positive start/continue/finish instruction, and
   the medicine section must carry its "not a recommendation" statement.
5. **Controlled vocabulary** -- herb evidence classes come from the
   documented list; retired unattributed files are not read by anything.

Run from the project root::

    python -m backend.ml.validate_guidance
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DIR = ROOT / "datasets" / "reference"

SECTIONS = ("precautions", "diet", "ayurvedic", "medications", "lifestyle")
EVIDENCE_CLASSES = {
    "traditional_use_only",
    "insufficient_evidence",
    "promising_preliminary",
    "mixed_or_inconclusive",
    "no_benefit_found",
    "not_studied_for_this_condition",
}

# Dose, frequency and duration.  "4mmol/L" on the hypoglycaemia diet page is
# a blood-sugar threshold, not a dose, so mmol is only rejected when it is
# not a "/L" ratio.
FORBIDDEN = [
    (r"\b\d+\s?(?:mg|mcg|ml|puffs?|tablets?|pills?|capsules?)\b", "dose unit"),
    (r"\b\d+\s?mmol\b(?!/)", "dose unit"),
    # "more than once a week" is an NHS escalation criterion for migraine
    # attacks, not a dosing frequency, so a preceding "than " is allowed.
    (r"(?<!than )\b(?:once|twice|three times|four times)\s+(?:a|per)\s+"
     r"(?:day|night|week)\b", "frequency"),
    (r"\bevery\s+\d+\s?(?:minutes|hours|days)\b", "interval"),
    (r"\bfor (?:at least )?\d+ (?:days?|weeks?|months?|years?)\b",
     "duration"),
    (r"\bat least\s+\d+ (?:days?|weeks?|months?)\b", "duration"),
    (r"\bkeep taking\b", "course instruction"),
    (r"\bfinish (?:all|the|your)\b", "course instruction"),
    (r"\btake (?:one|two|three) (?:tablet|pill|capsule|dose)\b",
     "dose instruction"),
    (r"\bcourse of antibiotics\b", "course instruction"),
]
# A negative warning ("do not stop taking ... without speaking to a doctor")
# is allowed; a positive direction is not.
FORBIDDEN_PHRASES = ["start taking it", "continue taking", "keep taking it"]


def norm(text: Any) -> str:
    """NFKC + whitespace collapse -- the same rule the build step uses."""
    value = unicodedata.normalize("NFKC", str(text))
    value = value.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", value).strip()


def load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def string_values(obj: Any):
    """Every string in a parsed JSON structure.

    The extracts are written with ``ensure_ascii=True``, so reading the raw
    file as text would compare against ``\\u2019`` escape sequences rather
    than the characters they stand for.  Parsing first makes the comparison
    honest.
    """
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for value in obj.values():
            yield from string_values(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from string_values(value)


def main() -> int:
    errors: List[str] = []
    guidance = load(REFERENCE_DIR / "guidance.json")
    extract_files = {
        "precautions": "source_extracts.json",
        "lifestyle": "source_extracts.json",
        "diet": "source_extracts_diet.json",
        "medications": "source_extracts_medicines.json",
        "ayurvedic": "source_extracts_herbs.json",
    }
    extracts = {
        key: {norm(s) for s in string_values(load(REFERENCE_DIR / name))}
        for key, name in extract_files.items()
    }

    meta = guidance.get("_meta") or {}
    if not meta.get("methodology"):
        errors.append("_meta.methodology missing (no documented method)")
    if not meta.get("authored_fields"):
        errors.append("_meta.authored_fields missing (authored text "
                      "undocumented)")

    conditions = [k for k in guidance if k != "_meta"]
    if len(conditions) != 25:
        errors.append(f"expected 25 conditions, found {len(conditions)}")

    quotes = 0
    checked_sections = {key: 0 for key in SECTIONS}

    for condition in sorted(conditions):
        record = guidance[condition]
        for key in SECTIONS:
            section = record.get(key)
            if not isinstance(section, dict):
                errors.append(f"{condition}.{key}: missing or not an object")
                continue
            missing = {"available", "items", "source", "note"} - set(section)
            if missing:
                errors.append(f"{condition}.{key}: missing keys {missing}")
                continue

            if not section["available"]:
                if section["items"]:
                    errors.append(f"{condition}.{key}: unavailable but has "
                                  f"{len(section['items'])} items")
                if section["source"]:
                    errors.append(f"{condition}.{key}: unavailable but "
                                  "carries a source")
                if not section["note"]:
                    errors.append(f"{condition}.{key}: unavailable without "
                                  "a note")
                continue

            checked_sections[key] += 1
            source = section["source"] or {}
            if section["items"]:
                if not source.get("url", "").startswith("https://"):
                    errors.append(f"{condition}.{key}: items with no source "
                                  "URL")
                if not source.get("name") or not source.get("license") \
                        or not source.get("attribution"):
                    errors.append(f"{condition}.{key}: incomplete source "
                                  "(name/licence/attribution)")
                if key == "ayurvedic":
                    if "nccih.nih.gov" not in source.get("url", ""):
                        errors.append(f"{condition}.{key}: not an NCCIH URL")
                    if "public domain" not in source.get("license", "").lower():
                        errors.append(f"{condition}.{key}: NCCIH licence not "
                                      "stated as public domain")
                elif "Open Government Licence" not in source.get("license", ""):
                    errors.append(f"{condition}.{key}: NHS licence missing")
            elif not section["note"]:
                errors.append(f"{condition}.{key}: empty but no note")

            # ---- content of the items
            for item in section["items"]:
                if isinstance(item, dict):
                    texts = [v for k2, v in item.items()
                             if (k2 == "text" or k2.endswith("_verbatim"))
                             and v]
                else:
                    texts = [item]
                for text in texts:
                    quotes += 1
                    if norm(text) not in extracts[key]:
                        errors.append(f"{condition}.{key}: not verbatim in "
                                      f"extract -> {str(text)[:90]!r}")
                if key == "ayurvedic":
                    if item.get("evidence_class") not in EVIDENCE_CLASSES:
                        errors.append(f"{condition}.ayurvedic: bad "
                                      f"evidence_class "
                                      f"{item.get('evidence_class')!r}")
                    if not str(item.get("source_url", "")).startswith(
                            "https://www.nccih.nih.gov/"):
                        errors.append(f"{condition}.ayurvedic: item without "
                                      "its own NCCIH source_url")
                if key == "medications":
                    if not str(item.get("name", "")).strip():
                        errors.append(f"{condition}.medications: item "
                                      "without a name")
                    if not (str(item.get("purpose_verbatim", "")).strip()
                            or str(item.get("warnings_verbatim", "")).strip()):
                        errors.append(f"{condition}.medications: item with "
                                      "neither purpose nor warning")

            # ---- the medicine section must disclaim prescribing
            if key == "medications":
                disclaimer = str(section.get("never_a_prescription") or "")
                if "not a recommendation" not in disclaimer:
                    errors.append(f"{condition}.medications: missing "
                                  "'not a recommendation' statement")

    # ---- no dose or course language anywhere in the served file
    blob = json.dumps(
        {k: v for k, v in guidance.items() if k != "_meta"}).lower()
    for pattern, label in FORBIDDEN:
        if re.search(pattern, blob):
            errors.append(f"forbidden {label}: {pattern}")
    for phrase in FORBIDDEN_PHRASES:
        if phrase in blob:
            errors.append(f"forbidden phrase: {phrase!r}")

    # ---- retired unattributed files must not have crept back in
    for retired in ("diets.csv", "ayurvedic.csv", "medications.csv"):
        if retired in blob:
            errors.append(f"retired file {retired} referenced in guidance")

    print(f"conditions={len(conditions)} quotes_checked={quotes} "
          f"sections_with_items="
          f"{ {k: v for k, v in checked_sections.items()} }")
    if errors:
        print(f"\nFAILED with {len(errors)} problem(s):")
        for err in errors:
            print("  - " + err)
        return 1
    print("guidance.json: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
