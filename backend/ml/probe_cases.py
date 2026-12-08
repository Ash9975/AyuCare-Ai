"""Dry-run the Phase 7 test cases through the evidence layer.

Used to choose the abstention policy on measured behaviour rather than by
hard-coding an expected answer for each case.
"""
from __future__ import annotations

from backend.ml.evidence import EvidenceModel

E = EvidenceModel.load()

CASES = [
    ("cough + throat irritation", ["cough", "throat_irritation"]),
    ("cough + fever", ["cough", "high_fever"]),
    ("fever + fatigue", ["high_fever", "fatigue"]),
    ("headache + nausea", ["headache", "nausea"]),
    ("multiple unrelated symptoms",
     ["cough", "itching", "yellow_urine", "joint_pain"]),
    ("one generic symptom", ["fatigue"]),
    ("one rare symptom", ["patches_in_throat"]),
    ("empty", []),
    ("unknown symptoms only", ["made_up_symptom"]),
    ("dead feature only", ["fluid_overload"]),
    ("3+ symptoms", ["cough", "high_fever", "fatigue", "runny_nose"]),
    ("chest pain + breathing", ["chest_pain", "breathlessness"]),
]

print(f"{'case':30s} {'n_cand':>6} {'margin':>7} {'dec':>5} "
      f"{'excl_ns':>7} {'excl_ne':>7}  top-3")
print("-" * 110)

for name, syms in CASES:
    r = E.evaluate(syms)
    cands = r["candidates"]
    n = len(cands)
    m = r["margin"]
    ms = "  inf" if m is None and n == 1 else (
        "  n/a" if m is None else f"{m:6.2f}")
    top = ", ".join(f"{c['condition']}({c['score']:.2f})"
                    for c in cands[:3])
    print(f"{name:30s} {n:6d} {ms:>7} {str(r['decisive']):>5} "
          f"{len(r['excluded_no_support']):7d} "
          f"{len(r['excluded_no_enrichment']):7d}  {top}")

print()
print("=" * 110)
print("detail: cough + throat_irritation")
print("=" * 110)
r = E.evaluate(["cough", "throat_irritation"])
for c in r["candidates"]:
    print(f"  {c['condition']:35s} score={c['score']:6.2f} "
          f"support={c['support']:7s} matched={c['matched']} "
          f"unexplained={c['unexplained']}")
print("  excluded_no_support:", len(r["excluded_no_support"]))
print("  excluded_no_enrichment:", r["excluded_no_enrichment"])

print()
print("=" * 110)
print("detail: fatigue alone (generic single symptom)")
print("=" * 110)
r = E.evaluate(["fatigue"])
print(f"  candidates={len(r['candidates'])} margin={r['margin']} "
      f"decisive={r['decisive']}")
for c in r["candidates"][:6]:
    print(f"  {c['condition']:35s} score={c['score']:6.3f} "
          f"P(fatigue|c)={E.p_given('fatigue', c['condition']):.2f}")
print(f"  ... and {max(0, len(r['candidates'])-6)} more")

print()
print("=" * 110)
print("how discriminative is fatigue? (appears in N of 41 classes)")
print("=" * 110)
for s in ["fatigue", "vomiting", "headache", "cough",
          "patches_in_throat", "yellow_urine", "pain_behind_the_eyes"]:
    print(f"  {s:24s} P(s)={E.p_symptom(s):.4f} "
          f"classes={E.symptom_in_n_classes(s):2d}/41")
