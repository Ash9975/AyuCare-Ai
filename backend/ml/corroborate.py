"""Criterion S4 — external corroboration of every condition class.

Two independent, citable sources are queried:

  * HPO ``phenotype.hpoa`` (v2026-12-09) — curated disease-to-phenotype
    associations drawn from the medical literature (289,954 annotations
    over 12,412 diseases).
  * DDXPlus ``release_conditions.json`` (CC BY 4.0) — 49 conditions with
    explicit symptom sets and ICD-10 codes.

Matching compares **sets of content tokens**, not strings, so that word
order and punctuation cannot hide a genuine concept ("Cervical
spondylosis" and HPO's "Spondylosis, cervical" are the same concept) and
so that a one-letter token such as the ``C`` in "Hepatitis C" can never
match the ``c`` inside "susceptibility".

Four outcomes are reported per source and are deliberately *not* collapsed
into a yes/no:

  ``exact``        content-token set equals the label's, or equals a
                   reviewer-supplied synonym's.
  ``variant``      equals only after HPO's own qualifiers ("susceptibility
                   to", "familial", a trailing number) are removed.
  ``subtype_only`` the label is broader than anything documented — only
                   narrower subtypes exist (e.g. "Psoriasis" vs HPO's
                   "Psoriasis 15, pustular").  Real evidence, but not for
                   the class as written.
  ``absent``       no concept at all.

**Absence is a coverage property of the source, not disproof of the
condition.**  HPO skews towards rare and genetic disease and DDXPlus has
only 49 conditions, so `absent` is reported as "not corroborated by this
source" and never as "unsupported".

Synonyms are supplied by the reviewer, limited to plain lexical or
common-name equivalences, and printed with each match so a reader can
audit them; nothing is inferred silently.

Run from the project root::

    python -m backend.ml.corroborate
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HPOA = ROOT / "datasets" / "external" / "hpo" / "phenotype.hpoa"
DDX_COND = ROOT / "datasets" / "external" / "ddxplus" / "release_conditions.json"
TRAINING = ROOT / "Training.csv"
OUT = ROOT / "reports" / "condition_corroboration.json"

# Terms too generic to distinguish one disease from another.
STOP = {"the", "of", "and", "a", "an", "in", "disease", "syndrome",
        "disorder", "condition", "acute", "chronic", "infection", "fever"}

# Reviewer-supplied synonymies.  Only plain lexical or common-name
# equivalences are listed — never a broader/narrower neighbour, because
# that would manufacture a match the source does not make.
SYNONYMS: dict[str, list[str]] = {
    "AIDS": ["Acquired immunodeficiency syndrome"],
    "Acne": ["Acne vulgaris"],
    "Bronchial Asthma": ["Asthma"],
    "Chicken pox": ["Varicella", "Chickenpox"],
    "Common Cold": ["Nasopharyngitis", "Acute nasopharyngitis"],
    "Diabetes": ["Diabetes mellitus"],
    "Dimorphic hemmorhoids(piles)": ["Hemorrhoids", "Haemorrhoids"],
    "Drug Reaction": ["Adverse drug reaction"],
    "GERD": ["Gastroesophageal reflux disease", "Gastroesophageal reflux"],
    "Heart attack": ["Myocardial infarction"],
    "Hypertension": ["Essential hypertension", "High blood pressure"],
    "(vertigo) Paroymsal  Positional Vertigo": [
        "Benign paroxysmal positional vertigo", "BPPV"],
    "Osteoarthristis": ["Osteoarthritis"],
    "Paralysis (brain hemorrhage)": [
        "Intracerebral hemorrhage", "Cerebral hemorrhage"],
    "Peptic ulcer diseae": ["Peptic ulcer disease"],
    "Typhoid": ["Typhoid fever"],
    "Urinary tract infection": ["UTI"],
}

# Qualifiers HPO appends to a concept name that do not change the identity
# of the underlying condition.
HPO_QUALIFIERS = [
    r",?\s*susceptibility to(?:,\s*\d+)?$",
    r",?\s*familial$",
    r",?\s*\d+$",
]


def fold(s: str) -> str:
    """Case-, accent- and punctuation-folded form used for all comparison."""
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9 ]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def tokens(s: str) -> frozenset[str]:
    """Order-insensitive content tokens; generic words dropped."""
    return frozenset(t for t in fold(s).split() if t not in STOP)


def strip_hpo_qualifiers(name: str) -> str:
    out = fold(name)
    for pat in HPO_QUALIFIERS:
        out = re.sub(pat, "", out).strip()
    return out


def load_hpo() -> tuple[dict[str, int], dict[str, frozenset[str]],
                        dict[str, frozenset[str]]]:
    """Return (concept -> annotation count, raw tokens, qualifier-stripped)."""
    counts: dict[str, int] = defaultdict(int)
    with open(HPOA, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("#") or line.startswith("database_id"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) > 1 and parts[1]:
                counts[parts[1]] += 1
    raw = {n: tokens(n) for n in counts}
    cmp_ = {n: tokens(strip_hpo_qualifiers(n)) for n in counts}
    return counts, raw, cmp_


def classify(label: str,
             raw_concepts: dict[str, frozenset[str]],
             cmp_concepts: dict[str, frozenset[str]]) -> dict:
    """Place *label* against a source's concepts.

    ``raw_concepts`` maps display name -> tokens of the name as published.
    ``cmp_concepts`` maps display name -> tokens after HPO's own
    qualifiers are removed (identical to ``raw_concepts`` for DDXPlus).

    Comparing both is what separates a genuine `exact` match from a
    `variant`: "Psoriasis 1, susceptibility to" reduces to "psoriasis",
    but as published it names a *susceptibility locus*, not psoriasis, so
    it must not be reported as an exact corroboration.
    """
    lab = tokens(label)
    if not lab:
        return {"status": "absent", "match": None, "candidates": [],
                "synonym": None}

    syn_by_tok = {tokens(s): s for s in SYNONYMS.get(label, [])}

    exact, variant, subtype, how = [], [], [], {}
    for name, raw in raw_concepts.items():
        cmp_ = cmp_concepts[name]
        if not cmp_ or not raw:
            continue

        hit = None          # the synonym whose token set this concept equals
        for st, sname in syn_by_tok.items():
            if raw == st or cmp_ == st:
                hit = sname
                break

        if raw == lab:
            exact.append(name); how[name] = None
        elif hit is not None and raw == tokens(hit):
            exact.append(name); how[name] = hit
        elif cmp_ == lab:
            variant.append(name); how[name] = None
        elif hit is not None:
            variant.append(name); how[name] = hit
        elif cmp_ < lab and any(len(t) >= 3 for t in cmp_):
            subtype.append(name); how[name] = None

    if exact:
        m = sorted(exact)[0]
        return {"status": "exact", "match": m, "candidates": sorted(exact)[:5],
                "synonym": how.get(m)}
    if variant:
        m = sorted(variant)[0]
        return {"status": "variant", "match": m,
                "candidates": sorted(variant)[:5], "synonym": how.get(m)}
    if subtype:
        m = sorted(subtype)[0]
        return {"status": "subtype_only", "match": m,
                "candidates": sorted(subtype)[:5], "synonym": None}
    return {"status": "absent", "match": None, "candidates": [],
            "synonym": None}


def main() -> dict:
    labels = sorted(
        pd.read_csv(TRAINING)["prognosis"].astype(str).str.strip().unique())

    hpo_counts, hpo_raw, hpo_cmp = load_hpo()

    ddx_raw = json.loads(DDX_COND.read_text(encoding="utf-8"))
    ddx_tokens = {n: tokens(n) for n in ddx_raw}

    rows = []
    for label in labels:
        hpo = classify(label, hpo_raw, hpo_cmp)
        ddx = classify(label, ddx_tokens, ddx_tokens)

        hpo["annotations"] = (
            sum(hpo_counts[c] for c in hpo["candidates"])
            if hpo["status"] != "absent" else 0)
        if ddx["status"] == "exact":
            ddx["icd10"] = str(ddx_raw[ddx["match"]].get("icd10-id") or "")
            ddx["symptom_count"] = len(
                ddx_raw[ddx["match"]].get("symptoms", {}))
        else:
            ddx["icd10"] = ""
            ddx["symptom_count"] = 0

        statuses = [hpo["status"], ddx["status"]]
        if "exact" in statuses:
            verdict = "corroborated"
        elif "variant" in statuses or "subtype_only" in statuses:
            verdict = "partial"
        else:
            verdict = "not_corroborated"

        rows.append({"label": label, "hpo": hpo, "ddxplus": ddx,
                     "s4_verdict": verdict})

    tally = {
        "total_labels": len(labels),
        "corroborated": sum(1 for r in rows if r["s4_verdict"] == "corroborated"),
        "partial": sum(1 for r in rows if r["s4_verdict"] == "partial"),
        "not_corroborated": sum(
            1 for r in rows if r["s4_verdict"] == "not_corroborated"),
        "hpo_concepts": len(hpo_cmp),
        "hpo_annotations_total": sum(hpo_counts.values()),
        "ddxplus_conditions": len(ddx_raw),
        "method": "order-insensitive content-token set comparison; "
                  "generic words dropped; single-letter tokens can never "
                  "match by substring",
        "interpretation": (
            "S4 measures whether a citable source documents the condition "
            "as named. 'not_corroborated' means these two sources do not "
            "cover it — HPO skews to rare/genetic disease and DDXPlus has "
            "only 49 conditions. It does NOT mean the condition is unreal "
            "or that its symptoms are wrong."
        ),
    }

    payload = {"tally": tally, "per_condition": rows}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"HPO concepts {tally['hpo_concepts']} / "
          f"{tally['hpo_annotations_total']} annotations   "
          f"DDXPlus {tally['ddxplus_conditions']}\n")
    print(f"{'condition':46s} {'S4':18s} {'HPO':>14s} {'DDX+':>14s}")
    print("-" * 92)
    for r in rows:
        print(f"{r['label'][:46]:46s} {r['s4_verdict']:18s} "
              f"{r['hpo']['status']:>14s} {r['ddxplus']['status']:>14s}")

    print("\n" + "=" * 92)
    print(json.dumps(tally, indent=2))

    for verdict in ("corroborated", "partial", "not_corroborated"):
        sel = [r for r in rows if r["s4_verdict"] == verdict]
        print(f"\n--- {verdict} ({len(sel)}) ---")
        for r in sel:
            h, d = r["hpo"], r["ddxplus"]
            bits = []
            if h["status"] != "absent":
                bits.append(f"HPO {h['status']}: {h['match']!r} "
                            f"ann={h['annotations']}")
                if h["synonym"]:
                    bits.append(f"via synonym {h['synonym']!r}")
            if d["status"] != "absent":
                bits.append(f"DDX+ {d['status']}: {d['match']!r} "
                            f"icd10={d['icd10']} sym={d['symptom_count']}")
                if d["synonym"]:
                    bits.append(f"via synonym {d['synonym']!r}")
            if not bits:
                bits = ["no concept in either source"]
            print(f"  {r['label']!r}\n      " + " | ".join(bits))

    print(f"\nwrote {OUT.relative_to(ROOT).as_posix()}")
    return payload


if __name__ == "__main__":
    main()
