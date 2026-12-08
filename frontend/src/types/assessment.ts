/** Shared types for the guided Prakriti/Vikriti questionnaire and its results. */

export type DoshaKey = 'vata' | 'pitta' | 'kapha';

export interface AssessmentOption {
  id: string;
  text: string;
  /** Prakriti options only: which dosha this trait leans towards. */
  dosha?: string;
  /** Prakriti only: points awarded per dosha; always sums to 3. */
  weights?: Record<string, number>;
  /** Vikriti only: whether this option means "yes, lately". */
  value?: boolean;
}

export interface AssessmentQuestion {
  /** Globally unique: Prakriti 1-12, Vikriti 101-130. */
  id: number;
  phase: 'prakriti' | 'vikriti';
  domain: string;
  question: string;
  /** One line explaining why this question is asked. */
  purpose: string;
  /** Required questions must be answered; optional ones may be skipped. */
  essential: boolean;
  options: AssessmentOption[];
  severity?: 'mild' | 'moderate' | 'severe';
  dosha?: string;
}

export interface CompletionCriteria {
  total_questions: number;
  required_questions: number;
  prakriti_questions: number;
  vikriti_questions: number;
  skippable_questions: number;
  rule: string;
  min_prakriti_pct: number;
  min_vikriti_pct: number;
}

export interface QuestionBank {
  prakriti: AssessmentQuestion[];
  vikriti: AssessmentQuestion[];
  counts: Record<string, number>;
  completion_criteria: CompletionCriteria;
  methodology: Record<string, string>;
  disclaimer: string;
}

export interface ScoreContribution {
  question_id: number;
  domain: string;
  question: string;
  answer_id: string;
  answer_text: string;
  labelled_as: string;
  points: Record<string, number> | number;
  severity?: string;
  note?: string | null;
}

export interface ConfidenceInfo {
  value: number;
  label: 'high' | 'medium' | 'low';
  completeness: number;
  margin: number;
  is_balanced: boolean;
}

export interface PrakritiScore {
  scores: Record<DoshaKey, number>;
  points: Record<DoshaKey, number>;
  answered: number;
  total: number;
  completeness: number;
  dominant: string | null;
  secondary: string | null;
  is_dual: boolean;
  confidence: ConfidenceInfo;
  sufficient: boolean;
  contributions: ScoreContribution[];
  unanswered: Array<{ question_id: number; domain: string; question: string; essential: boolean }>;
  explanation: string;
}

export interface VikritiScore {
  scores: Record<DoshaKey, number>;
  points: Record<DoshaKey, number>;
  answered: number;
  total: number;
  yes_count: number;
  completeness: number;
  primary_imbalance: string | null;
  confidence: ConfidenceInfo;
  sufficient: boolean;
  no_imbalance_detected: boolean;
  contributions: ScoreContribution[];
  all_contributions: ScoreContribution[];
  unanswered: Array<{ question_id: number; domain: string; question: string; essential: boolean }>;
  explanation: string;
}

export interface AssessmentScores {
  prakriti: PrakritiScore;
  vikriti: VikritiScore;
  comparison: { type: string; text: string };
  totals: {
    answered: number;
    total: number;
    essential_answered: number;
    completeness: number;
    required_remaining: number;
    optional_remaining: number;
  };
  sufficient: boolean;
  preliminary: boolean;
  needs_more_info: Array<{ question_id: number; domain: string; question: string }>;
  optional_missing: Array<{ question_id: number; domain: string; question: string }>;
  methodology: Record<string, string>;
  disclaimer: string;
  generated_by: string;
}

export interface PlanItem {
  type: string;
  title: string;
  description: string;
  reasoning: string;
  priority: 'critical' | 'high' | 'medium' | 'low';
  lifestyle_changes?: Record<string, string> | null;
  food_items?: string[] | null;
  foods_to_avoid?: string[] | null;
  question_ids?: number[];
  tags?: string[];
}

export interface SavedAssessment {
  id: number;
  user_id: number;
  status: 'draft' | 'completed';
  answers: Record<string, string>;
  notes: Record<string, string>;
  completeness: 'final' | 'preliminary' | null;
  result: AssessmentScores | null;
  plan: PlanItem[] | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssessmentHistoryRow {
  id: number;
  status: string;
  completeness: string | null;
  answered: number;
  total: number;
  sufficient: boolean | null;
  prakriti: {
    scores: Record<string, number> | null;
    dominant: string | null;
    secondary?: string | null;
    confidence?: string | null;
  };
  vikriti: {
    scores: Record<string, number> | null;
    primary_imbalance: string | null;
  };
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}
