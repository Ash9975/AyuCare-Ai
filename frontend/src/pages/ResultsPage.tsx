'use client';

import { useCallback, useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { useLocation, useNavigate, useParams, Link } from 'react-router-dom';
import {
  Brain, Target, Zap, Flame, Droplet, Check, ChevronRight, Loader2,
  AlertTriangle, MessageSquare, RotateCcw, Pencil, History, Info,
  Sparkles, ArrowLeft, ClipboardList, ChevronDown, Leaf, Utensils,
  Moon, Activity, BrainCircuit, CalendarClock, ShieldCheck, Stethoscope,
} from 'lucide-react';
import { clsx } from 'clsx';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Progress } from '../components/ui/Progress';
import type {
  AssessmentHistoryRow, AssessmentScores,
  SavedAssessment, DoshaKey,
} from '../types/assessment';

const DOSHAS: DoshaKey[] = ['vata', 'pitta', 'kapha'];
const DOSHA_META: Record<DoshaKey, { label: string; color: string; ring: string; icon: typeof Zap; text: string }> = {
  vata: { label: 'Vata', color: 'bg-dosha-vata', ring: 'border-dosha-vata', icon: Zap, text: 'text-dosha-vata' },
  pitta: { label: 'Pitta', color: 'bg-dosha-pitta', ring: 'border-dosha-pitta', icon: Flame, text: 'text-dosha-pitta' },
  kapha: { label: 'Kapha', color: 'bg-dosha-kapha', ring: 'border-dosha-kapha', icon: Droplet, text: 'text-dosha-kapha' },
};

const PLAN_META: Record<string, { label: string; icon: typeof Leaf }> = {
  diet: { label: 'Diet', icon: Utensils },
  sleep: { label: 'Sleep', icon: Moon },
  exercise: { label: 'Activity', icon: Activity },
  stress_management: { label: 'Stress', icon: BrainCircuit },
  routine: { label: 'Digestion & meals', icon: CalendarClock },
  lifestyle: { label: 'Lifestyle', icon: Leaf },
  referral: { label: 'See a clinician', icon: Stethoscope },
  safety_alert: { label: 'Safety', icon: ShieldCheck },
  followup: { label: 'Follow-up', icon: RotateCcw },
};

const PRIORITY_RANK: Record<string, number> = { critical: 0, high: 1, medium: 2, low: 3 };

const CONFIDENCE_COPY: Record<string, string> = {
  high: 'High confidence — you answered thoroughly and one dosha clearly leads.',
  medium: 'Medium confidence — a usable picture, though the doshas are somewhat close.',
  low: 'Low confidence — answer more questions before trusting the ranking.',
};

function ScoreBars({ scores, highlight, showBadge }: {
  scores: Record<string, number>;
  highlight?: string | null;
  showBadge?: (d: DoshaKey) => string | null;
}) {
  return (
    <div className="grid grid-cols-3 gap-3">
      {DOSHAS.map(key => {
        const pct = scores?.[key] ?? 0;
        const meta = DOSHA_META[key];
        const Icon = meta.icon;
        const badge = showBadge?.(key);
        const isHighlight = highlight === key;
        return (
          <div
            key={key}
            className={clsx(
              'rounded-xl border-2 p-3 text-center bg-card',
              isHighlight ? `${meta.ring} shadow-sm` : 'border-sage-200'
            )}
          >
            <span className={clsx('w-8 h-8 rounded-lg mx-auto mb-2 flex items-center justify-center text-on', meta.color)}>
              <Icon className="w-4 h-4" />
            </span>
            <div className="text-2xl font-bold text-sage-900">{pct}%</div>
            <div className="text-xs font-medium text-sage-600">{meta.label}</div>
            {badge && (
              <Badge variant={key as 'vata' | 'pitta' | 'kapha'} size="sm" className="mt-1.5">
                {badge}
              </Badge>
            )}
            <div className="mt-2 h-1.5 rounded-full bg-sage-100 overflow-hidden">
              <div className={clsx('h-full rounded-full transition-all', meta.color)} style={{ width: `${pct}%` }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function Collapsible({ title, children, defaultOpen = false, icon: Icon }: {
  title: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
  icon?: typeof Info;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border border-sage-200 rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-sage-50 transition"
      >
        <span className="text-sm font-semibold text-sage-800 flex items-center gap-2">
          {Icon && <Icon className="w-4 h-4 text-ayurveda-600 dark:text-ayurveda-400" />}
          {title}
        </span>
        <ChevronDown className={clsx('w-4 h-4 text-sage-500 transition-transform', open && 'rotate-180')} />
      </button>
      {open && <div className="px-4 pb-4 pt-1">{children}</div>}
    </div>
  );
}

export function ResultsPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { id: routeId } = useParams();
  const assessmentIdFromState = (location.state as { assessmentId?: number } | null)?.assessmentId;

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [assessment, setAssessment] = useState<SavedAssessment | null>(null);
  const [history, setHistory] = useState<AssessmentHistoryRow[]>([]);
  const [showPlan, setShowPlan] = useState(true);

  const targetId = routeId ? Number(routeId) : assessmentIdFromState ?? null;

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const token = localStorage.getItem('access_token');
      const headers = { Authorization: `Bearer ${token}` };

      const [latestRes, historyRes] = await Promise.all([
        fetch('/api/assessment/latest', { headers }),
        fetch('/api/assessment/history?limit=20', { headers }),
      ]);
      if (historyRes.ok) {
        const h = await historyRes.json();
        setHistory(h.assessments || []);
      }

      if (targetId) {
        const r = await fetch(`/api/assessment/${targetId}`, { headers });
        if (r.status === 404) throw new Error('That assessment no longer exists.');
        if (!r.ok) throw new Error(`Could not load the assessment (${r.status})`);
        const body = await r.json();
        setAssessment(body.assessment);
      } else {
        if (!latestRes.ok) throw new Error(`Could not load your results (${latestRes.status})`);
        const body = await latestRes.json();
        if (!body.latest) {
          setAssessment(null);
        } else {
          setAssessment(body.latest);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load your results');
    } finally {
      setLoading(false);
    }
  }, [targetId]);

  useEffect(() => {
    load();
  }, [load]);

  const scores: AssessmentScores | null = assessment?.result ?? null;

  const askAI = () => {
    const p = scores?.prakriti;
    const v = scores?.vikriti;
    const preset =
      `Explain my assessment result. My Prakriti is ${p?.dominant ?? 'not determined'} at ` +
      `${p?.scores?.[p?.dominant as DoshaKey] ?? 0}% ` +
      `(V${p?.scores?.vata ?? 0} P${p?.scores?.pitta ?? 0} K${p?.scores?.kapha ?? 0}), ` +
      `and my current Vikriti is ${v?.primary_imbalance ?? 'not determined'} ` +
      `(V${v?.scores?.vata ?? 0} P${v?.scores?.pitta ?? 0} K${v?.scores?.kapha ?? 0}). ` +
      `In plain English, what does that mean for my daily routine?`;
    navigate('/chat', { state: { preset } });
  };

  /* ------------------------------------------------------------- states */
  if (loading) {
    return (
      <div className="min-h-screen bg-sage-50 flex items-center justify-center px-4">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-ayurveda-600 dark:text-ayurveda-400 animate-spin mx-auto mb-3" />
          <p className="text-sage-600">Loading your results…</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-sage-50 py-12 px-4">
        <Card variant="elevated" padding="lg" className="max-w-lg mx-auto text-center">
          <AlertTriangle className="w-10 h-10 text-amber-500 mx-auto mb-4" />
          <h1 className="text-xl font-bold text-sage-900 mb-2">Couldn't load your results</h1>
          <p className="text-sage-600 mb-6">{error}</p>
          <div className="flex gap-3 justify-center">
            <Button onClick={() => load()}>Try again</Button>
            <Button variant="secondary" onClick={() => navigate('/assessment')}>
              Go to assessment
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  if (!assessment || !scores) {
    return (
      <div className="min-h-screen bg-sage-50 py-12 px-4">
        <Card variant="elevated" padding="lg" className="max-w-lg mx-auto text-center">
          <ClipboardList className="w-12 h-12 text-sage-300 mx-auto mb-4" />
          <h1 className="text-2xl font-bold text-sage-900 mb-3">No assessment results yet</h1>
          <p className="text-sage-600 mb-6">
            Complete the Prakriti &amp; Vikriti questionnaire and your scores, explanation and
            personal plan will appear here — saved to your account so you can come back to it.
          </p>
          <div className="flex gap-3 justify-center flex-wrap">
            <Button onClick={() => navigate('/assessment')}>
              Start the assessment
              <ChevronRight className="w-4 h-4" />
            </Button>
            <Button variant="secondary" onClick={() => navigate('/chat')}>
              <MessageSquare className="w-4 h-4" />
              Ask the assistant
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  const p = scores.prakriti;
  const v = scores.vikriti;
  const plan = [...(assessment.plan || [])].sort(
    (a, b) => (PRIORITY_RANK[a.priority] ?? 9) - (PRIORITY_RANK[b.priority] ?? 9)
  );
  const missing = [...scores.needs_more_info, ...scores.optional_missing];

  return (
    <div className="min-h-screen bg-sage-50 py-8 px-4">
      <div className="max-w-4xl mx-auto space-y-6">
        {/* header */}
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <button
              onClick={() => navigate('/assessment')}
              className="text-sm text-sage-500 hover:text-sage-700 flex items-center gap-1 mb-1"
            >
              <ArrowLeft className="w-4 h-4" /> Back to assessment
            </button>
            <h1 className="text-2xl sm:text-3xl font-bold text-sage-900 flex items-center gap-2">
              <Target className="w-6 h-6 text-ayurveda-600 dark:text-ayurveda-400" />
              Your Ayurvedic Profile
            </h1>
            <p className="text-sm text-sage-500 mt-1">
              {assessment.completed_at
                ? `Completed ${new Date(assessment.completed_at).toLocaleString()}`
                : 'Draft'}
              {' · '}
              {scores.totals.answered} of {scores.totals.total} questions answered
            </p>
          </div>
          <div className="flex gap-2">
            {scores.sufficient ? (
              <Badge variant="success">Final result</Badge>
            ) : (
              <Badge variant="warning">Preliminary — more answers needed</Badge>
            )}
            <Badge variant="outline">Saved to your profile</Badge>
          </div>
        </div>

        {/* safety banner */}
        <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900 text-sm text-amber-900 dark:text-amber-100 leading-relaxed">
          <strong className="font-semibold">Read this first:</strong> {scores.disclaimer}
        </div>

        {scores.preliminary && (
          <div className="p-4 rounded-xl bg-orange-50 dark:bg-orange-950 border border-orange-200 dark:border-orange-900">
            <p className="text-sm font-semibold text-orange-900 dark:text-orange-100 flex items-center gap-2 mb-1">
              <AlertTriangle className="w-4 h-4" />
              This result is preliminary
            </p>
            <p className="text-sm text-orange-800 dark:text-orange-200">
              You answered {scores.totals.answered} of {scores.totals.total} questions. The
              leading dosha is shown as an estimate only — it is not a confident result.
            </p>
          </div>
        )}

        {/* Prakriti */}
        <Card variant="elevated" padding="lg" data-testid="prakriti-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Brain className="w-5 h-5 text-dosha-vata" />
              Prakriti — your lifelong constitution
            </CardTitle>
            <CardDescription>{p.explanation}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <ScoreBars
              scores={p.scores}
              highlight={p.dominant}
              showBadge={key =>
                p.dominant === key ? 'Dominant' : p.secondary === key ? 'Secondary' : null
              }
            />

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="p-3 rounded-xl bg-sage-50 border border-sage-200">
                <p className="text-xs uppercase tracking-wide text-sage-500 mb-1">Confidence</p>
                <p className="text-sm font-semibold text-sage-800 capitalize mb-1">
                  {p.confidence.label}
                  <span className="text-sage-400 font-normal">
                    {' '}· margin {p.confidence.margin} points
                  </span>
                </p>
                <p className="text-xs text-sage-600">{CONFIDENCE_COPY[p.confidence.label]}</p>
              </div>
              <div className="p-3 rounded-xl bg-sage-50 border border-sage-200">
                <p className="text-xs uppercase tracking-wide text-sage-500 mb-1">Completeness</p>
                <p className="text-sm font-semibold text-sage-800 mb-1">
                  {p.answered} of {p.total} answered
                </p>
                <Progress
                  value={p.completeness * 100}
                  color={p.sufficient ? 'success' : 'warning'}
                  size="sm"
                />
              </div>
            </div>

            {p.confidence.is_balanced && (
              <p className="text-sm text-sage-600 p-3 rounded-xl bg-ayurveda-50 dark:bg-ayurveda-950 border border-ayurveda-200 dark:border-ayurveda-900">
                Your three scores sit within {p.confidence.margin} points of each other, which
                reads as a balanced or dual constitution rather than a strongly dominant one.
              </p>
            )}

            <Collapsible
              title={`Which answers produced this score (${p.contributions.length})`}
              icon={Info}
            >
              <ul className="space-y-2">
                {p.contributions.map(c => {
                  const points = c.points;
                  const badgePoints =
                    points && typeof points === 'object'
                      ? Math.max(...DOSHAS.map(d => points[d] ?? 0))
                      : points;
                  return (
                  <li key={c.question_id} className="text-sm flex items-start gap-2">
                    <span className={clsx(
                      'w-5 h-5 rounded flex items-center justify-center flex-shrink-0 mt-0.5 text-[10px] font-bold text-white',
                      DOSHA_META[(c.labelled_as as DoshaKey) in DOSHA_META ? c.labelled_as as DoshaKey : 'vata']?.color || 'bg-sage-400'
                    )}>
                      {badgePoints}
                    </span>
                    <span className="text-sage-700">
                      <span className="text-sage-500">{c.domain}: </span>
                      {c.question} → <strong className="font-medium">{c.answer_text}</strong>
                      {c.note && (
                        <span className="block text-xs text-sage-400 mt-0.5">Note: {c.note}</span>
                      )}
                    </span>
                  </li>
                  );
                })}
              </ul>
              <p className="text-xs text-sage-500 mt-3">
                {scores.methodology.prakriti}
              </p>
            </Collapsible>
          </CardContent>
        </Card>

        {/* Vikriti */}
        <Card variant="elevated" padding="lg" data-testid="vikriti-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Target className="w-5 h-5 text-dosha-pitta" />
              Vikriti — your current state
            </CardTitle>
            <CardDescription>{v.explanation}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {v.no_imbalance_detected ? (
              <div className="p-4 rounded-xl bg-green-50 dark:bg-green-950 border border-green-200 dark:border-green-900 text-sm text-green-800 dark:text-green-200">
                Across the {v.answered} Vikriti questions you answered, you reported no current
                aggravation. Nothing to pacify right now — re-take this section in a few weeks
                or when things change.
              </div>
            ) : (
              <ScoreBars
                scores={v.scores}
                highlight={v.primary_imbalance}
                showBadge={key => (v.primary_imbalance === key ? 'Main increase' : null)}
              />
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="p-3 rounded-xl bg-sage-50 border border-sage-200">
                <p className="text-xs uppercase tracking-wide text-sage-500 mb-1">Confidence</p>
                <p className="text-sm font-semibold text-sage-800 capitalize mb-1">
                  {v.confidence.label}
                </p>
                <p className="text-xs text-sage-600">{CONFIDENCE_COPY[v.confidence.label]}</p>
              </div>
              <div className="p-3 rounded-xl bg-sage-50 border border-sage-200">
                <p className="text-xs uppercase tracking-wide text-sage-500 mb-1">Completeness</p>
                <p className="text-sm font-semibold text-sage-800 mb-1">
                  {v.answered} of {v.total} answered · {v.yes_count} “yes”
                </p>
                <Progress
                  value={v.completeness * 100}
                  color={v.sufficient ? 'success' : 'warning'}
                  size="sm"
                />
              </div>
            </div>

            <Collapsible title={`Symptoms that counted (${v.contributions.length})`} icon={Info}>
              {v.contributions.length === 0 ? (
                <p className="text-sm text-sage-600">You answered “no” to every current-state question.</p>
              ) : (
                <ul className="space-y-2">
                  {v.contributions.map(c => (
                    <li key={c.question_id} className="text-sm flex items-start gap-2">
                      <span className={clsx(
                        'w-5 h-5 rounded flex items-center justify-center flex-shrink-0 mt-0.5 text-[10px] font-bold text-white',
                        DOSHA_META[(c.labelled_as as DoshaKey) in DOSHA_META ? c.labelled_as as DoshaKey : 'vata']?.color || 'bg-sage-400'
                      )}>
                        {typeof c.points === 'number' ? c.points : 0}
                      </span>
                      <span className="text-sage-700">
                        {c.question} → <strong className="font-medium">{c.answer_text}</strong>
                        <span className="text-sage-400"> ({c.severity})</span>
                      </span>
                    </li>
                  ))}
                </ul>
              )}
              <p className="text-xs text-sage-500 mt-3">{scores.methodology.vikriti}</p>
            </Collapsible>
          </CardContent>
        </Card>

        {/* comparison */}
        <Card variant="elevated" padding="lg">
          <CardContent>
            <h2 className="font-semibold text-sage-900 flex items-center gap-2 mb-2">
              <Sparkles className="w-4 h-4 text-ayurveda-600 dark:text-ayurveda-400" />
              Constitution vs. current state
            </h2>
            <p className="text-sage-700 leading-relaxed">{scores.comparison.text}</p>
          </CardContent>
        </Card>

        {/* areas needing more info */}
        {missing.length > 0 && (
          <Card variant="elevated" padding="lg">
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-amber-500" />
                Areas needing more information
              </CardTitle>
              <CardDescription>
                Answering these would make your result more reliable.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-2">
                {missing.map(m => (
                  <Link
                    key={m.question_id}
                    to={`/assessment?edit=${assessment.id}`}
                    className="text-xs px-3 py-2 rounded-lg bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900 text-amber-900 dark:text-amber-100 hover:bg-amber-100 dark:hover:bg-amber-900 transition"
                  >
                    {m.question}
                  </Link>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* wellness plan */}
        <Card variant="elevated" padding="lg">
          <CardHeader>
            <div className="flex items-start justify-between gap-3">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <Leaf className="w-5 h-5 text-green-600 dark:text-green-400" />
                  Your personal wellness plan
                </CardTitle>
                <CardDescription>
                  Built from your answers by fixed rules — no AI wrote or changed these.
                </CardDescription>
              </div>
              <button
                onClick={() => setShowPlan(s => !s)}
                className="text-sm text-ayurveda-700 dark:text-ayurveda-300 hover:text-ayurveda-800 dark:hover:text-ayurveda-200 whitespace-nowrap"
              >
                {showPlan ? 'Hide' : 'Show'}
              </button>
            </div>
          </CardHeader>
          {showPlan && (
            <CardContent className="space-y-4">
              {plan.length === 0 && (
                <p className="text-sm text-sage-600">No plan items were generated for this result.</p>
              )}
              {plan.map((item, i) => {
                const meta = PLAN_META[item.type] || { label: item.type, icon: Leaf };
                const Icon = meta.icon;
                return (
                  <motion.div
                    key={`${item.type}-${i}`}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.04 }}
                    className={clsx(
                      'p-4 rounded-xl border bg-card',
                      item.priority === 'critical' ? 'border-red-300 dark:border-red-700 bg-red-50/50 dark:bg-red-950/50' :
                      item.priority === 'high' ? 'border-ayurveda-300 dark:border-ayurveda-700' : 'border-sage-200'
                    )}
                  >
                    <div className="flex items-start gap-3">
                      <span className={clsx(
                        'w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0',
                        item.priority === 'critical' ? 'bg-red-100 dark:bg-red-900 text-red-600 dark:text-red-400' : 'bg-ayurveda-50 dark:bg-ayurveda-950 text-ayurveda-700 dark:text-ayurveda-300'
                      )}>
                        <Icon className="w-4 h-4" />
                      </span>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <h3 className="font-semibold text-sage-900">{item.title}</h3>
                          <Badge variant="outline" size="sm">{meta.label}</Badge>
                          {item.priority === 'critical' && (
                            <Badge variant="error" size="sm">Priority</Badge>
                          )}
                        </div>
                        <p className="text-sm text-sage-700 mt-1.5 leading-relaxed">
                          {item.description}
                        </p>
                        <p className="text-xs text-ayurveda-800 dark:text-ayurveda-300 bg-ayurveda-50 dark:bg-ayurveda-950 border border-ayurveda-100 rounded-lg px-3 py-2 mt-2">
                          {item.reasoning}
                        </p>
                        {item.food_items && item.food_items.length > 0 && (
                          <p className="text-xs text-sage-600 mt-2">
                            <span className="font-medium">Include:</span> {item.food_items.join(', ')}
                          </p>
                        )}
                        {item.foods_to_avoid && item.foods_to_avoid.length > 0 && (
                          <p className="text-xs text-sage-600 mt-1">
                            <span className="font-medium">Ease off:</span> {item.foods_to_avoid.join(', ')}
                          </p>
                        )}
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </CardContent>
          )}
        </Card>

        {/* methodology */}
        <Card variant="outlined" padding="md">
          <Collapsible title="How these scores are calculated (and what they can't tell you)" icon={Info}>
            <dl className="space-y-3 text-sm">
              <div>
                <dt className="font-semibold text-sage-800">Prakriti</dt>
                <dd className="text-sage-600">{scores.methodology.prakriti}</dd>
              </div>
              <div>
                <dt className="font-semibold text-sage-800">Vikriti</dt>
                <dd className="text-sage-600">{scores.methodology.vikriti}</dd>
              </div>
              <div>
                <dt className="font-semibold text-sage-800">Confidence</dt>
                <dd className="text-sage-600">{scores.methodology.confidence}</dd>
              </div>
              <div>
                <dt className="font-semibold text-sage-800">When a result counts as final</dt>
                <dd className="text-sage-600">{scores.methodology.sufficiency}</dd>
              </div>
              <div>
                <dt className="font-semibold text-sage-800">Limitations</dt>
                <dd className="text-sage-600">{scores.methodology.limitations}</dd>
              </div>
              <div>
                <dt className="font-semibold text-sage-800">Where the numbers came from</dt>
                <dd className="text-sage-600">{scores.generated_by}</dd>
              </div>
            </dl>
          </Collapsible>
        </Card>

        {/* actions */}
        <div className="flex flex-wrap gap-3">
          <Button onClick={askAI} data-testid="ask-ai-about-result">
            <MessageSquare className="w-4 h-4" />
            Ask AI about this result
          </Button>
          <Button variant="secondary" onClick={() => navigate(`/assessment?edit=${assessment.id}`)}>
            <Pencil className="w-4 h-4" />
            Update answers
          </Button>
          <Button variant="secondary" onClick={() => navigate('/assessment')}>
            <RotateCcw className="w-4 h-4" />
            Retake
          </Button>
          <Button variant="ghost" onClick={() => navigate('/recommendations')}>
            Full plan
            <ChevronRight className="w-4 h-4" />
          </Button>
        </div>

        {/* history */}
        {history.length > 0 && (
          <Card variant="elevated" padding="lg">
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <History className="w-5 h-5 text-sage-500" />
                Assessment history
              </CardTitle>
              <CardDescription>
                Every saved attempt, newest first. Select one to revisit it.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ul className="divide-y divide-sage-100">
                {history.map(row => (
                  <li key={row.id}>
                    <button
                      onClick={() => navigate(`/results/${row.id}`)}
                      className={clsx(
                        'w-full text-left py-3 px-2 flex items-center gap-3 hover:bg-sage-50 rounded-lg transition',
                        row.id === assessment.id && 'bg-ayurveda-50/60 dark:bg-ayurveda-950/60'
                      )}
                    >
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-sage-800">
                          {row.completed_at
                            ? new Date(row.completed_at).toLocaleString()
                            : 'Draft'}
                        </p>
                        <p className="text-xs text-sage-500">
                          Prakriti: {row.prakriti.dominant
                            ? `${row.prakriti.dominant} ${row.prakriti.scores?.[row.prakriti.dominant] ?? 0}%`
                            : '—'}
                          {' · '}Vikriti: {row.vikriti.primary_imbalance ?? 'no increase'}
                          {' · '}{row.answered}/{row.total} answered
                        </p>
                      </div>
                      <Badge variant={row.sufficient ? 'success' : 'warning'} size="sm">
                        {row.sufficient ? 'Final' : 'Preliminary'}
                      </Badge>
                      <ChevronRight className="w-4 h-4 text-sage-400 flex-shrink-0" />
                    </button>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        )}

        <p className="text-xs text-sage-400 text-center pb-6">
          Saved to your account — this result is visible only to you.
          <Check className="w-3 h-3 inline ml-1 -mt-0.5 text-green-500" />
        </p>
      </div>
    </div>
  );
}

export default ResultsPage;
