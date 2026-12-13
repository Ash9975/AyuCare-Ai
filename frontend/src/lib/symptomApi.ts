'use client';

// Thin fetch wrappers for the symptom-assessment endpoints.
//
// Kept in one place so every page reads the token the same way and so a
// non-2xx response always surfaces its server-provided `error` code instead
// of a generic "something went wrong".

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message?: string) {
    super(message || code);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const token = localStorage.getItem('access_token');
  const res = await fetch(path, {
    method: options.method || 'GET',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });

  let payload: any = null;
  try {
    payload = await res.json();
  } catch {
    payload = null;
  }

  if (!res.ok) {
    throw new ApiError(
      res.status,
      payload?.error || 'request_failed',
      payload?.message,
    );
  }
  return payload as T;
}

// ---------------------------------------------------------------- shapes
export interface SymptomOption {
  key: string;
  label: string;
  category: string;
}

export interface CatalogResponse {
  symptoms: SymptomOption[];
  categories: { name: string; symptoms: SymptomOption[] }[];
  total: number;
  model_features: number;
  known_conditions: string[];
  /**
   * Which of those conditions rest on a citable association (tier 1) and
   * which are uncited legacy (tier 2). Optional because it is additive:
   * an older server simply omits it.
   */
  condition_provenance?: {
    tiers: Record<string, string>;
    tier_counts: Record<string, number>;
    classes: Record<string, { tier: string; caveat?: string }>;
    source?: string;
  };
}

export interface QuestionOption {
  id: string;
  label: string;
}

export interface FollowupQuestion {
  id: string;
  group: string;
  question: string;
  options: QuestionOption[];
}

export interface SafetyAlert {
  code: string;
  title: string;
  severity: string;
}

export interface SafetyDecision {
  decision: string;
  blocked: boolean;
  alerts: SafetyAlert[];
}

export interface PreviewResponse {
  recognized: { symptom_keys: string[]; negated: string[]; unmatched: string[] };
  reported_symptoms: string[];
  reported_labels: string[];
  unknown_symptoms: string[];
  questions: FollowupQuestion[];
  safety: SafetyDecision;
  disclaimer: string;
}

/** Why the predictor declined to rank. A real, deliberate outcome. */
export interface Insufficiency {
  reason:
    | 'no_symptoms'
    | 'no_consistent_condition'
    | 'too_few_symptoms'
    | 'symptoms_do_not_cohere'
    | 'cannot_distinguish';
  message: string;
  candidate_count: number;
  support_fraction: number;
  suggested_symptoms: string[];
  suggested_labels: string[];
  note: string;
}

export interface ConditionCard {
  condition: string;
  rank: number;
  is_top_candidate: boolean;
  /** False when we deliberately declined to rank (insufficient_information). */
  is_ranked: boolean;
  support?: 'full' | 'partial';
  support_fraction?: number;
  description: string;
  common_symptoms: string[];
  why_considered: string;
  supporting_symptoms: string[];
  missing_symptoms: string[];
  not_matching_symptoms: string[];
  missing_note: string;
  coverage?: number | null;
  severity_considerations: string;
  next_steps: string[];
  when_to_consult: { urgency: string; timeframe: string; reason: string };
  /** Whether a reference row backed this card's wording at all. */
  reference_data_available?: boolean;
  /** Local files that contributed text (e.g. datasets/reference/conditions.csv). */
  source_files?: string[];
  /**
   * Row-level provenance for the quoted wording: the exact page, its
   * licence, and the publisher's last-reviewed date. Empty object for a
   * condition with no reference row, which is how "no text" differs from
   * "text with no citation".
   */
  source?: {
    name?: string;
    url?: string;
    section?: string;
    license?: string;
    attribution?: string;
    reviewed?: string;
    file?: string;
  };
}

export interface Uncertainty {
  is_probability: boolean;
  stability: number;
  coverage: number;
  information_level: 'limited' | 'moderate' | 'good';
  symptom_count: number;
  candidate_count?: number;
  note: string;
}

export interface Prediction {
  prediction_status?: 'ok' | 'insufficient_information';
  insufficiency?: Insufficiency | null;
  reported_symptoms?: string[];
  reported_labels?: string[];
  symptom_support_fraction?: number;
  candidates: { condition: string; rank: number; is_top_candidate: boolean }[];
  uncertainty: Uncertainty;
  model_info: Record<string, any>;
}

/** Provenance recorded on every condition-specific guidance section. */
export interface GuidanceSource {
  name?: string;
  url?: string;
  section?: string;
  license?: string;
  attribution?: string;
  reviewed?: string;
  fetched?: string;
  file?: string;
}

/**
 * One condition-specific guidance section.  `available: false` is the
 * honest empty state (no open-licensed source covers this condition) and
 * `note` says so; `available: true` with empty `items` means the source
 * was consulted and named nothing.
 */
export interface GuidanceSection<T = Record<string, unknown>> {
  available: boolean;
  items: T[];
  source?: GuidanceSource | null;
  note?: string | null;
}

export interface DietItem {
  kind: 'advice' | 'include' | 'limit';
  text: string;
}

export interface HerbItem {
  herb: string;
  purpose_verbatim: string;
  evidence_class: string;
  evidence_verbatim: string;
  risks_verbatim: string;
  contraindications_verbatim: string;
  interactions_verbatim: string;
  source_name?: string;
  source_url: string;
  source_license?: string;
  source_attribution?: string;
}

export interface MedicineItem {
  name: string;
  purpose_verbatim: string;
  warnings_verbatim: string;
}

export interface HerbSection extends GuidanceSection<HerbItem> {
  warnings?: string[];
  global_warnings?: string[];
  consult_note?: string | null;
  authored_note?: string | null;
  disclaimer?: string;
  evidence_class_vocabulary?: string[];
}

export interface MedicineSection extends GuidanceSection<MedicineItem> {
  warnings?: string[];
  never_a_prescription?: string;
}

export interface CareGuidance {
  condition: string | null;
  general_information: string[];
  precautions: GuidanceSection<string>;
  lifestyle: GuidanceSection<string>;
  diet: GuidanceSection<DietItem>;
  sleep_and_activity: string[];
  monitoring: string[];
  medical_evaluation: { recommended: boolean; timeframe: string; reason: string };
  urgent_care_triggers: string[];
  ayurvedic: HerbSection;
  medications: MedicineSection;
  note: string;
}

/** Where the text on this page came from, and when it was last reviewed. */
export interface SourceFile {
  file: string;
  used_for: string;
  attribution: string;
  reviewed_on: string;
  limitation?: string;
  url?: string;
  license?: string;
  retrieved_on?: string;
  covers?: string;
}

export interface SourceBlock {
  reviewed_on: string;
  local_files: SourceFile[];
  independent_references: { name: string; url: string; note: string }[];
  note: string;
}

export interface AssessmentResult {
  status: 'completed' | 'escalated' | 'insufficient_information';
  safety: SafetyDecision;
  questions: FollowupQuestion[];
  answers: Record<string, string>;
  reported_symptoms: string[];
  reported_labels: string[];
  unknown_symptoms: string[];
  negated_symptoms: string[];
  disclaimer: string;
  prediction: Prediction | null;
  condition_cards: ConditionCard[];
  guidance: CareGuidance | null;
  insufficiency: Insufficiency | null;
  sources?: SourceBlock;
  escalation: { headline: string; actions: string[]; note?: string } | null;
  ai_explanation?: {
    content: string;
    model: string;
    generated_at: string;
    focus?: string | null;
  };
}

export interface AssessmentSummary {
  id: number;
  status: string;
  created_at: string | null;
  symptom_count: number;
  reported_labels: string[];
  top_condition: string | null;
  candidates: string[];
  safety_decision: string | null;
  information_level: string | null;
  insufficiency_reason?: string | null;
  outcome: string | null;
  outcome_at: string | null;
}

export interface Assessment {
  id: number;
  status: string;
  symptoms: string[];
  free_text: string | null;
  answers: Record<string, string>;
  safety: SafetyDecision;
  outcome: string | null;
  outcome_notes: string | null;
  outcome_at: string | null;
  created_at: string | null;
  result: AssessmentResult | null;
}

// ---------------------------------------------------------------- calls
export function fetchCatalog(search = ''): Promise<CatalogResponse> {
  const query = search ? `?search=${encodeURIComponent(search)}` : '';
  return request<CatalogResponse>(`/api/symptoms${query}`);
}

export function previewAssessment(
  body: { symptoms: string[]; free_text?: string },
): Promise<PreviewResponse> {
  return request<PreviewResponse>('/api/symptom-assessments/preview', {
    method: 'POST',
    body,
  });
}

export function runAssessment(body: {
  symptoms: string[];
  free_text?: string;
  answers: Record<string, string>;
  notes?: Record<string, string>;
}): Promise<{ assessment: Assessment; summary: AssessmentSummary }> {
  return request('/api/symptom-assessments', { method: 'POST', body });
}

export function fetchHistory(limit = 20): Promise<{
  assessments: AssessmentSummary[];
  total: number;
}> {
  return request(`/api/symptom-assessments?limit=${limit}`);
}

export function fetchAssessment(
  id: number | string,
): Promise<{ assessment: Assessment }> {
  return request(`/api/symptom-assessments/${id}`);
}

export function fetchProgress(): Promise<{
  runs: any[];
  total: number;
  symptom_frequency: any[];
  recurring_symptoms: any[];
  outcomes: Record<string, number>;
  outcome_choices: string[];
  note: string;
}> {
  return request('/api/symptom-assessments/progress');
}

export function saveFollowup(
  id: number | string,
  body: { outcome: string; notes?: string },
): Promise<{ assessment: Assessment }> {
  return request(`/api/symptom-assessments/${id}/followup`, {
    method: 'POST',
    body,
  });
}

export function explainAssessment(
  id: number | string,
  focus?: string,
): Promise<{ assessment: Assessment }> {
  return request(`/api/symptom-assessments/${id}/explain`, {
    method: 'POST',
    body: { focus: focus || null },
  });
}
