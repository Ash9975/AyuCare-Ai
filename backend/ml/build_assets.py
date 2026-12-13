"""Build the static assets the symptom engine needs.

Creates:

* ``models/class_labels.json`` -- maps the SVC's integer classes back to the
  condition names.  Derived from the training labels in ``LabelEncoder``
  order (sorted), which is the order ``classes_`` was fit in, then
  cross-checked against the hand-written ``diseases_list`` in the root
  ``main.py`` so the two can never silently disagree.  **This module is the
  only writer of that file** -- ``backend.ml.train`` deliberately does not
  touch it.
* ``models/symptom_catalog.json`` -- user-facing labels and categories for the
  132 model features, derived from ``svc.pkl``'s own ``feature_names_in_`` so
  the catalog cannot drift away from what the model was trained on.
* ``models/condition_provenance.json`` -- per-class provenance tier, copied
  from ``datasets/processed/class_provenance.json`` so the API can label a
  condition whose symptom associations are uncited.

Run from the project root::

    python -m backend.ml.build_assets
"""

from __future__ import annotations

import json
import re
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
LABELS_PATH = ROOT / "models" / "class_labels.json"
CATALOG_PATH = ROOT / "models" / "symptom_catalog.json"
PROVENANCE_PATH = ROOT / "models" / "condition_provenance.json"

# Words the model was trained on that are typos or awkward snake_case.  The
# key must match ``feature_names_in_`` exactly; only the display label differs.
_LABEL_FIXES = {
    "spotting_ urination": "Spotting or blood in urine",
    "foul_smell_of urine": "Foul-smelling urine",
    "continuous_feel_of_urine": "Constant urge to urinate",
    "dischromic _patches": "Discolored patches on skin",
    "scurring": "Skin scaling",
    "swollen_extremeties": "Swollen extremities",
    "swelled_lymph_nodes": "Swollen lymph nodes",
    "fluid_overload.1": "Fluid retention (recurrent)",
    "nodal_skin_eruptions": "Nodal skin eruptions",
    "toxic_look_(typhos)": "Toxic or typhoid-like appearance",
    "patch_in_throat": "Patches in throat",
    "patches_in_throat": "Patches in throat",
    "rusty_sputum": "Rusty-colored sputum",
    "mucoid_sputum": "Mucoid sputum",
    "prominent_veins_on_calf": "Prominent veins on calf",
    "small_dents_in_nails": "Small dents in nails",
    "inflammatory_nails": "Inflamed nails",
    "yellow_crust_ooze": "Yellow crusty ooze",
    "red_sore_around_nose": "Red sore around nose",
    "silver_like_dusting": "Silvery scale on skin",
    "blister": "Blisters",
    "acidity": "Acidity or heartburn",
    "acidity ": "Acidity or heartburn",
    "muscle_wasting": "Muscle wasting",
    "cold_hands_and_feets": "Cold hands and feet",
    "irregular_sugar_level": "Irregular blood sugar levels",
    "sunken_eyes": "Sunken eyes",
    "breathlessness": "Breathlessness",
    "receiving_blood_transfusion": "History of blood transfusion",
    "receiving_unsterile_injections": "History of unsterile injections",
    "history_of_alcohol_consumption": "History of alcohol use",
    "altered_sensorium": "Altered consciousness",
    "coma": "Unresponsiveness or coma",
    "abnormal_menstruation": "Abnormal menstruation",
    "pain_during_bowel_movements": "Pain during bowel movements",
    "pain_in_anal_region": "Anal-region pain",
    "irritation_in_anus": "Anal irritation",
    "passage_of_gases": "Passing gas",
    "internal_itching": "Internal itching",
    "bladder_discomfort": "Bladder discomfort",
    "loss_of_smell": "Loss of smell",
    "visual_disturbances": "Visual disturbances",
    "blurred_and_distorted_vision": "Blurred or distorted vision",
    "watering_from_eyes": "Watering eyes",
    "redness_of_eyes": "Red or bloodshot eyes",
    "pain_behind_the_eyes": "Pain behind the eyes",
    "spinning_movements": "Spinning sensations (vertigo)",
    "loss_of_balance": "Loss of balance",
    "unsteadiness": "Unsteadiness",
    "weakness_of_one_body_side": "Weakness on one side of the body",
    "slurred_speech": "Slurred speech",
    "stiff_neck": "Stiff neck",
    "movement_stiffness": "Stiffness on movement",
    "swelling_joints": "Swollen joints",
    "knee_pain": "Knee pain",
    "hip_joint_pain": "Hip-joint pain",
    "painful_walking": "Painful walking",
    "muscle_weakness": "Muscle weakness",
    "muscle_pain": "Muscle pain",
    "back_pain": "Back pain",
    "neck_pain": "Neck pain",
    "joint_pain": "Joint pain",
    "cramps": "Cramps",
    "bruising": "Bruising",
    "fast_heart_rate": "Fast heart rate",
    "palpitations": "Palpitations",
    "swollen_blood_vessels": "Swollen blood vessels",
    "swollen_legs": "Swollen legs",
    "prominent_veins_on_calf": "Prominent veins on calf",
    "yellowish_skin": "Yellowish skin",
    "yellowing_of_eyes": "Yellowing of the eyes",
    "yellow_urine": "Dark or yellow urine",
    "dark_urine": "Dark urine",
    "stomach_bleeding": "Stomach bleeding",
    "bloody_stool": "Bloody stool",
    "blood_in_sputum": "Blood in sputum",
    "distention_of_abdomen": "Abdominal distension",
    "swelling_of_stomach": "Swollen stomach",
    "belly_pain": "Belly pain",
    "stomach_pain": "Stomach pain",
    "abdominal_pain": "Abdominal pain",
    "indigestion": "Indigestion",
    "constipation": "Constipation",
    "diarrhoea": "Diarrhea",
    "vomiting": "Vomiting",
    "nausea": "Nausea",
    "loss_of_appetite": "Loss of appetite",
    "increased_appetite": "Increased appetite",
    "excessive_hunger": "Excessive hunger",
    "weight_loss": "Weight loss",
    "weight_gain": "Weight gain",
    "obesity": "Obesity",
    "dehydration": "Dehydration",
    "lethargy": "Lethargy",
    "fatigue": "Fatigue",
    "malaise": "Feeling unwell (malaise)",
    "restlessness": "Restlessness",
    "anxiety": "Anxiety",
    "depression": "Low mood",
    "irritability": "Irritability",
    "mood_swings": "Mood swings",
    "lack_of_concentration": "Poor concentration",
    "dizziness": "Dizziness",
    "headache": "Headache",
    "itching": "Itching",
    "skin_rash": "Skin rash",
    "continuous_sneezing": "Continuous sneezing",
    "shivering": "Shivering",
    "chills": "Chills",
    "high_fever": "High fever",
    "mild_fever": "Mild fever",
    "cough": "Cough",
    "phlegm": "Phlegm",
    "throat_irritation": "Throat irritation",
    "sinus_pressure": "Sinus pressure",
    "runny_nose": "Runny nose",
    "congestion": "Nasal congestion",
    "red_spots_over_body": "Red spots over the body",
    "pus_filled_pimples": "Pus-filled pimples",
    "blackheads": "Blackheads",
    "skin_peeling": "Skin peeling",
    "sweating": "Sweating",
    "polyuria": "Passing urine frequently",
    "family_history": "Family history of the condition",
    "irregular_sugar_level": "Irregular blood sugar levels",
    "extra_marital_contacts": "New or multiple sexual partners",
    "ulcers_on_tongue": "Ulcers on the tongue",
    "patches_in_throat": "Patches in throat",
    "enlarged_thyroid": "Enlarged thyroid",
    "brittle_nails": "Brittle nails",
    "puffy_face_and_eyes": "Puffy face and eyes",
    "drying_and_tingling_lips": "Drying or tingling lips",
    "cold_hands_and_feets": "Cold hands and feet",
    "acidity": "Acidity",
}

# Explicit overrides for features whose wording trips up the keyword rules
# below (e.g. "chest pain" would otherwise land in Respiratory).
_CATEGORY_OVERRIDES = {
    "Patches in throat": "Respiratory",
    "Bloody stool": "Digestive & Abdominal",
    "Chest pain": "Heart & Circulation",
    "Loss of smell": "Eyes, Ear & ENT",
    "Visual disturbances": "Eyes, Ear & ENT",
    "Weakness on one side of the body": "Neurological & Balance",
    "Weakness in limbs": "Neurological & Balance",
    "Sunken eyes": "Eyes, Ear & ENT",
    "Ulcers on the tongue": "Eyes, Ear & ENT",
    "Abnormal menstruation": "Sexual & Reproductive",
    "Swollen lymph nodes": "Fever & Infection",
    "Altered consciousness": "Neurological & Balance",
}

# Category assignment rules, applied in order to the label (and the raw key).
_CATEGORY_RULES = [
    ("Skin & Hair", ["skin", "rash", "itch", "pimple", "blackhead", "blister",
                     "psoriasis", "scaling", "peeling", "crust", "patch",
                     "impetigo", "dandruff", "sore around nose", "nail",
                     "bruising", "scurring", "nodal"]),
    ("Fever & Infection", ["fever", "chills", "shivering", "sweating",
                           "sneezing", "malaise", "toxic", "red spots"]),
    ("Respiratory", ["cough", "sputum", "phlegm", "breath", "chest",
                     "congestion", "runny nose", "sinus", "throat",
                     "sneezing", "wheez", "breathlessness"]),
    ("Digestive & Abdominal", ["stomach", "abdomin", "bowel", "vomit",
                               "nausea", "appetite", "constip", "diarrh",
                               "indigest", "acidity", "heartburn", "gas",
                               "belly", "ulcer", "digest", "liver", "jaundice",
                               "distention", "bleeding", "rectal", "anal",
                               "hernia", "piles", "gullet"]),
    ("Neurological & Balance", ["headache", "migraine", "dizziness", "vertigo",
                                "spinning", "balance", "unstead", "seizure",
                                "numb", "weakness of one side", "slurred",
                                "speech", "consciousness", "coma", "confusion",
                                "sensorium", "paralysis", "tremor"]),
    ("Pain & Musculoskeletal", ["joint", "back pain", "neck pain", "knee",
                                "hip", "muscle", "stiff", "cramp", "arthritis",
                                "swelling of joints", "walking", "bone"]),
    ("Urinary & Kidney", ["urin", "bladder", "micturition", "kidney",
                          "burning", "polyuria", "hematuria"]),
    ("Heart & Circulation", ["heart", "palpitation", "blood pressure",
                             "hypertension", "swollen legs", "vein",
                             "varicose", "circulation", "cyanosis"]),
    ("General & Systemic", ["fatigue", "lethargy", "weight", "dehydration",
                            "restless", "night sweats", "swelling",
                            "swollen", "fever", "loss of", "gaining",
                            "obesity", "family history", "transfusion",
                            "injection", "alcohol", "sunken", "puffy"]),
    ("Mental & Mood", ["anxiety", "depress", "mood", "irritab", "stress",
                       "panic", "concentration", "sleep", "insomnia"]),
    ("Eyes, Ear & ENT", ["eye", "vision", "watering", "smell", "ear",
                         "hearing", "nose", "tongue"]),
    ("Hormonal & Metabolic", ["sugar", "thyroid", "hunger", "diabetes",
                              "metabol", "hormone", "menstruat", "libido"]),
    ("Sexual & Reproductive", ["sexual", "partner", "genital", "impotence",
                               "menstrual", "vaginal"]),
]


def _label_for(feature: str) -> str:
    if feature in _LABEL_FIXES:
        return _LABEL_FIXES[feature]
    cleaned = feature.replace(".1", "").replace("_", " ").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:1].upper() + cleaned[1:]


def _category_for(label: str, key: str) -> str:
    if label in _CATEGORY_OVERRIDES:
        return _CATEGORY_OVERRIDES[label]
    haystack = f"{label} {key}".lower()
    for category, needles in _CATEGORY_RULES:
        if any(needle in haystack for needle in needles):
            return category
    return "General & Systemic"


def _load_model_feature_names() -> list[str]:
    import pickle

    for candidate in (ROOT / "models" / "svc.pkl", ROOT / "svc.pkl"):
        if candidate.exists():
            with open(candidate, "rb") as handle:
                model = pickle.load(handle)
            names = getattr(model, "feature_names_in_", None)
            if names is not None:
                return [str(n) for n in names]
            raise RuntimeError(
                f"{candidate} has no feature_names_in_; the model was trained "
                "without named features and the mapping cannot be trusted."
            )
    raise FileNotFoundError("No svc.pkl found in models/ or the project root.")


def _build_class_labels() -> dict[str, str]:
    """The label the model was actually fitted on, in ``classes_`` order.

    Read from the rebuilt dataset rather than the legacy ``Training.csv``:
    the class set changed when unsupported conditions were removed, and
    deriving the labels from anything but the file the model was trained on
    would let the two disagree silently.
    """
    frame = pd.read_csv(ROOT / "datasets" / "processed" / "training.csv")
    if "condition" not in frame.columns:
        raise RuntimeError(
            "datasets/processed/training.csv has no 'condition' column; run "
            "`python -m backend.ml.ingest && python -m backend.ml.build_dataset`."
        )
    ordered = sorted(frame["condition"].astype(str).unique().tolist())
    labels = {str(index): name for index, name in enumerate(ordered)}

    # Cross-check against the mapping the legacy Flask route relies on.
    source = (ROOT / "main.py").read_text(encoding="utf-8", errors="replace")
    block = source[source.index("diseases_list ="):source.index("# ====",
                                                               source.index("diseases_list ="))]
    namespace: dict = {}
    exec(block, namespace)
    legacy: dict[int, str] = namespace["diseases_list"]

    mismatches = [
        (index, legacy.get(index), name)
        for index, name in enumerate(ordered)
        if legacy.get(index) != name
    ]
    if mismatches:
        raise RuntimeError(
            "class_labels.json would disagree with main.diseases_list: "
            f"{mismatches[:5]}"
        )
    if len(legacy) != len(ordered):
        raise RuntimeError(
            f"main.diseases_list has {len(legacy)} entries but the training "
            f"data has {len(ordered)} classes"
        )

    # And confirm the model agrees there are exactly this many classes.
    import pickle

    model_path = ROOT / "models" / "svc.pkl"
    if not model_path.exists():
        model_path = ROOT / "svc.pkl"
    with open(model_path, "rb") as handle:
        model = pickle.load(handle)
    if len(model.classes_) != len(ordered):
        raise RuntimeError(
            f"model has {len(model.classes_)} classes but the training data "
            f"has {len(ordered)} labels; re-run `python -m backend.ml.train`"
        )
    return labels


def _build_condition_provenance(labels: dict[str, str]) -> dict:
    """Per-class provenance tier, for the API to surface honestly.

    A class whose symptom associations come only from the unattributed legacy
    matrix must not be presented as if it were sourced like the rest.
    """
    src = ROOT / "datasets" / "processed" / "class_provenance.json"
    if not src.exists():
        raise FileNotFoundError(
            "datasets/processed/class_provenance.json is missing. Run "
            "`python -m backend.ml.build_dataset` first."
        )
    provenance = json.loads(src.read_text(encoding="utf-8"))
    out: dict[str, dict] = {}
    for name in labels.values():
        record = provenance["classes"].get(name)
        if record is None:
            raise RuntimeError(
                f"{name!r} has no provenance record; it is in the model but "
                "not in class_provenance.json"
            )
        entry = {
            "tier": record["provenance_tier"],
            "s4_corroboration": record["s4_corroboration"],
        }
        if record.get("tier_caveat"):
            entry["caveat"] = record["tier_caveat"]
        out[name] = entry
    return {
        "generated_by": "backend/ml/build_assets.py",
        "source": "datasets/processed/class_provenance.json",
        "tiers": provenance.get("tiers", {}),
        "tier_counts": provenance.get("tier_counts", {}),
        "classes": out,
    }


def main() -> None:
    features = _load_model_feature_names()
    catalog = {
        "symptoms": [
            {
                "key": feature,
                "label": _label_for(feature),
                "category": _category_for(_label_for(feature), feature),
            }
            for feature in features
        ]
    }
    labels = _build_class_labels()
    provenance = _build_condition_provenance(labels)

    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CATALOG_PATH.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    LABELS_PATH.write_text(json.dumps(labels, indent=2), encoding="utf-8")
    PROVENANCE_PATH.write_text(json.dumps(provenance, indent=2),
                               encoding="utf-8")

    categories: dict[str, int] = {}
    for entry in catalog["symptoms"]:
        categories[entry["category"]] = categories.get(entry["category"], 0) + 1
    print(f"wrote {CATALOG_PATH} ({len(catalog['symptoms'])} symptoms)")
    print(f"wrote {LABELS_PATH} ({len(labels)} conditions)")
    print(f"wrote {PROVENANCE_PATH} ({json.dumps(provenance['tier_counts'])})")
    print("categories:", json.dumps(categories, indent=2))


if __name__ == "__main__":
    main()
