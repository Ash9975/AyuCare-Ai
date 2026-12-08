/**
 * Smart Symptom Recognition Engine
 * Handles fuzzy matching, synonyms, semantic similarity, and Ayurvedic clustering
 */

import type {
  Symptom,
  SymptomMatch,
  ParsedSymptoms,
  DetectedCluster,
  SymptomCluster,
  DoshaType,
  SrotasType,
  DhatuType,
} from '../types/ayurveda';

// Re-export types for consumers
export type { SymptomMatch, ParsedSymptoms, Symptom, SymptomCluster, DetectedCluster };

// ============================================================================
// COMPREHENSIVE SYMPTOM DATABASE WITH AYURVEDIC MAPPINGS
// ============================================================================

export const SYMPTOM_DATABASE: Symptom[] = [
  // DIGESTIVE SYSTEM
  {
    id: 'dig_001',
    name: 'Acidity / Heartburn',
    synonyms: ['acid reflux', 'heartburn', 'gerd', 'burning chest', 'burning sensation chest', 'acid stomach', 'sour belching', 'acidic taste', 'retrosternal burning'],
    category: 'digestive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 9, vata: 3 },
    srotasInvolved: ['annavaha', 'rasavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'dig_002',
    name: 'Indigestion / Dyspepsia',
    synonyms: ['indigestion', 'dyspepsia', 'poor digestion', 'heavy stomach', 'bloating after eating', 'food not digesting', 'sluggish digestion', 'mandagni'],
    category: 'digestive',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 7, vata: 5, pitta: 2 },
    srotasInvolved: ['annavaha'],
    dhatuInvolved: ['rasa'],
  },
  {
    id: 'dig_003',
    name: 'Nausea / Vomiting',
    synonyms: ['nausea', 'vomiting', 'throwing up', 'sick to stomach', 'queasy', 'retching', 'emesis', 'vamana'],
    category: 'digestive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 8, kapha: 4, vata: 3 },
    srotasInvolved: ['annavaha', 'udakavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'dig_004',
    name: 'Loss of Appetite',
    synonyms: ['loss of appetite', 'anorexia', 'no hunger', 'poor appetite', 'don\'t feel like eating', 'aversion to food', 'aruci'],
    category: 'digestive',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 6, vata: 5, pitta: 2 },
    srotasInvolved: ['annavaha'],
    dhatuInvolved: ['rasa'],
  },
  {
    id: 'dig_005',
    name: 'Excessive Hunger',
    synonyms: ['excessive hunger', 'polyphagia', 'always hungry', 'constant hunger', 'excess appetite', 'ati kshudha'],
    category: 'digestive',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 7, vata: 4 },
    srotasInvolved: ['annavaha'],
    dhatuInvolved: ['rasa', 'medas'],
  },
  {
    id: 'dig_006',
    name: 'Abdominal Pain / Colic',
    synonyms: ['abdominal pain', 'stomach pain', 'belly pain', 'tummy ache', 'colic', 'cramping', 'gut pain', 'intestinal pain', 'udara shula'],
    category: 'digestive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 9, pitta: 3 },
    srotasInvolved: ['annavaha', 'purishavaha'],
    dhatuInvolved: ['mamsa', 'majja'],
  },
  {
    id: 'dig_007',
    name: 'Bloating / Distension',
    synonyms: ['bloating', 'distension', 'swollen abdomen', 'fullness', 'gas', 'flatulence', 'tympanites', 'admana'],
    category: 'digestive',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 8, kapha: 3 },
    srotasInvolved: ['annavaha', 'purishavaha'],
    dhatuInvolved: ['mamsa'],
  },
  {
    id: 'dig_008',
    name: 'Constipation',
    synonyms: ['constipation', 'hard stool', 'difficulty passing stool', 'infrequent bowel', 'less than 3 per week', 'straining', 'vibandha'],
    category: 'digestive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 9, kapha: 2 },
    srotasInvolved: ['purishavaha'],
    dhatuInvolved: ['mamsa', 'medas'],
  },
  {
    id: 'dig_009',
    name: 'Diarrhea / Loose Stools',
    synonyms: ['diarrhea', 'loose stools', 'watery stool', 'frequent bowel', 'dysentery', 'loose motion', 'atisara'],
    category: 'digestive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 7, vata: 6, kapha: 2 },
    srotasInvolved: ['purishavaha', 'udakavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'dig_010',
    name: 'Mucus in Stool',
    synonyms: ['mucus in stool', 'slimy stool', 'phlegm in stool', 'kapha in stool', 'picchila mala'],
    category: 'digestive',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 8, vata: 2 },
    srotasInvolved: ['purishavaha'],
    dhatuInvolved: ['rasa', 'mamsa'],
  },
  {
    id: 'dig_011',
    name: 'Blood in Stool',
    synonyms: ['blood in stool', 'rectal bleeding', 'bloody stool', 'hematochezia', 'melena', 'black tarry stool', 'rakta mala'],
    category: 'digestive',
    severity: 'severe',
    duration: '',
    doshaIndication: { pitta: 9, vata: 3 },
    srotasInvolved: ['purishavaha', 'raktavaha'],
    dhatuInvolved: ['rakta', 'mamsa'],
  },
  {
    id: 'dig_012',
    name: 'Hemorrhoids / Piles',
    synonyms: ['hemorrhoids', 'piles', 'arsha', 'rectal mass', 'anal lump', 'bleeding piles'],
    category: 'digestive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 6, vata: 5, kapha: 4 },
    srotasInvolved: ['purishavaha', 'raktavaha'],
    dhatuInvolved: ['mamsa', 'rakta'],
  },

  // RESPIRATORY SYSTEM
  {
    id: 'resp_001',
    name: 'Cough (Dry)',
    synonyms: ['dry cough', 'non-productive cough', 'tickly cough', 'hacking cough', 'irritative cough', 'shushka kasa'],
    category: 'respiratory',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 8, pitta: 3 },
    srotasInvolved: ['pranavaha'],
    dhatuInvolved: ['rasa', 'mamsa'],
  },
  {
    id: 'resp_002',
    name: 'Cough (Productive / Wet)',
    synonyms: ['wet cough', 'productive cough', 'phlegm cough', 'chesty cough', 'mucus cough', 'expectoration', 'sa kasa', 'kapha kasa'],
    category: 'respiratory',
    severity: 'moderate',
    duration: '',
    doshaIndication: { kapha: 9, pitta: 2 },
    srotasInvolved: ['pranavaha', 'udakavaha'],
    dhatuInvolved: ['rasa', 'mamsa'],
  },
  {
    id: 'resp_003',
    name: 'Shortness of Breath / Dyspnea',
    synonyms: ['shortness of breath', 'dyspnea', 'breathlessness', 'difficulty breathing', 'can\'t breathe', 'air hunger', 'shwasa'],
    category: 'respiratory',
    severity: 'severe',
    duration: '',
    doshaIndication: { vata: 7, kapha: 6, pitta: 2 },
    srotasInvolved: ['pranavaha', 'raktavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa'],
  },
  {
    id: 'resp_004',
    name: 'Wheezing',
    synonyms: ['wheezing', 'whistling breath', 'noisy breathing', 'bronchospasm', 'ghurghuraka'],
    category: 'respiratory',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 7, kapha: 6 },
    srotasInvolved: ['pranavaha'],
    dhatuInvolved: ['mamsa', 'majja'],
  },
  {
    id: 'resp_005',
    name: 'Runny Nose / Rhinorrhea',
    synonyms: ['runny nose', 'rhinorrhea', 'nasal discharge', 'watery nose', 'nasa srava', 'pratishyaya'],
    category: 'respiratory',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 8, vata: 3 },
    srotasInvolved: ['pranavaha', 'udakavaha'],
    dhatuInvolved: ['rasa'],
  },
  {
    id: 'resp_006',
    name: 'Nasal Congestion / Blocked Nose',
    synonyms: ['blocked nose', 'nasal congestion', 'stuffy nose', 'can\'t breathe through nose', 'nasa avarodha'],
    category: 'respiratory',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 8, vata: 2 },
    srotasInvolved: ['pranavaha'],
    dhatuInvolved: ['mamsa'],
  },
  {
    id: 'resp_007',
    name: 'Sneezing',
    synonyms: ['sneezing', 'sternutation', 'kshavathu'],
    category: 'respiratory',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 6, kapha: 5 },
    srotasInvolved: ['pranavaha'],
    dhatuInvolved: ['mamsa'],
  },
  {
    id: 'resp_008',
    name: 'Sore Throat',
    synonyms: ['sore throat', 'throat pain', 'pharyngitis', 'scratchy throat', 'kanta shula', 'gala baithna'],
    category: 'respiratory',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 7, vata: 4, kapha: 2 },
    srotasInvolved: ['pranavaha', 'annavaha'],
    dhatuInvolved: ['mamsa', 'rakta'],
  },
  {
    id: 'resp_009',
    name: 'Hoarseness / Voice Change',
    synonyms: ['hoarseness', 'voice change', 'raspy voice', 'loss of voice', 'dysphonia', 'swarabheda'],
    category: 'respiratory',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 7, pitta: 3 },
    srotasInvolved: ['pranavaha'],
    dhatuInvolved: ['mamsa', 'majja'],
  },
  {
    id: 'resp_010',
    name: 'Chest Pain / Tightness',
    synonyms: ['chest pain', 'chest tightness', 'chest discomfort', 'angina', 'heart pain', 'ura shula', 'hridaya peeda'],
    category: 'respiratory',
    severity: 'severe',
    duration: '',
    doshaIndication: { vata: 6, pitta: 5, kapha: 4 },
    srotasInvolved: ['pranavaha', 'raktavaha'],
    dhatuInvolved: ['mamsa', 'rakta', 'majja'],
  },

  // CARDIOVASCULAR
  {
    id: 'card_001',
    name: 'Palpitations',
    synonyms: ['palpitations', 'heart racing', 'heart pounding', 'irregular heartbeat', 'fluttering', 'hridaya spandana'],
    category: 'cardiovascular',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 8, pitta: 4 },
    srotasInvolved: ['raktavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'majja'],
  },
  {
    id: 'card_002',
    name: 'High Blood Pressure',
    synonyms: ['high blood pressure', 'hypertension', 'high bp', 'raised blood pressure', 'raktachapa'],
    category: 'cardiovascular',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 6, vata: 5, kapha: 4 },
    srotasInvolved: ['raktavaha'],
    dhatuInvolved: ['rakta', 'medas'],
  },
  {
    id: 'card_003',
    name: 'Low Blood Pressure',
    synonyms: ['low blood pressure', 'hypotension', 'low bp', 'dizziness on standing', 'orthostatic hypotension'],
    category: 'cardiovascular',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 7, pitta: 2, kapha: 3 },
    srotasInvolved: ['raktavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'card_004',
    name: 'Cold Hands and Feet',
    synonyms: ['cold hands', 'cold feet', 'cold extremities', 'poor circulation', 'shita hasta pada'],
    category: 'cardiovascular',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 7, kapha: 4 },
    srotasInvolved: ['raktavaha'],
    dhatuInvolved: ['rasa', 'mamsa'],
  },
  {
    id: 'card_005',
    name: 'Swelling / Edema',
    synonyms: ['swelling', 'edema', 'puffy', 'water retention', 'shotha', 'swollen ankles', 'swollen legs'],
    category: 'cardiovascular',
    severity: 'moderate',
    duration: '',
    doshaIndication: { kapha: 8, pitta: 2, vata: 2 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'mutravaha'],
    dhatuInvolved: ['rasa', 'medas'],
  },

  // NERVOUS SYSTEM
  {
    id: 'nerv_001',
    name: 'Headache (Tension)',
    synonyms: ['tension headache', 'band-like headache', 'pressure headache', 'stress headache', 'shirah shula vataja'],
    category: 'nervous',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 8, pitta: 2 },
    srotasInvolved: ['pranavaha', 'raktavaha'],
    dhatuInvolved: ['majja', 'mamsa'],
  },
  {
    id: 'nerv_002',
    name: 'Migraine',
    synonyms: ['migraine', 'one-sided headache', 'throbbing headache', 'headache with nausea', 'visual aura', 'ardhavabhedaka'],
    category: 'nervous',
    severity: 'severe',
    duration: '',
    doshaIndication: { pitta: 8, vata: 6 },
    srotasInvolved: ['pranavaha', 'raktavaha'],
    dhatuInvolved: ['majja', 'rakta'],
  },
  {
    id: 'nerv_003',
    name: 'Dizziness / Vertigo',
    synonyms: ['dizziness', 'vertigo', 'spinning sensation', 'lightheaded', 'giddiness', 'bhrama'],
    category: 'nervous',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 7, pitta: 4 },
    srotasInvolved: ['pranavaha', 'raktavaha'],
    dhatuInvolved: ['majja', 'rasa'],
  },
  {
    id: 'nerv_004',
    name: 'Insomnia / Sleep Disturbance',
    synonyms: ['insomnia', 'can\'t sleep', 'difficulty sleeping', 'waking up at night', 'poor sleep', 'anidra', 'nidranasha'],
    category: 'nervous',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 9, pitta: 3 },
    srotasInvolved: ['pranavaha', 'manovaha'],
    dhatuInvolved: ['majja', 'shukra'],
  },
  {
    id: 'nerv_005',
    name: 'Excessive Sleep / Drowsiness',
    synonyms: ['excessive sleep', 'hypersomnia', 'always sleepy', 'daytime sleepiness', 'ati nidra', 'tandra'],
    category: 'nervous',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 8, vata: 2 },
    srotasInvolved: ['manovaha'],
    dhatuInvolved: ['majja'],
  },
  {
    id: 'nerv_006',
    name: 'Anxiety / Nervousness',
    synonyms: ['anxiety', 'nervousness', 'worry', 'panic', 'restlessness', 'fear', 'chinta', 'bhaya'],
    category: 'nervous',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 9, pitta: 3 },
    srotasInvolved: ['manovaha', 'pranavaha'],
    dhatuInvolved: ['majja', 'rasa'],
  },
  {
    id: 'nerv_007',
    name: 'Depression / Low Mood',
    synonyms: ['depression', 'low mood', 'sadness', 'hopelessness', 'no interest', 'vishada', 'mano avasada'],
    category: 'nervous',
    severity: 'moderate',
    duration: '',
    doshaIndication: { kapha: 7, vata: 5 },
    srotasInvolved: ['manovaha'],
    dhatuInvolved: ['majja', 'shukra'],
  },
  {
    id: 'nerv_008',
    name: 'Memory Problems / Brain Fog',
    synonyms: ['memory loss', 'forgetfulness', 'brain fog', 'can\'t concentrate', 'poor focus', 'smriti bhramsha', 'buddhi vibhrama'],
    category: 'nervous',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 7, kapha: 4 },
    srotasInvolved: ['manovaha'],
    dhatuInvolved: ['majja'],
  },
  {
    id: 'nerv_009',
    name: 'Tremors / Shaking',
    synonyms: ['tremors', 'shaking', 'hands shaking', 'trembling', 'kampavata', 'vepathu'],
    category: 'nervous',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 9, pitta: 2 },
    srotasInvolved: ['pranavaha', 'mamsavaha'],
    dhatuInvolved: ['majja', 'mamsa'],
  },
  {
    id: 'nerv_010',
    name: 'Numbness / Tingling',
    synonyms: ['numbness', 'tingling', 'pins and needles', 'paresthesia', 'loss of sensation', 'supti', 'toda'],
    category: 'nervous',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 9, pitta: 2 },
    srotasInvolved: ['pranavaha', 'mamsavaha'],
    dhatuInvolved: ['majja', 'mamsa', 'asthi'],
  },

  // MUSCULOSKELETAL
  {
    id: 'msk_001',
    name: 'Joint Pain (Vata Type)',
    synonyms: ['joint pain', 'arthralgia', 'aching joints', 'cracking joints', 'stiff joints', 'sandhi shula', 'vata rakta'],
    category: 'musculoskeletal',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 9, pitta: 2 },
    srotasInvolved: ['mamsavaha', 'asthivaha'],
    dhatuInvolved: ['mamsa', 'asthi', 'majja'],
  },
  {
    id: 'msk_002',
    name: 'Joint Pain (Pitta Type - Inflammatory)',
    synonyms: ['swollen joints', 'hot joints', 'red joints', 'inflammatory arthritis', 'burning joint pain', 'amavata pittaja'],
    category: 'musculoskeletal',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 8, vata: 3, kapha: 2 },
    srotasInvolved: ['mamsavaha', 'asthivaha', 'raktavaha'],
    dhatuInvolved: ['mamsa', 'asthi', 'rakta'],
  },
  {
    id: 'msk_003',
    name: 'Joint Stiffness (Kapha Type)',
    synonyms: ['stiff joints', 'morning stiffness', 'heavy joints', 'limited movement', 'sandhi stambha', 'amavata kaphaja'],
    category: 'musculoskeletal',
    severity: 'moderate',
    duration: '',
    doshaIndication: { kapha: 8, vata: 3 },
    srotasInvolved: ['mamsavaha', 'asthivaha', 'medovaha'],
    dhatuInvolved: ['mamsa', 'asthi', 'medas'],
  },
  {
    id: 'msk_004',
    name: 'Muscle Pain / Cramps',
    synonyms: ['muscle pain', 'myalgia', 'cramps', 'muscle spasm', 'charley horse', 'mamsa peeda', 'kshudra shula'],
    category: 'musculoskeletal',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 8, pitta: 3 },
    srotasInvolved: ['mamsavaha'],
    dhatuInvolved: ['mamsa', 'majja'],
  },
  {
    id: 'msk_005',
    name: 'Back Pain',
    synonyms: ['back pain', 'lower back pain', 'lumbago', 'sciatica', 'kati shula', 'gridhrasi'],
    category: 'musculoskeletal',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 8, kapha: 3 },
    srotasInvolved: ['mamsavaha', 'asthivaha', 'majjavaha'],
    dhatuInvolved: ['mamsa', 'asthi', 'majja'],
  },
  {
    id: 'msk_006',
    name: 'Neck Pain / Stiffness',
    synonyms: ['neck pain', 'stiff neck', 'cervical pain', 'cervical spondylosis', 'greeva shula', 'greeva stambha'],
    category: 'musculoskeletal',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 7, kapha: 4 },
    srotasInvolved: ['mamsavaha', 'asthivaha', 'majjavaha'],
    dhatuInvolved: ['mamsa', 'asthi', 'majja'],
  },
  {
    id: 'msk_007',
    name: 'Muscle Weakness',
    synonyms: ['muscle weakness', 'weakness', 'fatigue', 'can\'t lift', 'mamsa kshaya', 'bala kshaya'],
    category: 'musculoskeletal',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 6, kapha: 4, pitta: 3 },
    srotasInvolved: ['mamsavaha', 'majjavaha'],
    dhatuInvolved: ['mamsa', 'majja', 'shukra'],
  },
  {
    id: 'msk_008',
    name: 'Bone Pain',
    synonyms: ['bone pain', 'deep aching', 'asthi shula', 'bone tenderness'],
    category: 'musculoskeletal',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 8, pitta: 3 },
    srotasInvolved: ['asthivaha', 'majjavaha'],
    dhatuInvolved: ['asthi', 'majja'],
  },

  // SKIN
  {
    id: 'skin_001',
    name: 'Dry Skin',
    synonyms: ['dry skin', 'rough skin', 'flaky skin', 'scaling', 'xerosis', 'ruksha twak', 'khara twak'],
    category: 'skin',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 9, pitta: 2 },
    srotasInvolved: ['rasavaha', 'mamsavaha'],
    dhatuInvolved: ['rasa', 'mamsa'],
  },
  {
    id: 'skin_002',
    name: 'Oily / Greasy Skin',
    synonyms: ['oily skin', 'greasy skin', 'shiny skin', 'seborrhea', 'snigdha twak', 'picchila twak'],
    category: 'skin',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 8, pitta: 3 },
    srotasInvolved: ['rasavaha', 'mamsavaha', 'medovaha'],
    dhatuInvolved: ['rasa', 'mamsa', 'medas'],
  },
  {
    id: 'skin_003',
    name: 'Rash / Eruption',
    synonyms: ['rash', 'skin eruption', 'red spots', 'skin rash', 'twak sphota', 'kandu', 'dadru'],
    category: 'skin',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 7, kapha: 4, vata: 3 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'mamsavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa'],
  },
  {
    id: 'skin_004',
    name: 'Itching',
    synonyms: ['itching', 'pruritus', 'scratch', 'kandu', 'twak kandu'],
    category: 'skin',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 6, pitta: 5, vata: 4 },
    srotasInvolved: ['rasavaha', 'raktavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa'],
  },
  {
    id: 'skin_005',
    name: 'Burning Sensation Skin',
    synonyms: ['burning skin', 'burning sensation', 'heat in skin', 'daha', 'twak daha'],
    category: 'skin',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 9, vata: 2 },
    srotasInvolved: ['rasavaha', 'raktavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'skin_006',
    name: 'Acne / Pimples',
    synonyms: ['acne', 'pimples', 'zits', 'breakouts', 'yauvan pidika', 'mukha dooshika'],
    category: 'skin',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 7, kapha: 6, vata: 2 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'mamsavaha', 'medovaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa', 'medas'],
  },
  {
    id: 'skin_007',
    name: 'Psoriasis / Scaly Patches',
    synonyms: ['psoriasis', 'scaly patches', 'silver scales', 'plaques', 'kitibha', 'ekakushtha'],
    category: 'skin',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 6, kapha: 6, pitta: 5 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'mamsavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa'],
  },
  {
    id: 'skin_008',
    name: 'Eczema / Dermatitis',
    synonyms: ['eczema', 'dermatitis', 'atopic dermatitis', 'allergic skin', 'vicharchika', 'shudra kushtha'],
    category: 'skin',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 6, kapha: 5, vata: 4 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'mamsavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa'],
  },
  {
    id: 'skin_009',
    name: 'Hyperpigmentation / Dark Spots',
    synonyms: ['dark spots', 'hyperpigmentation', 'melasma', 'uneven skin tone', 'vyanga', 'neelika'],
    category: 'skin',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 8, vata: 3 },
    srotasInvolved: ['rasavaha', 'raktavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'skin_010',
    name: 'Hair Loss / Premature Graying',
    synonyms: ['hair loss', 'balding', 'alopecia', 'premature graying', 'greying hair', 'khalitya', 'palitya'],
    category: 'skin',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 7, vata: 5 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'mamsavaha', 'asthivaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa', 'asthi'],
  },

  // URINARY
  {
    id: 'urin_001',
    name: 'Frequent Urination',
    synonyms: ['frequent urination', 'peeing often', 'urinary frequency', 'bahu mutrata', 'atipravritti mutra'],
    category: 'urinary',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 5, pitta: 4, kapha: 5 },
    srotasInvolved: ['mutravaha', 'udakavaha'],
    dhatuInvolved: ['rasa', 'medas'],
  },
  {
    id: 'urin_002',
    name: 'Burning Urination',
    synonyms: ['burning urination', 'dysuria', 'painful urination', 'mutra daha', 'krichra mutra'],
    category: 'urinary',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 9, vata: 3 },
    srotasInvolved: ['mutravaha', 'raktavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'urin_003',
    name: 'Difficulty Urinating / Retention',
    synonyms: ['difficulty urinating', 'urinary retention', 'can\'t pee', 'straining to urinate', 'mutra krichrata', 'mutraghata'],
    category: 'urinary',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 8, kapha: 4 },
    srotasInvolved: ['mutravaha'],
    dhatuInvolved: ['mamsa', 'medas'],
  },
  {
    id: 'urin_004',
    name: 'Blood in Urine',
    synonyms: ['blood in urine', 'hematuria', 'red urine', 'pink urine', 'rakta mutra'],
    category: 'urinary',
    severity: 'severe',
    duration: '',
    doshaIndication: { pitta: 9, vata: 3 },
    srotasInvolved: ['mutravaha', 'raktavaha'],
    dhatuInvolved: ['rakta', 'mamsa'],
  },
  {
    id: 'urin_005',
    name: 'Cloudy / Foul-smelling Urine',
    synonyms: ['cloudy urine', 'foul urine', 'smelly urine', 'turbid urine', 'mutra dourgandhya', 'mutra avilata'],
    category: 'urinary',
    severity: 'moderate',
    duration: '',
    doshaIndication: { kapha: 6, pitta: 5, vata: 3 },
    srotasInvolved: ['mutravaha', 'udakavaha'],
    dhatuInvolved: ['rasa', 'mamsa'],
  },
  {
    id: 'urin_006',
    name: 'Incontinence / Leakage',
    synonyms: ['urinary incontinence', 'leaking urine', 'can\'t hold urine', 'stress incontinence', 'mutra vega'],
    category: 'urinary',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 7, kapha: 4 },
    srotasInvolved: ['mutravaha', 'mamsavaha'],
    dhatuInvolved: ['mamsa', 'medas'],
  },

  // REPRODUCTIVE (Female)
  {
    id: 'repr_f_001',
    name: 'Irregular Periods',
    synonyms: ['irregular periods', 'irregular menstruation', 'missed periods', 'oligomenorrhea', 'artava dushti', 'anartava'],
    category: 'reproductive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 6, pitta: 4, kapha: 4 },
    srotasInvolved: ['artavavaha', 'rasavaha', 'raktavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'shukra'],
  },
  {
    id: 'repr_f_002',
    name: 'Heavy Menstrual Bleeding',
    synonyms: ['heavy periods', 'menorrhagia', 'excessive bleeding', 'flooding', 'ati artava', 'asrigdara'],
    category: 'reproductive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 8, vata: 3 },
    srotasInvolved: ['artavavaha', 'raktavaha'],
    dhatuInvolved: ['rakta', 'rasa'],
  },
  {
    id: 'repr_f_003',
    name: 'Painful Periods / Cramps',
    synonyms: ['painful periods', 'menstrual cramps', 'dysmenorrhea', 'period pain', 'kasta artava', 'udavartini'],
    category: 'reproductive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 8, pitta: 3 },
    srotasInvolved: ['artavavaha', 'mamsavaha', 'raktavaha'],
    dhatuInvolved: ['mamsa', 'rakta', 'rasa'],
  },
  {
    id: 'repr_f_004',
    name: 'PMS / Mood Swings Before Period',
    synonyms: ['pms', 'premenstrual syndrome', 'mood swings before period', 'irritability before period', 'bloating before period'],
    category: 'reproductive',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 5, vata: 5, kapha: 4 },
    srotasInvolved: ['artavavaha', 'manovaha', 'rasavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'majja'],
  },
  {
    id: 'repr_f_005',
    name: 'Vaginal Discharge / Itching',
    synonyms: ['vaginal discharge', 'leucorrhea', 'white discharge', 'vaginal itching', 'shweta pradara', 'upadamsha'],
    category: 'reproductive',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 7, pitta: 4 },
    srotasInvolved: ['artavavaha', 'mutravaha', 'rasavaha'],
    dhatuInvolved: ['rasa', 'mamsa'],
  },

  // REPRODUCTIVE (Male)
  {
    id: 'repr_m_001',
    name: 'Low Libido / Sexual Weakness',
    synonyms: ['low libido', 'low sex drive', 'erectile dysfunction', 'premature ejaculation', 'sexual weakness', 'klaibya', 'shukra kshaya'],
    category: 'reproductive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 6, kapha: 5, pitta: 3 },
    srotasInvolved: ['shukravaha', 'majjavaha'],
    dhatuInvolved: ['shukra', 'majja', 'mamsa'],
  },
  {
    id: 'repr_m_002',
    name: 'Prostate Issues',
    synonyms: ['prostate enlargement', 'bph', 'difficulty urinating male', 'frequent urination night', 'mootrashmari', 'asthila'],
    category: 'reproductive',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 5, kapha: 6, pitta: 3 },
    srotasInvolved: ['mutravaha', 'shukravaha', 'mamsavaha'],
    dhatuInvolved: ['mamsa', 'medas', 'shukra'],
  },

  // GENERAL / CONSTITUTIONAL
  {
    id: 'gen_001',
    name: 'Fatigue / Exhaustion',
    synonyms: ['fatigue', 'exhaustion', 'tired all the time', 'no energy', 'lethargy', 'malaise', 'klama', 'shrama'],
    category: 'general',
    severity: 'moderate',
    duration: '',
    doshaIndication: { kapha: 5, vata: 5, pitta: 4 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'mamsavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa', 'shukra'],
  },
  {
    id: 'gen_002',
    name: 'Weight Gain (Unexplained)',
    synonyms: ['weight gain', 'gaining weight', 'obesity', 'overweight', 'sthoulya', 'medoroga'],
    category: 'general',
    severity: 'mild',
    duration: '',
    doshaIndication: { kapha: 8, vata: 2, pitta: 2 },
    srotasInvolved: ['medovaha', 'rasavaha'],
    dhatuInvolved: ['medas', 'mamsa'],
  },
  {
    id: 'gen_003',
    name: 'Weight Loss (Unexplained)',
    synonyms: ['weight loss', 'losing weight', 'emaciation', 'wasting', 'karshya', 'shosha'],
    category: 'general',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 8, pitta: 4 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'mamsavaha', 'medovaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa', 'medas'],
  },
  {
    id: 'gen_004',
    name: 'Excessive Thirst',
    synonyms: ['excessive thirst', 'polydipsia', 'always thirsty', 'dry mouth', 'trishna', 'pipasa'],
    category: 'general',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 7, vata: 5 },
    srotasInvolved: ['udakavaha', 'rasavaha'],
    dhatuInvolved: ['rasa'],
  },
  {
    id: 'gen_005',
    name: 'Excessive Sweating',
    synonyms: ['excessive sweating', 'hyperhidrosis', 'night sweats', 'sweating a lot', 'ati sweda', 'sweda bahulyata'],
    category: 'general',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 7, kapha: 3, vata: 2 },
    srotasInvolved: ['svedavaha', 'rasavaha'],
    dhatuInvolved: ['rasa', 'medas'],
  },
  {
    id: 'gen_006',
    name: 'Fever / High Temperature',
    synonyms: ['fever', 'high temperature', 'pyrexia', 'jwara', 'santapa'],
    category: 'general',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 9, vata: 3, kapha: 2 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'svedavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'gen_007',
    name: 'Chills / Feeling Cold',
    synonyms: ['chills', 'feeling cold', 'cold intolerance', 'shivering', 'shita', 'hima'],
    category: 'general',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 7, kapha: 5 },
    srotasInvolved: ['rasavaha', 'raktavaha'],
    dhatuInvolved: ['rasa', 'rakta'],
  },
  {
    id: 'gen_008',
    name: 'Allergies / Hypersensitivity',
    synonyms: ['allergies', 'allergic reactions', 'hypersensitivity', 'atopy', 'satmya viruddha', 'asatmya'],
    category: 'general',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 5, vata: 5, kapha: 4 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'pranavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'mamsa'],
  },

  // EYE
  {
    id: 'eye_001',
    name: 'Dry Eyes',
    synonyms: ['dry eyes', 'gritty eyes', 'eye irritation', 'shushka akshi', 'ruksha netra'],
    category: 'eye',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 8, pitta: 3 },
    srotasInvolved: ['rasavaha', 'mamsavaha'],
    dhatuInvolved: ['rasa', 'mamsa'],
  },
  {
    id: 'eye_002',
    name: 'Red / Bloodshot Eyes',
    synonyms: ['red eyes', 'bloodshot eyes', 'pink eye', 'conjunctivitis', 'rakta netra', 'abhishyanda'],
    category: 'eye',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 8, kapha: 3 },
    srotasInvolved: ['raktavaha', 'mamsavaha'],
    dhatuInvolved: ['rakta', 'mamsa'],
  },
  {
    id: 'eye_003',
    name: 'Blurred Vision',
    synonyms: ['blurred vision', 'blurry vision', 'vision problems', 'can\'t see clearly', 'timira', 'drishti dosha'],
    category: 'eye',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 5, pitta: 5, kapha: 4 },
    srotasInvolved: ['rasavaha', 'raktavaha', 'majjavaha'],
    dhatuInvolved: ['rasa', 'rakta', 'majja'],
  },
  {
    id: 'eye_004',
    name: 'Eye Pain / Strain',
    synonyms: ['eye pain', 'eye strain', 'tired eyes', 'computer vision syndrome', 'akshi shula', 'netra peeda'],
    category: 'eye',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 6, pitta: 5 },
    srotasInvolved: ['pranavaha', 'mamsavaha'],
    dhatuInvolved: ['mamsa', 'majja'],
  },

  // EAR
  {
    id: 'ear_001',
    name: 'Ear Pain',
    synonyms: ['ear pain', 'earache', 'otalgia', 'karna shula', 'karna roga'],
    category: 'ear',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 6, pitta: 5, kapha: 3 },
    srotasInvolved: ['pranavaha', 'mamsavaha'],
    dhatuInvolved: ['mamsa', 'majja'],
  },
  {
    id: 'ear_002',
    name: 'Tinnitus / Ringing in Ears',
    synonyms: ['tinnitus', 'ringing in ears', 'buzzing ears', 'karna nada', 'karnakshweda'],
    category: 'ear',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 9, pitta: 2 },
    srotasInvolved: ['pranavaha', 'majjavaha'],
    dhatuInvolved: ['majja', 'mamsa'],
  },
  {
    id: 'ear_003',
    name: 'Hearing Loss',
    synonyms: ['hearing loss', 'deafness', 'hard of hearing', 'badhirya', 'karna badhirya'],
    category: 'ear',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 7, kapha: 4 },
    srotasInvolved: ['pranavaha', 'majjavaha'],
    dhatuInvolved: ['majja', 'mamsa'],
  },

  // NOSE
  {
    id: 'nose_001',
    name: 'Nosebleed',
    synonyms: ['nosebleed', 'epistaxis', 'bleeding nose', 'nasa rakta', 'raktakshaya'],
    category: 'nose',
    severity: 'moderate',
    duration: '',
    doshaIndication: { pitta: 8, vata: 4 },
    srotasInvolved: ['raktavaha', 'pranavaha'],
    dhatuInvolved: ['rakta', 'mamsa'],
  },
  {
    id: 'nose_002',
    name: 'Loss of Smell',
    synonyms: ['loss of smell', 'anosmia', 'can\'t smell', 'ghrana nasha', 'ghrana upaghata'],
    category: 'nose',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 5, kapha: 6 },
    srotasInvolved: ['pranavaha', 'majjavaha'],
    dhatuInvolved: ['majja', 'mamsa'],
  },

  // THROAT
  {
    id: 'throat_001',
    name: 'Throat Irritation / Dry Throat',
    synonyms: ['throat irritation', 'dry throat', 'tickle in throat', 'kanta kandu', 'kanta shushkata'],
    category: 'throat',
    severity: 'mild',
    duration: '',
    doshaIndication: { vata: 6, pitta: 4 },
    srotasInvolved: ['pranavaha', 'annavaha'],
    dhatuInvolved: ['mamsa', 'rasa'],
  },
  {
    id: 'throat_002',
    name: 'Difficulty Swallowing',
    synonyms: ['difficulty swallowing', 'dysphagia', 'food stuck', 'painful swallowing', 'kanta graha', 'krichra gilana'],
    category: 'throat',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 5, kapha: 5, pitta: 4 },
    srotasInvolved: ['annavaha', 'pranavaha'],
    dhatuInvolved: ['mamsa', 'rasa'],
  },

  // MENTAL
  {
    id: 'mental_001',
    name: 'Irritability / Anger',
    synonyms: ['irritability', 'anger', 'short temper', 'easily annoyed', 'krodha', 'amarsha'],
    category: 'mental',
    severity: 'mild',
    duration: '',
    doshaIndication: { pitta: 9, vata: 3 },
    srotasInvolved: ['manovaha', 'raktavaha'],
    dhatuInvolved: ['majja', 'rakta'],
  },
  {
    id: 'mental_002',
    name: 'Mood Swings',
    synonyms: ['mood swings', 'emotional instability', 'up and down mood', 'mano vikara', 'manas dosha'],
    category: 'mental',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 6, pitta: 5, kapha: 3 },
    srotasInvolved: ['manovaha', 'rasavaha'],
    dhatuInvolved: ['majja', 'rasa'],
  },
  {
    id: 'mental_003',
    name: 'Lack of Motivation / Apathy',
    synonyms: ['lack of motivation', 'apathy', 'no drive', 'don\'t care', 'vishada', 'udasinata'],
    category: 'mental',
    severity: 'moderate',
    duration: '',
    doshaIndication: { kapha: 8, vata: 3 },
    srotasInvolved: ['manovaha', 'shukravaha'],
    dhatuInvolved: ['majja', 'shukra'],
  },
  {
    id: 'mental_004',
    name: 'Overthinking / Racing Thoughts',
    synonyms: ['overthinking', 'racing thoughts', 'can\'t stop thinking', 'worry', 'chinta', 'ati chintana'],
    category: 'mental',
    severity: 'moderate',
    duration: '',
    doshaIndication: { vata: 9, pitta: 3 },
    srotasInvolved: ['manovaha', 'pranavaha'],
    dhatuInvolved: ['majja', 'rasa'],
  },
];

// ============================================================================
// SYMPTOM CLUSTERS (Ayurvedic Pattern Recognition)
// ============================================================================

export const SYMPTOM_CLUSTERS: SymptomCluster[] = [
  {
    name: 'Amavata (Rheumatoid Arthritis Pattern)',
    symptoms: ['msk_002', 'msk_003', 'gen_001', 'dig_002', 'skin_003'],
    doshaPattern: { vata: 6, kapha: 5, pitta: 4 },
    likelyConditions: ['Rheumatoid Arthritis', 'Amavata', 'Inflammatory Arthritis'],
  },
  {
    name: 'Amlapitta (Hyperacidity/GERD Pattern)',
    symptoms: ['dig_001', 'dig_003', 'dig_006', 'gen_004', 'skin_009'],
    doshaPattern: { pitta: 8, vata: 3, kapha: 2 },
    likelyConditions: ['GERD', 'Hyperacidity', 'Amlapitta', 'Peptic Ulcer'],
  },
  {
    name: 'Grahani (IBS/Digestive Disorder Pattern)',
    symptoms: ['dig_002', 'dig_008', 'dig_009', 'dig_010', 'gen_001', 'nerv_006'],
    doshaPattern: { vata: 6, pitta: 4, kapha: 3 },
    likelyConditions: ['IBS', 'Grahani', 'Functional Dyspepsia'],
  },
  {
    name: 'Tamaka Shwasa (Asthma/COPD Pattern)',
    symptoms: ['resp_003', 'resp_004', 'resp_005', 'resp_006', 'gen_001'],
    doshaPattern: { vata: 5, kapha: 7, pitta: 2 },
    likelyConditions: ['Bronchial Asthma', 'COPD', 'Tamaka Shwasa'],
  },
  {
    name: 'Madhumeha (Diabetes Pattern)',
    symptoms: ['gen_004', 'urin_001', 'gen_001', 'gen_003', 'skin_001', 'eye_003'],
    doshaPattern: { kapha: 6, vata: 5, pitta: 4 },
    likelyConditions: ['Diabetes Mellitus', 'Madhumeha', 'Prameha'],
  },
  {
    name: 'Raktapitta (Bleeding Disorders Pattern)',
    symptoms: ['dig_011', 'resp_008', 'skin_009', 'urin_004', 'nose_001'],
    doshaPattern: { pitta: 9, vata: 3, kapha: 1 },
    likelyConditions: ['Bleeding Disorders', 'Raktapitta', 'Ulcerative Colitis'],
  },
  {
    name: 'Vatarakta (Gout Pattern)',
    symptoms: ['msk_001', 'msk_004', 'skin_005', 'urin_002', 'gen_005'],
    doshaPattern: { vata: 7, pitta: 6, kapha: 2 },
    likelyConditions: ['Gout', 'Vatarakta', 'Hyperuricemia'],
  },
  {
    name: 'Kaphaja Kasa (Productive Cough Pattern)',
    symptoms: ['resp_002', 'resp_005', 'resp_006', 'gen_005', 'dig_004'],
    doshaPattern: { kapha: 8, vata: 2, pitta: 2 },
    likelyConditions: ['Chronic Bronchitis', 'Kaphaja Kasa', 'Bronchiectasis'],
  },
  {
    name: 'Vataja Shiroroga (Vata Headache Pattern)',
    symptoms: ['nerv_001', 'nerv_003', 'nerv_004', 'nerv_010', 'gen_007'],
    doshaPattern: { vata: 8, pitta: 2, kapha: 2 },
    likelyConditions: ['Tension Headache', 'Vataja Shiroroga', 'Cervicogenic Headache'],
  },
  {
    name: 'Pittaja Shiroroga (Migraine Pattern)',
    symptoms: ['nerv_002', 'dig_003', 'eye_002', 'gen_004', 'mental_001'],
    doshaPattern: { pitta: 8, vata: 5, kapha: 1 },
    likelyConditions: ['Migraine', 'Pittaja Shiroroga', 'Cluster Headache'],
  },
  {
    name: 'Manovaha Srotas Dushti (Mental Health Pattern)',
    symptoms: ['nerv_004', 'nerv_006', 'nerv_007', 'mental_002', 'mental_004'],
    doshaPattern: { vata: 6, pitta: 4, kapha: 3 },
    likelyConditions: ['Anxiety Disorder', 'Depression', 'Insomnia', 'Manas Roga'],
  },
  {
    name: 'Kushtha (Chronic Skin Pattern)',
    symptoms: ['skin_007', 'skin_008', 'skin_004', 'skin_005', 'gen_001'],
    doshaPattern: { vata: 5, pitta: 5, kapha: 5 },
    likelyConditions: ['Psoriasis', 'Eczema', 'Chronic Dermatitis', 'Kushtha'],
  },
];

// ============================================================================
// FUZZY MATCHING & SEMANTIC SIMILARITY
// ============================================================================

/**
 * Calculate Levenshtein distance for fuzzy matching
 */
function levenshteinDistance(a: string, b: string): number {
  const matrix: number[][] = [];

  for (let i = 0; i <= b.length; i++) {
    matrix[i] = [i];
  }
  for (let j = 0; j <= a.length; j++) {
    matrix[0][j] = j;
  }

  for (let i = 1; i <= b.length; i++) {
    for (let j = 1; j <= a.length; j++) {
      if (b.charAt(i - 1) === a.charAt(j - 1)) {
        matrix[i][j] = matrix[i - 1][j - 1];
      } else {
        matrix[i][j] = Math.min(
          matrix[i - 1][j - 1] + 1, // substitution
          matrix[i][j - 1] + 1, // insertion
          matrix[i - 1][j] + 1 // deletion
        );
      }
    }
  }

  return matrix[b.length][a.length];
}

/**
 * Calculate similarity score (0-1)
 */
function similarityScore(a: string, b: string): number {
  const distance = levenshteinDistance(a.toLowerCase(), b.toLowerCase());
  const maxLen = Math.max(a.length, b.length);
  return maxLen === 0 ? 1 : 1 - distance / maxLen;
}

/**
 * Check if text contains symptom (substring, word boundary aware)
 */
function containsSymptom(text: string, symptom: string): boolean {
  const textLower = text.toLowerCase();
  const symptomLower = symptom.toLowerCase();

  // Direct substring
  if (textLower.includes(symptomLower)) return true;

  // Word boundary check
  const regex = new RegExp(`\\b${symptomLower.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'i');
  return regex.test(textLower);
}

/**
 * Semantic keyword matching for common variations
 */
const SEMANTIC_MAPPINGS: Record<string, string[]> = {
  'stomach': ['abdomen', 'belly', 'tummy', 'gut', 'digestive'],
  'pain': ['ache', 'hurt', 'sore', 'discomfort', 'tender'],
  'burning': ['fire', 'hot', 'heat', 'scalding', 'searing'],
  'cold': ['chilly', 'freezing', 'cool', 'frosty'],
  'swollen': ['puffy', 'enlarged', 'bloated', 'distended', 'inflamed'],
  'tired': ['fatigue', 'exhausted', 'weary', 'drained', 'lethargic'],
  'dizzy': ['lightheaded', 'giddy', 'faint', 'unsteady', 'vertigo'],
  'itchy': ['itching', 'pruritic', 'scratchy'],
  'nauseous': ['nausea', 'sick', 'queasy', 'vomiting'],
  'breath': ['breathing', 'respiration', 'air', 'oxygen'],
  'heart': ['cardiac', 'pulse', 'cardiovascular'],
  'head': ['skull', 'cranial', 'brain'],
  'joint': ['articulation', 'knee', 'elbow', 'shoulder', 'hip'],
  'muscle': ['muscular', 'flesh', 'tissue'],
  'skin': ['dermal', 'cutaneous', 'epidermis'],
  'urine': ['urination', 'pee', 'micturition', 'voiding'],
  'stool': ['feces', 'poop', 'bowel movement', 'defecation'],
  'period': ['menstruation', 'menses', 'monthly', 'cycle'],
  'sleep': ['rest', 'slumber', 'nap', 'insomnia'],
  'stress': ['tension', 'anxiety', 'pressure', 'worry'],
};

// ============================================================================
// MAIN RECOGNITION FUNCTION
// ============================================================================

export function recognizeSymptoms(inputText: string): ParsedSymptoms {
  const normalizedInput = inputText.toLowerCase().trim();
  const matches: SymptomMatch[] = [];
  const matchedSymptomIds = new Set<string>();
  const unmatched: string[] = [];

  // Split input into potential symptom phrases
  const phrases = splitIntoPhrases(normalizedInput);

  for (const phrase of phrases) {
    if (phrase.length < 3) continue;

    let bestMatch: SymptomMatch | null = null;
    let bestScore = 0;

    // Try exact/synonym matching first
    for (const symptom of SYMPTOM_DATABASE) {
      if (matchedSymptomIds.has(symptom.id)) continue;

      // Check exact name
      if (containsSymptom(phrase, symptom.name)) {
        bestMatch = {
          symptom,
          matchScore: 1.0,
          matchedBy: 'exact',
          matchedText: phrase,
        };
        bestScore = 1.0;
        break;
      }

      // Check synonyms
      for (const synonym of symptom.synonyms) {
        if (containsSymptom(phrase, synonym)) {
          bestMatch = {
            symptom,
            matchScore: 0.95,
            matchedBy: 'synonym',
            matchedText: phrase,
          };
          bestScore = 0.95;
          break;
        }
      }
      if (bestScore >= 0.95) break;

      // Fuzzy matching on name
      const nameScore = similarityScore(phrase, symptom.name.toLowerCase());
      if (nameScore > 0.8 && nameScore > bestScore) {
        bestMatch = {
          symptom,
          matchScore: nameScore,
          matchedBy: 'fuzzy',
          matchedText: phrase,
        };
        bestScore = nameScore;
      }

      // Fuzzy matching on synonyms
      for (const synonym of symptom.synonyms) {
        const synScore = similarityScore(phrase, synonym.toLowerCase());
        if (synScore > 0.8 && synScore > bestScore) {
          bestMatch = {
            symptom,
            matchScore: synScore * 0.9,
            matchedBy: 'fuzzy',
            matchedText: phrase,
          };
          bestScore = synScore * 0.9;
        }
      }
    }

    // Semantic expansion matching
    if (!bestMatch || bestMatch.matchScore < 0.7) {
      const semanticMatch = trySemanticMatching(phrase);
      if (semanticMatch && semanticMatch.matchScore > (bestMatch?.matchScore || 0)) {
        bestMatch = semanticMatch;
      }
    }

    if (bestMatch && bestMatch.matchScore >= 0.6) {
      matches.push(bestMatch);
      matchedSymptomIds.add(bestMatch.symptom.id);
    } else if (phrase.length > 4) {
      unmatched.push(phrase);
    }
  }

  // Detect clusters
  const clusters = detectClusters(matches);

  // Calculate overall confidence
  const confidence = calculateConfidence(matches, unmatched);

  return {
    originalText: inputText,
    matches,
    unmatched,
    clusters,
    confidence,
  };
}

/**
 * Split input text into meaningful phrases
 */
function splitIntoPhrases(text: string): string[] {
  // Split by common delimiters
  const delimiters = /[,;|]|\band\b|\bor\b|\bwith\b|\bplus\b|\balso\b/gi;
  const parts = text.split(delimiters);

  const phrases: string[] = [];

  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.length > 2) {
      phrases.push(trimmed);

      // Also add sub-phrases (e.g., "severe stomach pain" -> "stomach pain")
      const words = trimmed.split(/\s+/);
      if (words.length > 2) {
        for (let i = 0; i < words.length - 1; i++) {
          for (let j = i + 2; j <= words.length; j++) {
            const subPhrase = words.slice(i, j).join(' ');
            if (subPhrase.length > 3 && subPhrase !== trimmed) {
              phrases.push(subPhrase);
            }
          }
        }
      }
    }
  }

  return [...new Set(phrases)]; // deduplicate
}

/**
 * Try semantic keyword matching
 */
function trySemanticMatching(phrase: string): SymptomMatch | null {
  const words = phrase.toLowerCase().split(/\s+/);
  let bestMatch: SymptomMatch | null = null;
  let bestScore = 0;

  for (const symptom of SYMPTOM_DATABASE) {
    let score = 0;
    let matchedKeywords = 0;

    // Check symptom name keywords
    const symptomWords = symptom.name.toLowerCase().split(/\s+/);
    for (const sw of symptomWords) {
      for (const pw of words) {
        if (pw === sw) {
          score += 1;
          matchedKeywords++;
        } else if (SEMANTIC_MAPPINGS[sw]?.includes(pw) || SEMANTIC_MAPPINGS[pw]?.includes(sw)) {
          score += 0.7;
          matchedKeywords++;
        } else if (similarityScore(pw, sw) > 0.8) {
          score += 0.6;
        }
      }
    }

    // Check synonym keywords
    for (const synonym of symptom.synonyms) {
      const synWords = synonym.toLowerCase().split(/\s+/);
      for (const sw of synWords) {
        for (const pw of words) {
          if (pw === sw) {
            score += 0.8;
            matchedKeywords++;
          } else if (SEMANTIC_MAPPINGS[sw]?.includes(pw) || SEMANTIC_MAPPINGS[pw]?.includes(sw)) {
            score += 0.5;
          }
        }
      }
    }

    // Normalize by symptom complexity
    const normalizedScore = score / Math.max(symptomWords.length, 2);

    if (normalizedScore > 0.4 && matchedKeywords >= 1 && normalizedScore > bestScore) {
      bestScore = normalizedScore;
      bestMatch = {
        symptom,
        matchScore: Math.min(normalizedScore, 0.85),
        matchedBy: 'semantic',
        matchedText: phrase,
      };
    }
  }

  return bestMatch;
}

/**
 * Detect Ayurvedic symptom clusters
 */
function detectClusters(matches: SymptomMatch[]): DetectedCluster[] {
  const matchedIds = matches.map(m => m.symptom.id);
  const clusters: DetectedCluster[] = [];

  for (const cluster of SYMPTOM_CLUSTERS) {
    const matchedInCluster = cluster.symptoms.filter(id => matchedIds.includes(id));
    const clusterConfidence = matchedInCluster.length / cluster.symptoms.length;

    if (matchedInCluster.length >= 2 && clusterConfidence >= 0.3) {
      // Generate follow-up questions for missing symptoms
      const missingSymptoms = cluster.symptoms.filter(id => !matchedIds.includes(id));
      const suggestedQuestions = missingSymptoms.slice(0, 3).map(id => {
        const symptom = SYMPTOM_DATABASE.find(s => s.id === id);
        return symptom ? `Do you also experience ${symptom.name.toLowerCase()}?` : '';
      }).filter(Boolean);

      clusters.push({
        clusterId: cluster.name.toLowerCase().replace(/\s+/g, '_'),
        name: cluster.name,
        matchedSymptoms: matchedInCluster,
        confidence: clusterConfidence,
        suggestedQuestions,
      });
    }
  }

  return clusters.sort((a, b) => b.confidence - a.confidence);
}

/**
 * Calculate overall confidence score
 */
function calculateConfidence(matches: SymptomMatch[], unmatched: string[]): number {
  if (matches.length === 0) return 0;

  const avgMatchScore = matches.reduce((sum, m) => sum + m.matchScore, 0) / matches.length;
  const coveragePenalty = Math.min(unmatched.length * 0.05, 0.3);
  const matchCountBonus = Math.min(matches.length * 0.02, 0.15);

  return Math.max(0, Math.min(1, avgMatchScore - coveragePenalty + matchCountBonus));
}

// ============================================================================
// DOSHA ANALYSIS FROM SYMPTOMS
// ============================================================================

export function analyzeDoshaFromSymptoms(matches: SymptomMatch[]): {
  vata: number;
  pitta: number;
  kapha: number;
  primary: DoshaType;
  secondary?: DoshaType;
  description: string;
} {
  const scores = { vata: 0, pitta: 0, kapha: 0 };
  let totalWeight = 0;

  for (const match of matches) {
    const weight = match.matchScore;
    totalWeight += weight;

    for (const [dosha, value] of Object.entries(match.symptom.doshaIndication)) {
      if (dosha === 'vata') scores.vata += value * weight;
      else if (dosha === 'pitta') scores.pitta += value * weight;
      else if (dosha === 'kapha') scores.kapha += value * weight;
    }
  }

  // Normalize
  if (totalWeight > 0) {
    scores.vata = Math.round((scores.vata / totalWeight) * 100);
    scores.pitta = Math.round((scores.pitta / totalWeight) * 100);
    scores.kapha = Math.round((scores.kapha / totalWeight) * 100);
  }

  // Determine primary and secondary
  const sorted = Object.entries(scores).sort((a, b) => b[1] - a[1]);
  const primary = sorted[0][0] as DoshaType;
  const secondary = sorted[1][1] > 20 ? sorted[1][0] as DoshaType : undefined;

  // Generate description
  const descriptions: Record<DoshaType, string> = {
    vata: 'Vata dosha is aggravated - indicating dryness, coldness, mobility, and instability in the body. Focus on warming, grounding, and nourishing therapies.',
    pitta: 'Pitta dosha is aggravated - indicating excess heat, inflammation, acidity, and metabolic intensity. Focus on cooling, soothing, and pacifying therapies.',
    kapha: 'Kapha dosha is aggravated - indicating heaviness, coldness, stagnation, and excess accumulation. Focus on stimulating, warming, and reducing therapies.',
  };

  let description = descriptions[primary];
  if (secondary) {
    description += ` There is also a secondary ${secondary} involvement.`;
  }

  return {
    vata: scores.vata,
    pitta: scores.pitta,
    kapha: scores.kapha,
    primary,
    secondary,
    description,
  };
}

// ============================================================================
// EXPORT UTILITIES
// ============================================================================

export function getSymptomById(id: string): Symptom | undefined {
  return SYMPTOM_DATABASE.find(s => s.id === id);
}

export function getSymptomsByCategory(category: Symptom['category']): Symptom[] {
  return SYMPTOM_DATABASE.filter(s => s.category === category);
}

export function getAllCategories(): Symptom['category'][] {
  return [...new Set(SYMPTOM_DATABASE.map(s => s.category))];
}

export function searchSymptoms(query: string): Symptom[] {
  const lowerQuery = query.toLowerCase();
  return SYMPTOM_DATABASE.filter(s =>
    s.name.toLowerCase().includes(lowerQuery) ||
    s.synonyms.some(syn => syn.toLowerCase().includes(lowerQuery))
  );
}