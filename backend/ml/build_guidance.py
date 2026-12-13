"""Build ``datasets/reference/guidance.json`` from verbatim source extracts.

Why this exists
---------------

The care-guidance block on the result page used to be built from generic
wording plus two always-empty keys (``diet``, ``ayurvedic``).  This script
assembles the five condition-specific sections the page now shows --
**precautions, diet, ayurvedic herbs, medicines, lifestyle** -- from text
that can be checked line by line against a page a reader can open.

Inputs
------

``datasets/reference/source_extracts.json``
    NHS.uk "see a doctor if" and self-care wording (Open Government Licence
    v3.0).  Same extract ``build_reference.py`` reads for the cards.

``datasets/reference/source_extracts_diet.json``
    NHS.uk condition-specific dietary wording (Open Government Licence
    v3.0).  No quantities, portion sizes or numeric targets were recorded.

``datasets/reference/source_extracts_medicines.json``
    NHS.uk treatment pages: medicine names/classes, what the source says
    they are for, and warnings, contraindications and interactions.  By
    documented rule it contains no dose, frequency, duration and no
    instruction to start, continue, finish or adjust a medicine.

``datasets/reference/source_extracts_herbs.json``
    NCCIH herb fact sheets (public domain): herb name, traditional/studied
    purpose, evidence classification, risks, contraindications and
    interactions, with a page-by-page link rule (a fact sheet may only be
    attached to a condition the page itself discusses).

Output
------

``datasets/reference/guidance.json``
    One record per condition, each section shaped as::

        {"available": bool, "items": [...], "source": {...}, "note": str|null}

    ``available: false`` is the honest empty state: no open-licensed source
    covering that condition was found, and ``note`` says so.  ``available:
    true`` with empty ``items`` means the source *was* consulted and names
    nothing -- a different claim, so it carries its own note.

Every item is a verbatim quote (whitespace normalised only).  The only
authored strings are coverage notes and are listed in
``_meta.authored_fields``; see ``datasets/reference/SOURCES.md``.

Run from the project root::

    python -m backend.ml.build_guidance
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DIR = ROOT / "datasets" / "reference"
EXTRACT_MAIN = REFERENCE_DIR / "source_extracts.json"
EXTRACT_DIET = REFERENCE_DIR / "source_extracts_diet.json"
EXTRACT_MEDICINES = REFERENCE_DIR / "source_extracts_medicines.json"
EXTRACT_HERBS = REFERENCE_DIR / "source_extracts_herbs.json"
LABELS_PATH = ROOT / "models" / "class_labels.json"
OUTPUT_PATH = REFERENCE_DIR / "guidance.json"

# A result page is scanned, not studied.  Caps keep each section a readable
# length; what is cut stays available at the recorded source_url.
PRECAUTIONS_MAX = 6
LIFESTYLE_MAX = 5
DIET_MAX = 6
HERBS_MAX = 6
MEDICINES_MAX = 6

NHS_NAME = "NHS"
NHS_LICENSE = "Open Government Licence v3.0"
NHS_ATTRIBUTION = ("NHS website, quoted verbatim under the Open Government "
                   "Licence v3.0")


def _iso_date(raw: Any) -> str:
    """'19 January 2026' -> '2026-01-19'; anything else passes through."""
    text = str(raw or "").strip()
    if not text:
        return ""
    for fmt in ("%d %B %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return text


def _clean(items: Optional[List[str]], cap: int) -> List[str]:
    """Drop empties, collapse whitespace, de-duplicate, keep source order."""
    seen = set()
    out: List[str] = []
    for item in items or []:
        text = " ".join(str(item).split()).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= cap:
            break
    return out


# The medicine and herb extracts exclude instructions to start, continue,
# finish or adjust a product, and any fixed treatment duration.  The same
# rule is applied to the general self-care and escalation wording here, so a
# lifestyle bullet never turns into a course-of-treatment instruction.
COURSE_RULE = re.compile(
    r"\b(?:start|continue|keep|finish|stop) taking\b"
    r"|\bfor (?:at least )?\d+ (?:days?|weeks?|months?|years?)\b"
    r"|\b(?:until|before) (?:a |the )?(?:few )?(?:days?|weeks?|months?)\b",
    re.IGNORECASE,
)


def _nhs_source(entry: Dict[str, Any], section: str,
                file: str = "") -> Dict[str, str]:
    return {
        "name": NHS_NAME,
        "url": str(entry.get("url") or ""),
        "section": section or str(entry.get("section") or ""),
        "license": str(entry.get("source_license")
                        or entry.get("license") or NHS_LICENSE),
        "attribution": str(entry.get("source_attribution")
                           or entry.get("attribution") or NHS_ATTRIBUTION),
        "reviewed": _iso_date(entry.get("page_last_reviewed")),
        "file": file,
    }


def _unavailable(reason: str) -> Dict[str, Any]:
    return {"available": False, "items": [], "source": {}, "note": reason}


def _no_source_reason(section: str) -> str:
    return (f"No sourced {section} information is available for this "
            "condition: no open-licensed source page covering it was found.")


def _empty_but_sourced(note: str, source: Dict[str, str]) -> Dict[str, Any]:
    return {"available": True, "items": [], "source": source, "note": note}


def build() -> Path:
    main = json.loads(EXTRACT_MAIN.read_text(encoding="utf-8"))
    diet = json.loads(EXTRACT_DIET.read_text(encoding="utf-8"))
    medicines = json.loads(EXTRACT_MEDICINES.read_text(encoding="utf-8"))
    herbs = json.loads(EXTRACT_HERBS.read_text(encoding="utf-8"))
    labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    known = sorted(labels if isinstance(labels, list) else labels.values())

    out: Dict[str, Any] = {
        "_meta": {
            "built_on": datetime.now().date().isoformat(),
            "builder": "backend/ml/build_guidance.py",
            "sections": ["precautions", "diet", "ayurvedic", "medications",
                         "lifestyle"],
            "inputs": {
                "precautions/lifestyle": (
                    "datasets/reference/source_extracts.json (NHS.uk, "
                    f"Open Government Licence v3.0, fetched "
                    f"{main.get('_meta', {}).get('fetched_on', '?')})"),
                "diet": (
                    "datasets/reference/source_extracts_diet.json (NHS.uk, "
                    f"Open Government Licence v3.0, fetched "
                    f"{diet.get('_meta', {}).get('fetched_on', '?')})"),
                "medicines": (
                    "datasets/reference/source_extracts_medicines.json "
                    f"(NHS.uk, Open Government Licence v3.0, fetched "
                    f"{medicines.get('_meta', {}).get('fetched_on', '?')})"),
                "ayurvedic": (
                    "datasets/reference/source_extracts_herbs.json (NCCIH, "
                    f"public domain, fetched "
                    f"{herbs.get('_meta', {}).get('fetched_on', '?')})"),
            },
            "methodology": (
                "Each item is quoted verbatim from the page named in its "
                "section's source.url (whitespace normalised only); quotes "
                "were checked mechanically against the fetched page text "
                "before this file was built. Nothing is paraphrased, "
                "combined across sources or invented. The medicines and "
                "herb extracts additionally exclude any dose, frequency, "
                "treatment duration and any instruction to start, continue, "
                "finish or adjust a product; the same course-of-treatment "
                "rule is applied to the precautions and lifestyle wording "
                "(counted in _meta.course_rule_items_dropped). "
                "'evidence_class' on an herb is "
                "a controlled label describing what the source says about "
                "the evidence, not an endorsement."),
            "authored_fields": [
                "_meta",
                "section 'note' text when it explains coverage (an "
                "unavailable reason or a source-has-none line)",
                "authored_note carried over from the source extracts on "
                "'not_found' records",
            ],
            "sections_unavailable_are_honest": (
                "available=false means no open-licensed source covering "
                "that condition was found; available=true with empty items "
                "means the source was consulted and named nothing."),
        },
    }

    stats = {key: {"available": 0, "unavailable": 0, "empty": 0}
             for key in ("precautions", "diet", "ayurvedic", "medications",
                         "lifestyle")}
    dropped = 0

    def tally(key: str, section: Dict[str, Any]) -> None:
        if not section["available"]:
            stats[key]["unavailable"] += 1
        elif not section["items"]:
            stats[key]["empty"] += 1
        else:
            stats[key]["available"] += 1

    for condition in known:
        rec: Dict[str, Any] = {}

        # ------------------------------------------------------- precautions
        entry = main.get(condition) or {}
        main_file = "datasets/reference/source_extracts.json"
        if entry.get("status") == "ok":
            source = _nhs_source(
                entry, str(entry.get("definition_url_section") or ""),
                main_file)
            raw_pre = (list(entry.get("see_a_doctor_verbatim") or [])
                       + list(entry.get("urgent_verbatim") or []))
            kept_pre = [i for i in raw_pre
                        if not COURSE_RULE.search(str(i))]
            dropped += len(raw_pre) - len(kept_pre)
            items = _clean(kept_pre, PRECAUTIONS_MAX)
            if items:
                section = {"available": True, "items": items,
                           "source": source, "note": None}
            else:
                section = _empty_but_sourced(
                    "The source page for this condition does not list any "
                    "escalation wording.", source)
        else:
            section = _unavailable(_no_source_reason("precaution"))
        rec["precautions"] = section
        tally("precautions", section)

        # ---------------------------------------------------------- lifestyle
        if entry.get("status") == "ok":
            source = _nhs_source(
                entry, str(entry.get("definition_url_section") or ""),
                main_file)
            raw_life = list(entry.get("self_care_verbatim") or [])
            kept_life = [i for i in raw_life
                         if not COURSE_RULE.search(str(i))]
            dropped += len(raw_life) - len(kept_life)
            items = _clean(kept_life, LIFESTYLE_MAX)
            if items:
                section = {"available": True, "items": items,
                           "source": source, "note": None}
            else:
                section = _empty_but_sourced(
                    "The source page for this condition does not list any "
                    "self-care wording.", source)
        else:
            section = _unavailable(_no_source_reason("lifestyle"))
        rec["lifestyle"] = section
        tally("lifestyle", section)

        # -------------------------------------------------------------- diet
        drec = diet.get(condition) or {}
        if drec.get("status") == "ok":
            source = _nhs_source(
                drec, str(drec.get("section") or ""),
                "datasets/reference/source_extracts_diet.json")
            items: List[Dict[str, str]] = []
            for text in _clean(drec.get("guidance"), DIET_MAX):
                items.append({"kind": "advice", "text": text})
            for text in _clean(drec.get("recommended"), DIET_MAX):
                items.append({"kind": "include", "text": text})
            for text in _clean(drec.get("limit"), DIET_MAX):
                items.append({"kind": "limit", "text": text})
            if items:
                section = {"available": True, "items": items,
                           "source": source, "note": None}
            else:
                section = _empty_but_sourced(
                    "The source page for this condition lists no dietary "
                    "guidance.", source)
        else:
            section = _unavailable(_no_source_reason("dietary"))
        rec["diet"] = section
        tally("diet", section)

        # ------------------------------------------------------------ herbs
        hrec = herbs.get(condition) or {}
        if hrec.get("status") == "ok":
            raw = hrec.get("herbs") or []
            items = [dict(h) for h in raw[:HERBS_MAX]]
            source = {
                "name": "NCCIH",
                "url": "https://www.nccih.nih.gov",
                "section": "NCCIH herb fact sheets (one source_url per item)",
                "license": herbs["_meta"].get("source_license", ""),
                "attribution": herbs["_meta"].get("source_attribution", ""),
                "reviewed": "",
                "fetched": herbs["_meta"].get("fetched_on", ""),
                "file": "datasets/reference/source_extracts_herbs.json",
            }
            section = {
                "available": True,
                "items": items,
                "source": source,
                "note": (hrec.get("note_verbatim") or None),
                "authored_note": (hrec.get("authored_note") or None),
                "warnings": list(hrec.get("warnings_verbatim") or []),
                "global_warnings": list(
                    herbs["_meta"].get("global_warnings_verbatim") or []),
                "consult_note": herbs["_meta"].get("consult_note_verbatim"),
                "evidence_class_vocabulary": [
                    "traditional_use_only", "insufficient_evidence",
                    "promising_preliminary", "mixed_or_inconclusive",
                    "no_benefit_found", "not_studied_for_this_condition",
                ],
            }
            if not items:
                section["available"] = True
                section["note"] = section["note"] or (
                    "The source pages for this condition list no herbs.")
        else:
            section = _unavailable(
                hrec.get("authored_note") or _no_source_reason("herb"))
            section["global_warnings"] = list(
                herbs["_meta"].get("global_warnings_verbatim") or [])
            section["consult_note"] = herbs["_meta"].get(
                "consult_note_verbatim")
        rec["ayurvedic"] = section
        tally("ayurvedic", section)

        # -------------------------------------------------------- medicines
        mrec = medicines.get(condition) or {}
        if mrec.get("status") == "ok":
            source = _nhs_source(mrec, str(mrec.get("section") or ""))
            source["file"] = "datasets/reference/source_extracts_medicines.json"
            items = [dict(m) for m in (mrec.get("medicines") or [])
                     [:MEDICINES_MAX]]
            warnings = list(mrec.get("warnings_verbatim") or [])
            note = mrec.get("note_verbatim") or None
            if items or warnings:
                section = {"available": True, "items": items,
                           "source": source, "note": note,
                           "warnings": warnings}
            else:
                # The page was consulted and names no medicine for this
                # condition.  That is a finding, not a gap.
                section = _empty_but_sourced(
                    note or "The source page for this condition does not "
                            "name any medicines.", source)
                section["warnings"] = []
        else:
            section = _unavailable(
                mrec.get("authored_note") or _no_source_reason("medicine"))
            section["warnings"] = []
        section["never_a_prescription"] = (
            "This section reports what the source page says about medicines "
            "for this condition. It is not a recommendation, contains no "
            "doses, and does not tell you to start, stop or change any "
            "medicine. Medication decisions belong with a clinician who "
            "knows your history."
        )
        rec["medications"] = section
        tally("medications", section)

        out[condition] = rec

    out["_meta"]["coverage"] = stats
    out["_meta"]["conditions"] = len(known)
    out["_meta"]["course_rule_items_dropped"] = dropped

    REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(out, indent=1, ensure_ascii=True) + "\n",
        encoding="utf-8")

    print(f"wrote {OUTPUT_PATH.relative_to(ROOT).as_posix()} "
          f"({len(known)} conditions)")
    for key, counts in stats.items():
        print(f"  {key:<13} available={counts['available']:>2} "
              f"source-names-none={counts['empty']:>2} "
              f"unavailable={counts['unavailable']:>2}")
    return OUTPUT_PATH


if __name__ == "__main__":
    build()
