/**
 * Core Ayurvedic Types
 * Based on classical texts: Charaka Samhita, Sushruta Samhita, Ashtanga Hridaya
 */

export type DoshaType = 'vata' | 'pitta' | 'kapha';
export type GunaType = 'guru' | 'laghu' | 'shita' | 'ushna' | 'snigdha' | 'ruksha' | 'mridu' | 'tikshna' | 'sthira' | 'chala' | 'sukshma' | 'sthula' | 'vishada' | 'picchila' | 'shlakshna' | 'khara' | 'vikasi' | 'sara' | 'drava' | 'slakshna' | 'kathina';
export type RasaType = 'madhura' | 'amla' | 'lavana' | 'katu' | 'tikta' | 'kashaya';
export type ViryaType = 'ushna' | 'shita';
export type VipakaType = 'madhura' | 'amla' | 'katu';
export type PrabhavaType = string;
export type DhatuType = 'rasa' | 'rakta' | 'mamsa' | 'medas' | 'asthi' | 'majja' | 'shukra' | 'twak' | 'satva' | 'mutra';
export type MalaType = 'purisha' | 'mutra' | 'sveda';
export type SrotasType = 'pranavaha' | 'udakavaha' | 'annavaha' | 'rasavaha' | 'raktavaha' | 'mamsavaha' | 'medovaha' | 'asthivaha' | 'majjavaha' | 'shukravaha' | 'mutravaha' | 'purishavaha' | 'svedavaha' | 'artavavaha' | 'manovaha' | 'stanyavaha';

export interface Herb {
  id: string;
  name: string;
  sanskritName: string;
  latinName: string;
  rasa: RasaType[];
  virya: ViryaType;
  vipaka: VipakaType;
  prabhava: PrabhavaType[];
  guna: GunaType[];
  doshaEffect: Partial<Record<DoshaType, 'increases' | 'decreases' | 'balances'>>;
  dhatuTarget: DhatuType[];
  srotasTarget: SrotasType[];
  indications: string[];
  contraindications: string[];
  dosage: {
    adult: string;
    child: string;
    elderly: string;
  };
  anupana: string[];
  form: ('churna' | 'kwath' | 'arishta' | 'asava' | 'ghrita' | 'taila' | 'lepa' | 'vati' | 'rasayan' | 'avaleha' | 'swarasa' | 'arka' | 'extract' | 'satva')[];
  safetyClass: 'A' | 'B' | 'C' | 'D'; // A = safe, D = restricted
  source: 'charaka' | 'sushruta' | 'ashtanga' | 'bhavaprakasha' | 'modern';
}

export interface Formulation {
  id: string;
  name: string;
  sanskritName: string;
  type: 'classical' | 'proprietary';
  sourceText?: string;
  herbs: FormulationHerb[];
  dosage: string;
  anupana: string[];
  indications: string[];
  contraindications: string[];
  duration: string;
  preparationNotes?: string;
}

export interface FormulationHerb {
  herbId: string;
  proportion: number; // parts
  processing?: string; // e.g., 'shodhana', 'bhavana'
}

export interface PatientProfile {
  id?: string;
  name?: string;
  age: number;
  gender: 'male' | 'female' | 'other';
  height: number; // cm
  weight: number; // kg
  prakriti: PrakritiProfile;
  vikriti: VikritiProfile;
  agni: AgniType;
  koshtha: KoshthaType;
  satmya: SatmyaType;
  sara: SaraProfile;
  vyayamaShakti: ShaktiType;
  aharaShakti: ShaktiType;
  medicalHistory: MedicalCondition[];
  medications: Medication[];
  allergies: string[];
  lifestyle: LifestyleFactors;
}

export interface PrakritiProfile {
  vata: number; // 0-100
  pitta: number;
  kapha: number;
  dominant: DoshaType[];
  secondary?: DoshaType;
  description: string;
}

export interface VikritiProfile {
  vata: number; // 0-100 (current imbalance)
  pitta: number;
  kapha: number;
  primaryImbalance: DoshaType;
  description: string;
}

export type AgniType = 'vishama' | 'tikshna' | 'manda' | 'sama';
export type KoshthaType = 'krura' | 'mridu' | 'madhya';
export type SatmyaType = 'pravara' | 'madhyama' | 'avara';
export type ShaktiType = 'pravara' | 'madhyama' | 'avara';

export interface SaraProfile {
  rasa: number;
  rakta: number;
  mamsa: number;
  medas: number;
  asthi: number;
  majja: number;
  shukra: number;
  satva: number;
}

export interface MedicalCondition {
  id: string;
  name: string;
  icd10?: string;
  diagnosedDate?: string;
  status: 'active' | 'resolved' | 'managed';
  severity: 'mild' | 'moderate' | 'severe';
}

export interface Medication {
  name: string;
  dosage: string;
  frequency: string;
  route: string;
  prescribedFor: string;
  startedDate?: string;
}

export interface LifestyleFactors {
  sleepHours: number;
  sleepQuality: 'poor' | 'fair' | 'good' | 'excellent';
  exerciseFrequency: 'none' | 'occasional' | 'regular' | 'intense';
  exerciseType: string[];
  stressLevel: 'low' | 'moderate' | 'high' | 'very-high';
  dietType: 'vegetarian' | 'vegan' | 'omnivore' | 'ayurvedic' | 'other';
  mealTiming: 'regular' | 'irregular';
  digestionQuality: 'poor' | 'fair' | 'good' | 'excellent';
  bowelMovements: number; // per day
  urineColor: 'clear' | 'pale-yellow' | 'dark-yellow' | 'amber' | 'brown';
  tongueCoating: 'none' | 'thin-white' | 'thick-white' | 'yellow' | 'brown' | 'black';
  pulseRate?: number;
  bpSystolic?: number;
  bpDiastolic?: number;
}

export interface Symptom {
  id: string;
  name: string;
  synonyms: string[];
  category: SymptomCategory;
  severity: 'mild' | 'moderate' | 'severe';
  duration: string; // e.g., '3 days', '2 weeks', '6 months'
  location?: string;
  triggers?: string[];
  relievingFactors?: string[];
  associatedSymptoms?: string[];
  doshaIndication: Partial<Record<DoshaType, number>>; // 0-10 weight
  srotasInvolved: SrotasType[];
  dhatuInvolved: DhatuType[];
}

export type SymptomCategory =
  | 'digestive'
  | 'respiratory'
  | 'cardiovascular'
  | 'nervous'
  | 'musculoskeletal'
  | 'skin'
  | 'urinary'
  | 'reproductive'
  | 'mental'
  | 'general'
  | 'eye'
  | 'ear'
  | 'nose'
  | 'throat';

export interface SymptomCluster {
  name: string;
  symptoms: string[]; // symptom IDs
  doshaPattern: Partial<Record<DoshaType, number>>;
  likelyConditions: string[];
}

export interface Diagnosis {
  conditionId: string;
  conditionName: string;
  sanskritName: string;
  confidence: number; // 0-100
  doshaInvolvement: Partial<Record<DoshaType, number>>;
  dhatuInvolvement: DhatuType[];
  srotasInvolvement: SrotasType[];
  stage: 'sanchaya' | 'prakopa' | 'prasara' | 'sthana_samshraya' | 'vyakti' | 'bheda'; // Kriya Kala
  prognosis: 'sadhya' | 'krichra_sadhya' | 'yapya' | 'asadhya';
  differentialDiagnoses: DifferentialDiagnosis[];
}

export interface DifferentialDiagnosis {
  conditionId: string;
  conditionName: string;
  confidence: number;
  distinguishingFeatures: string[];
}

export interface TreatmentPlan {
  id: string;
  patientId: string;
  diagnosis: Diagnosis;
  formulations: PrescribedFormulation[];
  dietRecommendations: DietRecommendation[];
  lifestyleRecommendations: LifestyleRecommendation[];
  panchakarma?: PanchakarmaPlan;
  followUp: FollowUpPlan;
  createdAt: string;
  updatedAt: string;
  practitionerId?: string;
}

export interface PrescribedFormulation {
  formulationId: string;
  formulationName: string;
  dosage: string;
  frequency: string;
  anupana: string | string[];
  duration: string;
  timing: 'before_food' | 'after_food' | 'with_food' | 'empty_stomach' | 'bedtime';
  specialInstructions?: string;
  priority: 'essential' | 'supportive' | 'adjunct';
}

export interface DietRecommendation {
  category: 'pathya' | 'apathya'; // wholesome / unwholesome
  items: DietItem[];
  explanation: string;
}

export interface DietItem {
  food: string;
  sanskritName?: string;
  preparation?: string;
  frequency: 'daily' | 'alternate' | 'weekly' | 'avoid';
  notes?: string;
}

export interface LifestyleRecommendation {
  category: 'dinacharya' | 'ritucharya' | 'vyayama' | 'nidra' | 'manas' | 'achara';
  recommendation: string;
  sanskritTerm?: string;
  priority: 'high' | 'medium' | 'low';
  duration: string;
}

export interface PanchakarmaPlan {
  procedures: PanchakarmaProcedure[];
  preparatoryPhase: string;
  mainPhase: string;
  postPhase: string;
  totalDuration: string;
  contraindications: string[];
}

export interface PanchakarmaProcedure {
  name: 'vamana' | 'virechana' | 'basti' | 'nasya' | 'raktamokshana';
  indication: string;
  duration: string;
  frequency: string;
  herbs: string[];
}

export interface FollowUpPlan {
  interval: string; // e.g., '2 weeks', '1 month'
  parameters: string[]; // what to monitor
  redFlags: string[]; // when to return immediately
  nextAssessment: string;
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: {
    code: string;
    message: string;
    details?: unknown;
  };
  meta?: {
    timestamp: string;
    requestId: string;
    version: string;
  };
}

// Smart Symptom Recognition Types
export interface SymptomMatch {
  symptom: Symptom;
  matchScore: number; // 0-1
  matchedBy: 'exact' | 'synonym' | 'fuzzy' | 'semantic' | 'cluster';
  matchedText: string;
}

export interface ParsedSymptoms {
  originalText: string;
  matches: SymptomMatch[];
  unmatched: string[];
  clusters: DetectedCluster[];
  confidence: number;
}

export interface DetectedCluster {
  clusterId: string;
  name: string;
  matchedSymptoms: string[];
  confidence: number;
  suggestedQuestions: string[];
}