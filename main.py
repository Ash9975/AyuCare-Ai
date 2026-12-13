from flask import Flask, request, render_template, jsonify, send_from_directory
import numpy as np
import pandas as pd
import pickle
import os
import json
import re
from pathlib import Path

# flask app
app = Flask(__name__,
            static_folder='../frontend/dist',
            template_folder='../frontend/dist')

# ============================================================
# LOAD DATASETS
# ============================================================
# Only the long-form symptom list is still read here; it backs the legacy
# free-text recognizer.  The unattributed reference CSVs that used to be
# loaded alongside it (description, precautions_df, diets, workout_df,
# ayurvedic, medications, Symptom-severity) were retired to
# datasets/archive/v1_unattributed_originals/ because none of them carried a
# licence, an author or a citation.  Reference text now comes from
# datasets/reference/conditions.csv via backend.ml.knowledge, so this legacy
# app and the API show exactly the same wording.
sym_des = pd.read_csv("datasets/symtoms_df.csv")

# ============================================================
# LOAD MODEL
# ============================================================
# The rebuilt model lives in models/.  The root-level svc.pkl is the
# pre-rebuild 41-class model, kept only as an archived original
# (datasets/archive/v1_unattributed_originals/svc.pkl) and no longer loaded.
_MODEL_PATH = 'models/svc.pkl' if Path('models/svc.pkl').exists() else 'svc.pkl'
svc = pickle.load(open(_MODEL_PATH, 'rb'))

# ============================================================
# SYMPTOM DICTIONARY & DISEASES LIST
# ============================================================
symptoms_dict = {
    'itching': 0, 'skin_rash': 1, 'nodal_skin_eruptions': 2, 'continuous_sneezing': 3,
    'shivering': 4, 'chills': 5, 'joint_pain': 6, 'stomach_pain': 7, 'acidity': 8,
    'ulcers_on_tongue': 9, 'muscle_wasting': 10, 'vomiting': 11, 'burning_micturition': 12,
    'spotting_ urination': 13, 'fatigue': 14, 'weight_gain': 15, 'anxiety': 16,
    'cold_hands_and_feets': 17, 'mood_swings': 18, 'weight_loss': 19, 'restlessness': 20,
    'lethargy': 21, 'patches_in_throat': 22, 'irregular_sugar_level': 23, 'cough': 24,
    'high_fever': 25, 'sunken_eyes': 26, 'breathlessness': 27, 'sweating': 28,
    'dehydration': 29, 'indigestion': 30, 'headache': 31, 'yellowish_skin': 32,
    'dark_urine': 33, 'nausea': 34, 'loss_of_appetite': 35, 'pain_behind_the_eyes': 36,
    'back_pain': 37, 'constipation': 38, 'abdominal_pain': 39, 'diarrhoea': 40,
    'mild_fever': 41, 'yellow_urine': 42, 'yellowing_of_eyes': 43, 'acute_liver_failure': 44,
    'fluid_overload': 45, 'swelling_of_stomach': 46, 'swelled_lymph_nodes': 47, 'malaise': 48,
    'blurred_and_distorted_vision': 49, 'phlegm': 50, 'throat_irritation': 51,
    'redness_of_eyes': 52, 'sinus_pressure': 53, 'runny_nose': 54, 'congestion': 55,
    'chest_pain': 56, 'weakness_in_limbs': 57, 'fast_heart_rate': 58,
    'pain_during_bowel_movements': 59, 'pain_in_anal_region': 60, 'bloody_stool': 61,
    'irritation_in_anus': 62, 'neck_pain': 63, 'dizziness': 64, 'cramps': 65, 'bruising': 66,
    'obesity': 67, 'swollen_legs': 68, 'swollen_blood_vessels': 69, 'puffy_face_and_eyes': 70,
    'enlarged_thyroid': 71, 'brittle_nails': 72, 'swollen_extremeties': 73,
    'excessive_hunger': 74, 'extra_marital_contacts': 75, 'drying_and_tingling_lips': 76,
    'slurred_speech': 77, 'knee_pain': 78, 'hip_joint_pain': 79, 'muscle_weakness': 80,
    'stiff_neck': 81, 'swelling_joints': 82, 'movement_stiffness': 83, 'spinning_movements': 84,
    'loss_of_balance': 85, 'unsteadiness': 86, 'weakness_of_one_body_side': 87,
    'loss_of_smell': 88, 'bladder_discomfort': 89, 'foul_smell_of urine': 90,
    'continuous_feel_of_urine': 91, 'passage_of_gases': 92, 'internal_itching': 93,
    'toxic_look_(typhos)': 94, 'depression': 95, 'irritability': 96, 'muscle_pain': 97,
    'altered_sensorium': 98, 'red_spots_over_body': 99, 'belly_pain': 100,
    'abnormal_menstruation': 101, 'dischromic _patches': 102, 'watering_from_eyes': 103,
    'increased_appetite': 104, 'polyuria': 105, 'family_history': 106, 'mucoid_sputum': 107,
    'rusty_sputum': 108, 'lack_of_concentration': 109, 'visual_disturbances': 110,
    'receiving_blood_transfusion': 111, 'receiving_unsterile_injections': 112, 'coma': 113,
    'stomach_bleeding': 114, 'distention_of_abdomen': 115, 'history_of_alcohol_consumption': 116,
    'fluid_overload.1': 117, 'blood_in_sputum': 118, 'prominent_veins_on_calf': 119,
    'palpitations': 120, 'painful_walking': 121, 'pus_filled_pimples': 122, 'blackheads': 123,
    'scurring': 124, 'skin_peeling': 125, 'silver_like_dusting': 126, 'small_dents_in_nails': 127,
    'inflammatory_nails': 128, 'blister': 129, 'red_sore_around_nose': 130, 'yellow_crust_ooze': 131
}

diseases_list = {
    0: 'Arthritis', 1: 'Benign paroxysmal positional vertigo (BPPV)', 2: 'Bronchial Asthma',
    3: 'Cervical spondylosis', 4: 'Chicken pox', 5: 'Common Cold', 6: 'Dengue', 7: 'Diabetes',
    8: 'Drug Reaction', 9: 'GERD', 10: 'Hemorrhoids', 11: 'Hypertension',
    12: 'Hyperthyroidism', 13: 'Hypoglycemia', 14: 'Hypothyroidism', 15: 'Impetigo',
    16: 'Malaria', 17: 'Migraine', 18: 'Osteoarthritis', 19: 'Peptic ulcer disease',
    20: 'Pneumonia', 21: 'Psoriasis', 22: 'Tuberculosis', 23: 'Typhoid', 24: 'Varicose veins'
}

# ============================================================
# HELPER FUNCTIONS
# ============================================================
_knowledge = None


def _reference_knowledge():
    """Lazy handle on the shared reference layer.

    Imported lazily so this legacy module still imports on its own, and so
    both this app and backend/main.py serve identical wording.
    """
    global _knowledge
    if _knowledge is None:
        from backend.ml.knowledge import get_knowledge
        _knowledge = get_knowledge()
    return _knowledge


def helper(dis):
    """Reference text for one condition, from ``datasets/reference/``.

    Returns the same 6-tuple the legacy callers unpack:
    ``(description, precautions, medications, diet, workout, ayurvedic)``.

    The last four are deliberately always empty lists.  Their source files
    were retired to ``datasets/archive/v1_unattributed_originals/`` because
    none carried a licence, an author or a citation -- and the medication
    slot in particular must stay empty, because filling it would amount to
    prescribing.  ``precautions`` keeps its legacy shape (a list holding one
    list) because both call sites index ``prec[0]``.
    """
    payload = _reference_knowledge().condition_payload(dis)
    rows = [payload["precautions"]] if payload["precautions"] else []
    return payload["description"], rows, [], [], [], []


def get_predicted_value(patient_symptoms):
    input_vector = np.zeros(len(symptoms_dict))
    for item in patient_symptoms:
        try:
            input_vector[symptoms_dict[item]] = 1
        except KeyError:
            print(f"Symptom '{item}' not found in symptoms_dict.")

    if input_vector.any():
        # Use decision_function to get confidence scores (since predict_proba is not available)
        decisions = svc.decision_function([input_vector])[0]
        top_idx = np.argmax(decisions)

        # Convert decision scores to pseudo-probabilities using softmax
        # Subtract max for numerical stability
        exp_decisions = np.exp(decisions - np.max(decisions))
        probas = exp_decisions / np.sum(exp_decisions)
        confidence = probas[top_idx]

        predicted_disease = diseases_list[top_idx]
        return {
            'disease': predicted_disease,
            'confidence': float(round(confidence * 100, 1)),
            'probabilities': [float(p) for p in probas.tolist()]
        }
    else:
        return None


# ============================================================
# SYMPTOM RECOGNITION (Simple version for API)
# ============================================================
# This is a simplified version - the full engine is in the React frontend
# Maps user-friendly terms to the exact symptom names used in training data
SYMPTOM_SYNONYMS = {
    'acidity': ['acid reflux', 'heartburn', 'gerd', 'burning chest', 'sour belching', 'acid stomach', 'acidic taste', 'burning in chest'],
    'stomach_pain': ['abdominal pain', 'belly pain', 'tummy ache', 'stomach ache', 'stomach cramps', 'stomach pain', 'pain in stomach'],
    'ulcers_on_tongue': ['tongue ulcers', 'mouth ulcers', 'oral ulcers'],
    'vomiting': ['throwing up', 'nausea and vomiting', 'emesis'],
    'cough': ['dry cough', 'wet cough', 'hacking cough', 'persistent cough'],
    'high_fever': ['fever', 'high temperature', 'pyrexia'],
    'breathlessness': ['shortness of breath', 'dyspnea', 'difficulty breathing', 'can\'t breathe', 'air hunger', 'wheezing', 'wheeze', 'breathless'],
    'fatigue': ['tired', 'exhaustion', 'lethargy', 'no energy', 'tiredness', 'weariness'],
    'joint_pain': ['arthralgia', 'aching joints', 'joint ache', 'joints hurt', 'knee pain', 'hip pain', 'joint pain'],
    'anxiety': ['worry', 'nervousness', 'panic', 'fear', 'anxious'],
    'constipation': ['hard stool', 'difficulty passing stool', 'infrequent bowel', 'constipated'],
    'diarrhoea': ['loose stools', 'watery stool', 'loose motion', 'frequent bowel', 'diarrhea'],
    'nausea': ['queasy', 'sick to stomach', 'feeling sick', 'nauseous'],
    'headache': ['migraine', 'head pain', 'tension headache', 'head hurts'],
    'insomnia': ['can\'t sleep', 'difficulty sleeping', 'sleeplessness', 'trouble sleeping'],
    'weight_loss': ['losing weight', 'emaciation', 'wasting', 'weight loss'],
    'weight_gain': ['gaining weight', 'obesity', 'overweight', 'putting on weight'],
    'skin_rash': ['rash', 'skin eruption', 'red spots on skin', 'skin irritation'],
    'itching': ['itch', 'pruritus', 'itchy skin', 'scratching'],
    'back_pain': ['lower back pain', 'backache', 'lumbar pain'],
    'chest_pain': ['chest tightness', 'chest discomfort', 'angina', 'heart pain', 'chest pain'],
    'dizziness': ['vertigo', 'lightheaded', 'giddy', 'faint', 'spinning'],
    'mood_swings': ['mood changes', 'emotional instability', 'irritable mood'],
    'loss_of_appetite': ['no appetite', 'poor appetite', 'not hungry', 'anorexia'],
    'burning_micturition': ['burning urination', 'painful urination', 'dysuria', 'burning when peeing'],
    'foul_smell_of urine': ['smelly urine', 'bad smelling urine', 'foul urine'],
    'continuous_feel_of_urine': ['frequent urination', 'urge to urinate', 'constant urge to pee'],
    'passage_of_gases': ['gas', 'flatulence', 'farting', 'passing gas', 'bloating'],
    'indigestion': ['poor digestion', 'dyspepsia', 'indigestion', 'heavy stomach'],
    'cramps': ['muscle cramps', 'stomach cramps', 'abdominal cramps'],
    'muscle_weakness': ['weakness', 'muscle weakness', 'feeling weak'],
    'movement_stiffness': ['morning stiffness', 'stiffness', 'joint stiffness', 'stiff joints', 'stiffness in morning'],
    'swollen_legs': ['leg swelling', 'swollen ankles', 'edema legs'],
    'puffy_face_and_eyes': ['puffy face', 'swollen face', 'puffy eyes', 'facial swelling'],
    'blurred_and_distorted_vision': ['blurred vision', 'vision problems', 'blurry vision', 'visual disturbances', 'vision changes'],
    'visual_disturbances': ['visual disturbances', 'vision changes', 'seeing spots', 'floaters'],
    'throat_irritation': ['sore throat', 'throat pain', 'scratchy throat'],
    'redness_of_eyes': ['red eyes', 'bloodshot eyes', 'pink eye'],
    'runny_nose': ['rhinorrhea', 'nasal discharge', 'watery nose'],
    'congestion': ['blocked nose', 'stuffy nose', 'nasal congestion'],
    'palpitations': ['heart racing', 'heart pounding', 'irregular heartbeat', 'fluttering'],
    'painful_walking': ['pain when walking', 'difficulty walking'],
    'pus_filled_pimples': ['pimples with pus', 'pustules', 'acne with pus'],
    'blackheads': ['black heads', 'comedones'],
    'scurring': ['scarring', 'scars'],
    'skin_peeling': ['peeling skin', 'skin flaking'],
    'silver_like_dusting': ['silver scales', 'silvery scales'],
    'small_dents_in_nails': ['nail pitting', 'pitted nails'],
    'inflammatory_nails': ['nail inflammation', 'inflamed nails'],
    'blister': ['blisters', 'vesicles'],
    'red_sore_around_nose': ['sore nose', 'nasal sores'],
    'yellow_crust_ooze': ['yellow crust', 'crusty discharge'],
    'lethargy': ['lethargic', 'no energy', 'sluggish'],
    'cold_hands_and_feets': ['cold hands', 'cold feet', 'cold extremities', 'cold hands and feet'],
    'family_history': ['family history', 'genetic', 'hereditary'],
    'lack_of_concentration': ['poor concentration', 'can\'t focus', 'difficulty concentrating', 'brain fog'],
    'loss_of_balance': ['balance problems', 'unsteady', 'loss of balance'],
    'ulcers_on_tongue': ['mouth ulcers', 'tongue ulcers', 'canker sores'],
}

# Negation cues.  A cue only counts when it sits within the few words
# immediately before the match, so symptom phrases that themselves contain a
# cue ("no energy", "no appetite") still match as positive symptoms.
_NEGATION_RE = re.compile(
    r"(?:^|[\s,;(?])"
    r"(?:no|not|without|never|denies|deny|denied|free of|no longer|isn't|aren't|"
    r"wasn't|weren't|don't|doesn't|didn't|ain't)"
    r"\s+(?:\w+\s+){0,3}$"
)


def recognize_symptoms_api(text):
    """Simple symptom recognition for API.

    Symptoms the patient explicitly denies are returned under ``negated``
    instead of ``recognized``, so an absent symptom is never reported as
    present (which would invent health information).
    """
    text_lower = text.lower()
    recognized = []
    negated = []
    unmatched = []

    # Split by common delimiters, keeping each phrase's offset in the original
    # text (needed to judge negation against the words before the match) and
    # the connector that preceded it (needed for "not X or Y" lists).
    segments = []
    start = 0
    connector = None
    for m in re.finditer(r'[,;|]|\band\b|\bor\b|\bwith\b|\bplus\b', text_lower):
        segments.append((text_lower[start:m.start()], start, connector))
        connector = m.group(0)
        start = m.end()
    segments.append((text_lower[start:], start, connector))

    def _locally_negated(abs_pos):
        prefix = text_lower[max(0, abs_pos - 30):abs_pos]
        return bool(_NEGATION_RE.search(prefix))

    # An explicit positive statement in the current phrase ("... and I have a
    # headache") cancels any negation carried over from the previous phrase.
    _POSITIVE_RE = re.compile(
        r"\b(?:i|i'm|we|patient|he|she)\s+"
        r"(?:have|has|had|feel|feeling|am|are|experiencing|getting|noticing)\b"
        r"|\bhaving\b|\bcurrently\b"
    )

    prev_phrase_negated = False

    for raw_phrase, offset, connector in segments:
        phrase = raw_phrase.strip()
        if len(phrase) < 3:
            continue

        rel = text_lower.find(phrase, offset)
        phrase_start = rel if rel >= 0 else offset

        matched = False
        phrase_negated = False

        def _record(symptom, idx, match_type):
            """Classify one match as present or negated."""
            nonlocal matched, phrase_negated
            local = _locally_negated(phrase_start + idx)
            # "I do not have X or Y" -- a negation that governed a matched
            # symptom in the previous phrase carries across the connector,
            # unless this phrase states a positive symptom itself.
            carried = (
                not local
                and prev_phrase_negated
                and connector in ("or", "and")
                and not _POSITIVE_RE.search(phrase)
            )
            entry = {
                'symptom': symptom,
                'matched_text': phrase,
                'match_type': match_type,
            }
            if local:
                phrase_negated = True
            if local or carried:
                negated.append(entry)
            else:
                recognized.append(entry)
            matched = True

        # Check exact symptom names
        for symptom in symptoms_dict.keys():
            if symptom in phrase:
                _record(symptom, phrase.find(symptom), 'exact')
                break
            if phrase in symptom:
                _record(symptom, 0, 'exact')
                break

        # Check synonyms
        if not matched:
            for canonical, synonyms in SYMPTOM_SYNONYMS.items():
                if canonical in phrase:
                    _record(canonical, phrase.find(canonical), 'synonym')
                    break
                for syn in synonyms:
                    if syn in phrase:
                        _record(canonical, phrase.find(syn), 'synonym')
                        break
                if matched:
                    break

        if not matched and len(phrase) > 4:
            unmatched.append(phrase)

        # Only a phrase that actually matched can open/close a negation list.
        if matched:
            prev_phrase_negated = phrase_negated

    return {
        'recognized': recognized,
        'negated': negated,
        'unmatched': unmatched,
        'total_recognized': len(recognized),
        'total_negated': len(negated),
    }


# ============================================================
# ROUTES - REACT APP SERVING
# ============================================================
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_react(path):
    """Serve React app for all non-API routes"""
    if path.startswith('api/'):
        return jsonify({'error': 'API endpoint not found'}), 404

    # Serve static files
    static_path = Path('../frontend/dist') / path
    if path and static_path.exists() and static_path.is_file():
        return send_from_directory('../frontend/dist', path)

    # Serve index.html for client-side routing
    return send_from_directory('../frontend/dist', 'index.html')


# ============================================================
# API ROUTES
# ============================================================
@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'ok', 'service': 'AyurSutra API', 'version': '1.0.0'})


@app.route('/api/symptoms/recognize', methods=['POST'])
def api_recognize_symptoms():
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'error': 'Missing text field'}), 400

    result = recognize_symptoms_api(data['text'])
    return jsonify(result)


@app.route('/api/predict', methods=['POST'])
def api_predict():
    data = request.get_json()
    if not data or 'symptoms' not in data:
        return jsonify({'error': 'Missing symptoms field'}), 400

    symptoms = data['symptoms']
    if isinstance(symptoms, str):
        symptoms = [s.strip() for s in symptoms.split(',')]

    result = get_predicted_value(symptoms)
    if result:
        # Get additional info
        dis_des, prec, med, die, wrkout, ayu = helper(result['disease'])

        return jsonify({
            'success': True,
            'diagnosis': {
                'disease': result['disease'],
                'confidence': result['confidence'],
                'description': dis_des,
                'precautions': [i for i in prec[0]] if prec else [],
                'medications': med,
                'diet': die,
                'workout': wrkout.tolist() if hasattr(wrkout, 'tolist') else list(wrkout),
                'ayurvedic': ayu
            }
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Unable to predict disease from given symptoms'
        }), 400


@app.route('/api/dosha/questions', methods=['GET'])
def api_dosha_questions():
    """Return dosha assessment questions"""
    # Load from frontend data or return static
    prakriti_questions = [
        {
            'id': 1, 'category': 'physical',
            'question': 'What is your body frame and physical build?',
            'options': [
                {'text': 'Thin, light, lean, prominent joints, hard to gain weight', 'dosha': 'vata'},
                {'text': 'Medium build, symmetrical, moderate weight, muscular', 'dosha': 'pitta'},
                {'text': 'Heavy, solid, broad, well-built, gains weight easily', 'dosha': 'kapha'},
            ]
        },
        # ... more questions would be here
    ]
    return jsonify({'prakriti': prakriti_questions})


@app.route('/api/formulations', methods=['GET'])
def api_formulations():
    """Return classical formulations"""
    formulations = [
        {
            'id': 'avipattikar_churna',
            'name': 'Avipattikar Churna',
            'sanskrit': 'अविपत्तिकर चूर्ण',
            'indications': ['Hyperacidity', 'GERD', 'Heartburn', 'Indigestion'],
            'dosage': '3-6 g with warm water before meals'
        },
        {
            'id': 'triphala_churna',
            'name': 'Triphala Churna',
            'sanskrit': 'त्रिफला चूर्ण',
            'indications': ['Constipation', 'Detoxification', 'Eye disorders'],
            'dosage': '3-6 g at bedtime with warm water'
        },
        # ... more formulations
    ]
    return jsonify({'formulations': formulations})


# ============================================================
# LEGACY ROUTES (Backward Compatibility)
# ============================================================
@app.route("/")
def index():
    return send_from_directory('../frontend/dist', 'index.html')


@app.route('/predict', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        symptoms = request.form.get('symptoms')
        if symptoms == "Symptoms":
            message = "Please either write symptoms or you have written misspelled symptoms"
            return render_template('EnterSymptoms.html', message=message)
        else:
            user_symptoms = [s.strip() for s in symptoms.split(',')]
            user_symptoms = [symptom.strip("[]' ") for symptom in user_symptoms]
            predicted_disease = get_predicted_value(user_symptoms)
            if predicted_disease:
                dis_des, precautions, medications_list, rec_diet, workout, ayu = helper(
                    predicted_disease['disease'])
                my_precautions = [i for i in precautions[0]] if precautions else []
                return render_template('EnterSymptoms.html',
                    predicted_disease=predicted_disease['disease'],
                    dis_des=dis_des,
                    my_precautions=my_precautions,
                    medications=medications_list,
                    my_diet=rec_diet,
                    workout=workout,
                    ayu=ayu,
                    confidence=predicted_disease['confidence'])
            else:
                message = "Unable to predict the disease based on provided symptoms. Please try to provide more symptoms"
                return render_template('EnterSymptoms.html', message=message)
    return render_template('EnterSymptoms.html')


@app.route('/about')
def about():
    return send_from_directory('../frontend/dist', 'index.html')


@app.route('/contact')
def contact():
    return send_from_directory('../frontend/dist', 'index.html')


@app.route('/doctors')
def developer():
    return send_from_directory('../frontend/dist', 'index.html')


@app.route('/blog')
def blog():
    return send_from_directory('../frontend/dist', 'index.html')


@app.route('/EnterSymptoms')
def EnterSymptoms():
    return send_from_directory('../frontend/dist', 'index.html')


@app.route('/CarePlan')
def CarePlan():
    return send_from_directory('../frontend/dist', 'index.html')


@app.route('/LabTest')
def LabTest():
    return send_from_directory('../frontend/dist', 'index.html')


# ============================================================
# MAIN
# ============================================================
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)