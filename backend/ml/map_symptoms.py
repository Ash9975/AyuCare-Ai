"""Measure how much of each external symptom vocabulary the 132-key
feature space cannot express.

The product's API contract is the 132 symptom keys from ``Training.csv``.
Any external source symptom with no key is **silently lost** when its data
is mapped into the model's feature space.  This script makes that loss
measurable instead of assumed: every source symptom is classified as

  ``mapped``      a 132 key captures it
  ``ambiguous``   more than one key could carry it, so the mapping is not
                  determined by the data (e.g. a generic "fever" against
                  both ``mild_fever`` and ``high_fever``)
  ``unmapped``    no key expresses it at all (wheezing, hoarseness,
                  vaginal discharge, sleep apnoea ...)

Mappings are decided by an explicit table so a reviewer can re-check each
one; nothing is inferred silently, and no source symptom is dropped without
being counted here.

Run from the project root::

    python -m backend.ml.map_symptoms
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from backend.ml.dataset import ROOT

DDX_DIR = ROOT / "datasets" / "external" / "ddxplus"
OUT = ROOT / "reports" / "unmapped_symptoms.json"
OUT_MD = ROOT / "reports" / "unmapped_symptoms.md"

FEATURES = [c for c in pd.read_csv(ROOT / "Training.csv", nrows=0).columns
            if c != "prognosis"]

# Explicit DDXPlus evidence-code -> 132-key bridges.
# Only codes whose English question clearly denotes the key(s) are listed.
# A code absent from these tables is NOT assumed unmapped -- it falls
# through to the token matcher below and is reported either way.
DDXPLUS_EXPLICIT: Dict[str, List[str]] = {
    "E_91": ["high_fever", "mild_fever"],   # generic "fever": ambiguous
    "E_51": ["diarrhoea"],                  # "diarrhea or increase in stool"
    "E_66": ["breathlessness"],
    "E_64": ["breathlessness"],
    "E_128": ["breathlessness"],
    "E_76": ["dizziness"],
    "E_82": ["dizziness"],
    "E_16": ["anxiety"],
    "E_39": ["altered_sensorium"],
    "E_63": ["slurred_speech"],
    "E_97": ["throat_irritation"],
    "E_169": ["throat_irritation"],
    "E_192": ["stiff_neck"],
    "E_193": ["stiff_neck"],
    "E_206": ["ulcers_on_tongue"],
    "E_210": ["stomach_bleeding"],
    "E_140": ["stomach_bleeding"],          # black/tarry stools
    "E_52": ["blurred_and_distorted_vision"],
    "E_84": ["weakness_in_limbs"],
    "E_145": ["abnormal_menstruation"],
    "E_103": ["loss_of_smell"],
    "E_148": ["nausea", "vomiting"],
    "E_32": ["loss_of_appetite"],
    "E_129": ["skin_rash"],
    "E_130": ["skin_rash"],
    "E_131": ["skin_peeling"],
    "E_132": ["skin_rash"],
    "E_134": ["skin_rash"],
    "E_179": ["bloody_stool"],
    "E_50": ["sweating"],
    "E_94": ["chills", "shivering"],
    "E_9": ["swelled_lymph_nodes"],
    "E_151": ["swelling_joints"],
    "E_152": ["swelling_joints"],
    "E_175": ["fatigue", "malaise"],
    "E_161": ["loss_of_appetite"],
    "E_162": ["weight_loss"],
    "E_174": ["weight_loss"],
    "E_96": ["weight_gain"],
    "E_178": ["bruising"],
    "E_188": ["dark_urine"],
    "E_112": ["cough"],
    "E_181": ["runny_nose", "congestion"],
    "E_74": ["redness_of_eyes"],
    "E_170": ["itching"],
    "E_136": ["itching"],
    "E_155": ["palpitations"],
    "E_156": ["weakness_of_one_body_side"],
    "E_164": ["palpitations"],
    "E_45": ["blood_in_sputum"],
    "E_77": ["phlegm", "mucoid_sputum"],
    "E_201": ["cough"],
    "E_202": ["cough"],
    "E_203": ["cough"],
    "E_211": ["vomiting"],
    "E_166": ["vomiting"],
    "E_144": ["muscle_pain"],
    "E_83": ["muscle_weakness"],
    "E_90": ["muscle_weakness"],
    "E_176": ["weakness_in_limbs"],
    "E_14": ["chest_pain"],
    "E_220": ["chest_pain"],
    "E_88": ["fatigue"],
    "E_89": ["fatigue"],
    "E_67": ["breathlessness"],
    "E_75": ["breathlessness"],
    "E_127": ["watering_from_eyes"],
    "E_30": ["distention_of_abdomen"],
    "E_173": ["acidity"],
}

# Codes whose source term is *broader* than any single key.  Choosing one
# key would invent a distinction the source does not make, so these are
# recorded as ambiguous rather than mapped.
DDXPLUS_AMBIGUOUS: Dict[str, List[str]] = {
    "E_91": ["mild_fever", "high_fever"],   # plain "fever", no severity
}

# Words that make a code a *description of* a symptom rather than the
# symptom itself; these never map.
NON_SYMPTOM_QUESTIONS = (
    "how intense", "how precisely", "how fast", "characterize your pain",
    "does the pain radiate", "where is the", "what color", "is the lesion",
    "larger than", "more prominent at night", "worse when lying",
    "after eating", "increased with physical exertion",
    "progressively less", "over the last 2 weeks",
    # Pain *characterisation* questions: they ask about an existing pain,
    # they do not name a distinct symptom, so any *_pain key matched here
    # would be an arbitrary choice.
    "pain somewhere", "pain that is increased with movement",
    "pain that improves when", "pain or weakness in your jaw",
    "difficulty or an inability to open your mouth",
    "associated with violent and sustained muscle contractions",
)


def token_keys() -> Dict[str, set]:
    out = {}
    for f in FEATURES:
        out[f] = set(re.findall(r"[a-z]+", f.replace("_", " ").lower()))
    return out


def classify(code: str, question: str, keys: Dict[str, set]
             ) -> tuple[str, Optional[str], List[str]]:
    """Return (status, matched_key, all_candidates)."""
    q = question.lower().strip()
    if any(p in q for p in NON_SYMPTOM_QUESTIONS):
        return "non_symptom_question", None, []

    if code in DDXPLUS_AMBIGUOUS:
        cands = [c for c in DDXPLUS_AMBIGUOUS[code] if c in FEATURES]
        return ("ambiguous", None, cands) if cands else ("unmapped", None, [])

    if code in DDXPLUS_EXPLICIT:
        # A compound question ("chills or shivers") legitimately denotes
        # several keys, so a multi-key entry maps to all of them rather
        # than being called ambiguous.
        cands = [c for c in DDXPLUS_EXPLICIT[code] if c in FEATURES]
        if not cands:
            return "unmapped", None, []
        return "mapped", cands[0], cands

    # fall through to token overlap
    qtok = set(re.findall(r"[a-z]+", q))
    qtok -= {"do", "you", "have", "has", "had", "does", "did", "the", "a",
             "an", "of", "in", "on", "or", "and", "is", "are", "was", "were",
             "your", "any", "this", "that", "it", "with", "not", "no",
             "recently", "ever", "still", "feeling", "feel", "get", "got"}
    hits = []
    for f, kt in keys.items():
        shared = {t for t in kt if len(t) > 3 and t in qtok}
        if shared and len(shared) >= max(1, len(kt) - 1):
            hits.append(f)
    if len(hits) == 1:
        return "mapped", hits[0], hits
    if len(hits) > 1:
        return "ambiguous", None, hits
    return "unmapped", None, []


def hpo_section(keys: Dict[str, set]) -> dict:
    """Map HPO phenotype annotations for the corroborated conditions.

    ``phenotype.hpoa`` carries HP identifiers but no term names, so
    ``hp.obo`` is read to resolve them.  Only the concepts that S4 matched
    to one of our labels are queried -- HPO is used here to *measure*
    coverage of the feature space, never to generate training rows.
    """
    obo = ROOT / "datasets" / "external" / "hpo" / "hp.obo"
    hpoa = ROOT / "datasets" / "external" / "hpo" / "phenotype.hpoa"
    corr_path = ROOT / "reports" / "condition_corroboration.json"
    if not (obo.exists() and hpoa.exists() and corr_path.exists()):
        return {"status": "not performed",
                "reason": "hp.obo or phenotype.hpoa not present"}

    # HP id -> term name
    names: Dict[str, str] = {}
    cur_id = None
    with open(obo, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line == "[Term]":
                cur_id = None
            elif line.startswith("id: HP:"):
                cur_id = line[4:].strip()
            elif line.startswith("name: ") and cur_id:
                names[cur_id] = line[6:].strip()

    # concepts S4 matched, with their label
    corr = json.loads(corr_path.read_text(encoding="utf-8"))
    wanted: Dict[str, str] = {}
    for r in corr["per_condition"]:
        m = r["hpo"].get("match")
        if r["hpo"].get("status") in ("exact", "variant") and m:
            wanted.setdefault(m, r["label"])

    # disease_name -> phenotype ids
    ann: Dict[str, List[str]] = {}
    with open(hpoa, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("#") or line.startswith("database_id"):
                continue
            p = line.rstrip("\n").split("\t")
            if len(p) > 4 and p[1] in wanted and p[3]:
                ann.setdefault(p[1], []).append(p[3])

    per_condition, rows = [], []
    n_mapped = n_unmapped = n_total = 0
    for concept, label in sorted(wanted.items()):
        ids = sorted(set(ann.get(concept, [])))
        c_mapped, c_unmapped = [], []
        for hid in ids:
            nm = names.get(hid)
            if not nm:
                continue
            n_total += 1

            if hid in HPO_EXPLICIT:
                cands = [c for c in HPO_EXPLICIT[hid] if c in keys]
                if cands:
                    c_mapped.append({"hpo_id": hid, "name": nm,
                                     "key": cands[0], "via": "synonym"})
                    n_mapped += 1
                    continue
            if hid in HPO_AMBIGUOUS:
                cands = [c for c in HPO_AMBIGUOUS[hid] if c in keys]
                c_unmapped.append({"hpo_id": hid, "name": nm,
                                   "reason": "ambiguous",
                                   "candidates": cands})
                n_unmapped += 1
                continue

            cands = [f for f in keys
                     if _overlap(nm, f, keys[f]) >= 0.6]
            if len(cands) == 1:
                c_mapped.append({"hpo_id": hid, "name": nm,
                                 "key": cands[0], "via": "literal"})
                n_mapped += 1
            elif len(cands) > 1:
                c_unmapped.append({"hpo_id": hid, "name": nm,
                                   "reason": "ambiguous",
                                   "candidates": cands})
                n_unmapped += 1
            else:
                c_unmapped.append({"hpo_id": hid, "name": nm,
                                   "reason": "no key expresses this term"})
                n_unmapped += 1
                rows.append({"hpo_id": hid, "name": nm, "condition": label,
                             "reason": "no key expresses this term"})
        per_condition.append({
            "condition": label, "hpo_concept": concept,
            "n_phenotypes": len(ids), "n_mapped": len(c_mapped),
            "n_unmapped": len(c_unmapped),
            "mapped": c_mapped, "unmapped": c_unmapped,
        })

    n_syn = sum(1 for c in per_condition for m in c["mapped"]
                if m.get("via") == "synonym")
    n_lit = sum(1 for c in per_condition for m in c["mapped"]
                if m.get("via") == "literal")
    return {
        "status": "performed",
        "hpo_version": _hpo_version(hpoa),
        "conditions": per_condition,
        "tally": {"phenotypes_total": n_total, "mapped": n_mapped,
                  "mapped_literal": n_lit, "mapped_via_synonym": n_syn,
                  "unmapped": n_unmapped},
        "coverage_pct": round(100.0 * n_mapped / n_total, 1) if n_total else 0.0,
        "unmapped_terms": rows,
        "note": "HPO phenotype terms are used only to measure how much of "
                "HPO's curated evidence the 132-key space can express. No "
                "HPO row becomes a training example.",
    }


# Explicit HPO term -> 132-key bridges.
#
# Literal token matching cannot reach these because HPO uses clinical
# terminology ("Pruritus") while the feature space uses consumer wording
# ("itching").  Every entry below is a standard equivalence, listed so a
# reviewer can reject any of them individually.  Terms with no genuine
# equivalent (laboratory findings, inheritance modes, complications) are
# deliberately left out and are reported as unmapped.
HPO_EXPLICIT: Dict[str, List[str]] = {
    "HP:0000989": ["itching"],                  # Pruritus
    "HP:0003326": ["muscle_pain"],               # Myalgia
    "HP:0002829": ["joint_pain"],                # Arthralgia
    "HP:0002014": ["diarrhoea"],                 # Diarrhea (spelling)
    "HP:0000967": ["red_spots_over_body"],       # Petechiae
    "HP:0002020": ["acidity"],                   # Gastroesophageal reflux
    "HP:0002239": ["stomach_bleeding"],          # Gastrointestinal hemorrhage
    "HP:0002098": ["breathlessness"],            # Respiratory distress
    "HP:0002141": ["loss_of_balance"],           # Gait imbalance
    "HP:0001251": ["unsteadiness"],              # Ataxia
    "HP:0004372": ["altered_sensorium"],         # Reduced consciousness
    "HP:0002904": ["yellowing_of_eyes"],         # Hyperbilirubinemia
    "HP:0001541": ["distention_of_abdomen"],     # Ascites
    "HP:0011675": ["palpitations"],              # Arrhythmia
    "HP:0012733": ["skin_rash"],                 # Macule
    "HP:0001803": ["small_dents_in_nails"],      # Nail pits
    "HP:0003765": ["silver_like_dusting"],       # Psoriasiform dermatitis
    "HP:0008480": ["neck_pain"],                 # Cervical spondylosis
    "HP:0002619": ["prominent_veins_on_calf"],   # Varicose veins
}

# Terms whose source wording is broader than any single key.  Choosing one
# would invent a distinction the source does not make.
HPO_AMBIGUOUS: Dict[str, List[str]] = {
    "HP:0001945": ["mild_fever", "high_fever"],  # Fever, no severity
}


def _hpo_version(path: Path) -> Optional[str]:
    with open(path, encoding="utf-8", errors="replace") as fh:
        for _ in range(40):
            line = fh.readline()
            if not line:
                break
            if line.startswith("!version:"):
                return line.split(":", 1)[1].strip()
    return None


def _overlap(term: str, key: str, key_tokens: set) -> float:
    tt = set(re.findall(r"[a-z]+", term.lower()))
    tt = {t for t in tt if len(t) > 3}
    if not tt:
        return 0.0
    shared = tt & key_tokens
    return len(shared) / len(key_tokens) if key_tokens else 0.0


def main() -> dict:
    ev = json.loads((DDX_DIR / "release_evidences.json")
                    .read_text(encoding="utf-8"))
    co = json.loads((DDX_DIR / "release_conditions.json")
                    .read_text(encoding="utf-8"))

    used = set()
    for c in co.values():
        used |= set(c.get("symptoms", {}))

    keys = token_keys()
    rows = []
    for code in sorted(used):
        e = ev.get(code) or {}
        q = (e.get("question_en") or "").strip()
        status, matched, cands = classify(code, q, keys)
        rows.append({
            "code": code,
            "question": q,
            "status": status,
            "mapped_key": matched,
            "candidates": cands,
            "data_type": e.get("data_type"),
        })

    tally: Dict[str, int] = {}
    for r in rows:
        tally[r["status"]] = tally.get(r["status"], 0) + 1

    unmapped = [r for r in rows if r["status"] == "unmapped"]
    ambiguous = [r for r in rows if r["status"] == "ambiguous"]
    n_symptoms = len(rows)

    payload = {
        "generated_by": "backend/ml/map_symptoms.py",
        "feature_space": {
            "n_keys": len(FEATURES),
            "keys": FEATURES,
            "contract": (
                "The 132 keys are the API/frontend contract and are kept "
                "byte-identical. Source symptoms with no key are recorded "
                "here rather than dropped silently."
            ),
        },
        "ddxplus": {
            "source": "DDXPlus (CC BY 4.0), DOI 10.6084/m9.figshare.22687585.v2",
            "n_symptom_questions": n_symptoms,
            "tally": tally,
            "coverage_pct": round(
                100.0 * (tally.get("mapped", 0)) / n_symptoms, 1)
            if n_symptoms else 0.0,
            "unmapped": unmapped,
            "ambiguous": ambiguous,
            "rows": rows,
        },
        "hpo": hpo_section(keys),
        "interpretation": (
            "'unmapped' means the 132-key vocabulary has no concept for "
            "that source symptom. It is a limitation of the feature "
            "space, not a defect in the source."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "# Unmapped symptoms — what the 132-key feature space cannot express",
        "",
        f"*Generated by `backend/ml/map_symptoms.py`.*",
        "",
        "The 132 symptom keys are the API/frontend contract and are kept "
        "byte-identical. This report records every source symptom that the "
        "contract cannot carry, so the loss is measured rather than hidden.",
        "",
        "## DDXPlus symptom questions",
        "",
        f"| Measure | Value |",
        f"|---|---:|",
        f"| Symptom questions used | {n_symptoms} |",
        f"| Mapped to a key | {tally.get('mapped', 0)} |",
        f"| Ambiguous (several keys fit) | {tally.get('ambiguous', 0)} |"
        if tally.get("ambiguous") else
        f"| Ambiguous (several keys fit) | 0 |",
        f"| Non-symptom questions (descriptions, not symptoms) | "
        f"{tally.get('non_symptom_question', 0)} |",
        f"| **Unmapped — no key exists** | **{len(unmapped)}** |",
        "",
        f"Coverage: **{payload['ddxplus']['coverage_pct']}%** of symptom "
        f"questions map to a key.",
        "",
        "### Unmapped symptoms",
        "",
        "| Code | Question |",
        "|---|---|",
    ]
    for r in unmapped:
        lines.append(f"| `{r['code']}` | {r['question']} |")
    lines += ["", "### Ambiguous mappings", ""]
    if ambiguous:
        lines += ["| Code | Question | Candidate keys |", "|---|---|---|"]
        for r in ambiguous:
            lines.append(
                f"| `{r['code']}` | {r['question']} | "
                f"{', '.join('`'+c+'`' for c in r['candidates'])} |")
    else:
        lines.append("None.")
    lines += ["", "### HPO phenotype terms", ""]
    hpo = payload["hpo"]
    if hpo.get("status") == "performed":
        t = hpo["tally"]
        lines += [
            f"HPO version `{hpo.get('hpo_version')}`. Only the concepts S4 "
            f"matched to a retained label were queried.",
            "",
            "| Measure | Value |",
            "|---|---:|",
            f"| Phenotype annotations examined | {t['phenotypes_total']} |",
            f"| Mapped — literal token match | {t.get('mapped_literal', 0)} |",
            f"| Mapped — clinical synonym | "
            f"{t.get('mapped_via_synonym', 0)} |",
            f"| **Unmapped — no key exists** | **{t['unmapped']}** |",
            "",
            f"Coverage: **{hpo['coverage_pct']}%**.",
            "",
            "#### Per condition",
            "",
            "| Condition | HPO concept | Phenotypes | Mapped | Unmapped |",
            "|---|---|---:|---:|---:|",
        ]
        for c in hpo["conditions"]:
            lines.append(
                f"| {c['condition']} | {c['hpo_concept']} | "
                f"{c['n_phenotypes']} | {c['n_mapped']} | "
                f"{c['n_unmapped']} |")
        lines += ["", "#### HPO terms with no key", "",
                  "| HPO ID | Term | Condition |", "|---|---|---|"]
        for r in hpo.get("unmapped_terms", []):
            lines.append(f"| `{r['hpo_id']}` | {r['name']} | "
                         f"{r['condition']} |")
        lines += ["", "> " + hpo.get("note", "")]
    else:
        lines.append(hpo.get("status", "") + " — " + hpo.get("reason", ""))

    lines += [
        "",
        "> `unmapped` means the feature space has no concept for that "
        "symptom. It is a limitation of the 132-key contract, not a defect "
        "in the source.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    print(f"DDXPlus symptom questions: {n_symptoms}")
    print("  tally:", json.dumps(tally))
    print(f"  coverage: {payload['ddxplus']['coverage_pct']}%")
    print(f"\nunmapped ({len(unmapped)}):")
    for r in unmapped:
        print(f"  {r['code']:6s} {r['question'][:88]}")
    print(f"\nambiguous ({len(ambiguous)}):")
    for r in ambiguous:
        print(f"  {r['code']:6s} {r['candidates']} | {r['question'][:70]}")
    print(f"\nwrote {OUT.relative_to(ROOT).as_posix()}")
    print(f"wrote {OUT_MD.relative_to(ROOT).as_posix()}")
    return payload


if __name__ == "__main__":
    main()
