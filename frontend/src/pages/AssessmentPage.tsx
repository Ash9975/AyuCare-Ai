'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Brain, Target, Zap, Flame, Droplet, Check, ChevronLeft, ChevronRight,
  AlertCircle, Loader2, HelpCircle, ArrowRight, RotateCcw,
  ClipboardList, History, MessageSquare,
} from 'lucide-react';
import { clsx } from 'clsx';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Progress } from '../components/ui/Progress';
import { toast } from 'react-hot-toast';
import type { AssessmentQuestion, QuestionBank } from '../types/assessment';

type Stage = 'loading' | 'error' | 'welcome' | 'questions' | 'review' | 'submitting';

const DRAFT_VERSION = 'ayucare_assessment_draft_v1';

const doshaIcon: Record<string, typeof Zap> = { vata: Zap, pitta: Flame, kapha: Droplet };
const doshaColor: Record<string, string> = {
  vata: 'text-dosha-vata',
  pitta: 'text-dosha-pitta',
  kapha: 'text-dosha-kapha',
};
const doshaBg: Record<string, string> = {
  vata: 'bg-dosha-vata',
  pitta: 'bg-dosha-pitta',
  kapha: 'bg-dosha-kapha',
};

function draftKey(userId?: number | string) {
  return `${DRAFT_VERSION}_${userId ?? 'anon'}`;
}

interface DraftShape {
  answers: Record<string, string>;
  notes: Record<string, string>;
  index: number;
  savedAt: number;
  /** Set when this draft belongs to an in-progress ?edit=<id> session. */
  editId?: number | null;
}

export function AssessmentPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [stage, setStage] = useState<Stage>('loading');
  const [loadError, setLoadError] = useState<string | null>(null);
  const [bank, setBank] = useState<QuestionBank | null>(null);

  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [index, setIndex] = useState(0);
  const [noteOpen, setNoteOpen] = useState(false);

  const [resumeInfo, setResumeInfo] = useState<string | null>(null);
  const [completedCount, setCompletedCount] = useState(0);
  // Set when reopening a saved attempt via ?edit=<id> so finishing updates
  // that row in place instead of creating a duplicate attempt.
  const [editingId, setEditingId] = useState<number | null>(null);

  const [submitError, setSubmitError] = useState<string | null>(null);

  const hydrated = useRef(false);
  const draftTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const ordered = useMemo<AssessmentQuestion[]>(
    () => (bank ? [...bank.prakriti, ...bank.vikriti] : []),
    [bank]
  );
  const current = ordered[index];
  const criteria = bank?.completion_criteria;

  const essentialTotal = criteria?.required_questions ?? 0;
  const essentialAnswered = useMemo(
    () => ordered.filter(q => q.essential && answers[String(q.id)]).length,
    [ordered, answers]
  );
  const answeredCount = useMemo(
    () => ordered.filter(q => answers[String(q.id)]).length,
    [ordered, answers]
  );
  const canFinishEarly =
    essentialTotal > 0 && essentialAnswered >= Math.ceil(essentialTotal * 0.75);

  /* ---------------------------------------------------------------- load */
  const hydrate = useCallback(async () => {
    setStage('loading');
    setLoadError(null);
    try {
      const res = await fetch('/api/assessment/questions');
      if (!res.ok) throw new Error(`Question bank request failed (${res.status})`);
      const data: QuestionBank = await res.json();
      if (!data?.prakriti?.length || !data?.vikriti?.length) {
        throw new Error('Question bank came back empty');
      }
      setBank(data);

      // 1. ?edit=<id> -> reopen a saved attempt for editing
      const editId = searchParams.get('edit');
      if (editId) {
        // Uncommitted edits live in the local draft. Reuse it when it belongs
        // to this same attempt, so a refresh mid-edit does not silently roll
        // the user's changes back to the last saved server row.
        const stored = localStorage.getItem(draftKey(user?.id));
        if (stored) {
          try {
            const draft: DraftShape = JSON.parse(stored);
            if (draft && draft.editId != null && String(draft.editId) === editId) {
              setAnswers(draft.answers || {});
              setNotes(draft.notes || {});
              setEditingId(Number(editId));
              setIndex(Math.min(draft.index || 0, data.prakriti.length + data.vikriti.length - 1));
              setResumeInfo('Editing your saved answers. Nothing is overwritten until you finish.');
              setStage('questions');
              hydrated.current = true;
              return;
            }
          } catch {
            /* corrupted draft -> fall through to the saved server row */
          }
        }

        const token = localStorage.getItem('access_token');
        const r = await fetch(`/api/assessment/${editId}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (r.ok) {
          const body = await r.json();
          setAnswers(body.assessment.answers || {});
          setNotes(body.assessment.notes || {});
          setEditingId(typeof body.assessment.id === 'number' ? body.assessment.id : null);
          setIndex(0);
          setResumeInfo('Editing your saved answers. Nothing is overwritten until you finish.');
          setStage('questions');
          hydrated.current = true;
          return;
        }
      }

      // 2. local draft (instant, survives refresh even if the API is down)
      const stored = localStorage.getItem(draftKey(user?.id));
      if (stored) {
        try {
          const draft: DraftShape = JSON.parse(stored);
          if (draft && typeof draft === 'object' && Object.keys(draft.answers || {}).length) {
            setAnswers(draft.answers);
            setNotes(draft.notes || {});
            setIndex(Math.min(draft.index || 0, data.prakriti.length + data.vikriti.length - 1));
            setResumeInfo('Picked up where you left off.');
            setStage('questions');
            hydrated.current = true;
            return;
          }
        } catch {
          localStorage.removeItem(draftKey(user?.id));
        }
      }

      // 3. server-side draft (covers a new device / cleared storage)
      const token = localStorage.getItem('access_token');
      if (token) {
        const r = await fetch('/api/assessment/latest', {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (r.ok) {
          const body = await r.json();
          setCompletedCount(body.completed_count || 0);
          const draft = body.draft;
          if (draft && Object.keys(draft.answers || {}).length) {
            setAnswers(draft.answers);
            setNotes(draft.notes || {});
            setIndex(0);
            setResumeInfo('Restored your saved draft.');
            setStage('questions');
            hydrated.current = true;
            return;
          }
        }
      }

      setStage('welcome');
      hydrated.current = true;
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Could not load the questionnaire');
      setStage('error');
    }
  }, [searchParams, user?.id]);

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  /* ------------------------------------------------------- draft persist */
  useEffect(() => {
    if (!hydrated.current || !bank) return;
    localStorage.setItem(
      draftKey(user?.id),
      JSON.stringify({
        answers, notes, index, savedAt: Date.now(), editId: editingId,
      } satisfies DraftShape)
    );
  }, [answers, notes, index, bank, user?.id, editingId]);

  // Mirror the draft to SQLite too, debounced so typing a note stays snappy.
  // While reviewing or submitting there is nothing left to mirror -- and a
  // timer still pending from the last answer could otherwise fire AFTER the
  // completion POST and resurrect the draft that completion just consumed.
  // While editing a saved attempt the attempt row itself is the source of
  // truth, so mirroring a separate draft would only create a stale resume.
  useEffect(() => {
    if (!hydrated.current || !bank || Object.keys(answers).length === 0) return;
    if (stage === 'review' || stage === 'submitting' || editingId !== null) return;
    if (draftTimer.current) clearTimeout(draftTimer.current);
    draftTimer.current = setTimeout(() => {
      const token = localStorage.getItem('access_token');
      if (!token) return;
      fetch('/api/assessment/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ answers, notes, status: 'draft' }),
      }).catch(() => { /* local draft already covers refresh */ });
    }, 1200);
    return () => {
      if (draftTimer.current) clearTimeout(draftTimer.current);
    };
  }, [answers, notes, bank, stage, editingId]);

  /* ------------------------------------------------------------ actions */
  const selectOption = (optionId: string) => {
    if (!current) return;
    setResumeInfo(null);   // the user is interacting again; the note did its job
    setAnswers(prev => ({ ...prev, [String(current.id)]: optionId }));
  };

  const setNote = (text: string) => {
    if (!current) return;
    const key = String(current.id);
    setNotes(prev => {
      const next = { ...prev };
      if (text.trim()) next[key] = text;
      else delete next[key];
      return next;
    });
  };

  const goNext = () => {
    if (!current) return;
    const chosen = answers[String(current.id)];
    if (!chosen) {
      toast.error(current.essential
        ? 'Choose an option to continue — this question is required'
        : 'Choose an option, or skip this one');
      return;
    }
    if (index < ordered.length - 1) {
      setIndex(index + 1);
      setNoteOpen(false);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      setStage('review');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const goPrev = () => {
    if (index > 0) {
      setIndex(index - 1);
      setNoteOpen(false);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      setStage('welcome');
    }
  };

  const skipQuestion = () => {
    if (!current || current.essential) return;
    if (index < ordered.length - 1) {
      setIndex(index + 1);
      setNoteOpen(false);
    } else {
      setStage('review');
    }
  };

  const startOver = () => {
    setAnswers({});
    setNotes({});
    setIndex(0);
    setResumeInfo(null);
    setEditingId(null);
    localStorage.removeItem(draftKey(user?.id));
    setStage('welcome');
  };

  const finish = async () => {
    // Cancel any pending mirror synchronously: it must not fire after the
    // completion POST and recreate the draft that completion consumed.
    if (draftTimer.current) clearTimeout(draftTimer.current);
    setStage('submitting');
    setSubmitError(null);
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/assessment/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({
          answers,
          notes,
          status: 'completed',
          // Editing a saved attempt must update it in place, not fork a copy.
          ...(editingId ? { assessment_id: editingId } : {}),
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(body.message || body.error || `Saving failed (${res.status})`);
      }
      localStorage.removeItem(draftKey(user?.id));
      toast.success('Assessment saved');
      navigate('/results', {
        state: { assessmentId: body.assessment?.id },
        replace: true,
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Saving failed';
      setSubmitError(message);
      setStage('review');
      toast.error(message);
    }
  };

  /* ------------------------------------------------------------- renders */
  if (stage === 'loading') {
    return (
      <div className="min-h-screen bg-sage-50 flex items-center justify-center px-4">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-ayurveda-600 dark:text-ayurveda-400 animate-spin mx-auto mb-3" />
          <p className="text-sage-600">Loading your questionnaire…</p>
        </div>
      </div>
    );
  }

  if (stage === 'error') {
    return (
      <div className="min-h-screen bg-sage-50 py-12 px-4">
        <Card variant="elevated" padding="lg" className="max-w-lg mx-auto text-center">
          <AlertCircle className="w-10 h-10 text-red-500 mx-auto mb-4" />
          <h1 className="text-xl font-bold text-sage-900 mb-2">Couldn't load the questionnaire</h1>
          <p className="text-sage-600 mb-6">{loadError}</p>
          <div className="flex gap-3 justify-center">
            <Button onClick={() => hydrate()}>Try again</Button>
            <Button variant="secondary" onClick={() => navigate('/chat')}>
              Ask the assistant instead
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  if (stage === 'welcome' && bank) {
    return (
      <div className="min-h-screen bg-sage-50 py-10 px-4">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-2xl mx-auto"
        >
          <Card variant="elevated" padding="lg">
            <div className="text-center">
              <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center mx-auto mb-6">
                <ClipboardList className="w-10 h-10 text-white" />
              </div>
              <h1 className="text-3xl font-bold text-sage-900 mb-3">
                Prakriti &amp; Vikriti Assessment
              </h1>
              <p className="text-sage-600 mb-6 leading-relaxed">
                A traditional Ayurvedic wellness questionnaire. You'll answer{' '}
                <strong>{bank.completion_criteria.total_questions} questions</strong>, one at a
                time — Prakriti first (the constitution you were born with), then Vikriti (how
                you've been feeling lately). You can go back and change any answer, and your
                progress is saved as you go.
              </p>

              {resumeInfo && (
                <div className="mb-5 p-3 rounded-xl bg-ayurveda-50 dark:bg-ayurveda-950 border border-ayurveda-200 dark:border-ayurveda-900 text-sm text-ayurveda-800 dark:text-ayurveda-300 inline-flex items-center gap-2">
                  <Check className="w-4 h-4" /> {resumeInfo}
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6">
              <div className="p-4 rounded-xl border border-dosha-vata/25 bg-dosha-vata/5">
                <div className="flex items-center gap-2 mb-1">
                  <Brain className="w-5 h-5 text-dosha-vata" />
                  <span className="font-semibold text-dosha-vata">Prakriti</span>
                  <Badge variant="outline" size="sm">
                    {bank.completion_criteria.prakriti_questions} questions
                  </Badge>
                </div>
                <p className="text-sm text-sage-600">
                  Lifelong constitution — body frame, skin, digestion, sleep, temperament.
                  These answers don't change over time.
                </p>
              </div>
              <div className="p-4 rounded-xl border border-dosha-pitta/25 bg-dosha-pitta/5">
                <div className="flex items-center gap-2 mb-1">
                  <Target className="w-5 h-5 text-dosha-pitta" />
                  <span className="font-semibold text-dosha-pitta">Vikriti</span>
                  <Badge variant="outline" size="sm">
                    {bank.completion_criteria.vikriti_questions} questions
                  </Badge>
                </div>
                <p className="text-sm text-sage-600">
                  Current state — what's been bothering you over the last few weeks. This one
                  does change, and it's meant to.
                </p>
              </div>
            </div>

            <div className="p-4 rounded-xl bg-sage-50 border border-sage-200 mb-6">
              <h2 className="font-semibold text-sage-900 flex items-center gap-2 mb-2">
                <HelpCircle className="w-4 h-4 text-ayurveda-600 dark:text-ayurveda-400" />
                What's required
              </h2>
              <ul className="text-sm text-sage-600 space-y-1.5">
                <li className="flex gap-2">
                  <Check className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  {bank.completion_criteria.required_questions} questions are required,{' '}
                  {bank.completion_criteria.skippable_questions} can be skipped.
                </li>
                <li className="flex gap-2">
                  <Check className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  A result is only marked final once you've answered{' '}
                  {bank.completion_criteria.min_prakriti_pct}% of Prakriti and{' '}
                  {bank.completion_criteria.min_vikriti_pct}% of Vikriti — otherwise it's
                  clearly labelled preliminary.
                </li>
                <li className="flex gap-2">
                  <Check className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  Roughly 10–15 minutes. You can stop and come back — progress is saved.
                </li>
              </ul>
            </div>

            <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900 mb-6">
              <p className="text-sm text-amber-900 dark:text-amber-100 leading-relaxed">
                <strong className="font-semibold">What this is not:</strong>{' '}
                {bank.disclaimer}
              </p>
            </div>

            <div className="space-y-3">
              <Button
                size="lg"
                fullWidth
                onClick={() => {
                  setIndex(0);
                  setStage('questions');
                }}
              >
                <ArrowRight className="w-5 h-5" />
                Start the assessment
              </Button>

              <div className="flex flex-col sm:flex-row gap-3">
                {completedCount > 0 && (
                  <Button
                    variant="secondary"
                    fullWidth
                    className="flex-1"
                    onClick={() => navigate('/results')}
                  >
                    <History className="w-4 h-4" />
                    View my last result
                  </Button>
                )}
                <Button
                  variant="ghost"
                  fullWidth
                  className="flex-1"
                  onClick={() => navigate('/chat')}
                >
                  <MessageSquare className="w-4 h-4" />
                  Ask the assistant instead
                </Button>
              </div>
            </div>
          </Card>
        </motion.div>
      </div>
    );
  }

  if ((stage === 'review' || stage === 'submitting') && bank) {
    const missingRequired = ordered.filter(q => q.essential && !answers[String(q.id)]);
    const missingOptional = ordered.filter(q => !q.essential && !answers[String(q.id)]);
    const ready = missingRequired.length === 0;

    return (
      <div className="min-h-screen bg-sage-50 py-10 px-4">
        <div className="max-w-2xl mx-auto">
          <Card variant="elevated" padding="lg">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Check className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
                Review before you finish
              </CardTitle>
              <CardDescription>
                {answeredCount} of {bank.completion_criteria.total_questions} answered ·{' '}
                {essentialAnswered} of {essentialTotal} required
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <Progress
                value={(essentialAnswered / Math.max(essentialTotal, 1)) * 100}
                color={ready ? 'success' : 'warning'}
              />

              {missingRequired.length > 0 ? (
                <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900">
                  <p className="text-sm font-semibold text-amber-900 dark:text-amber-100 mb-2 flex items-center gap-2">
                    <AlertCircle className="w-4 h-4" />
                    {missingRequired.length} required question
                    {missingRequired.length > 1 ? 's' : ''} still unanswered
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {missingRequired.map(q => (
                      <button
                        key={q.id}
                        onClick={() => {
                          setIndex(ordered.findIndex(o => o.id === q.id));
                          setStage('questions');
                        }}
                        className="text-xs px-2.5 py-1.5 rounded-lg bg-card border border-amber-300 dark:border-amber-700 text-amber-900 dark:text-amber-100 hover:bg-amber-100 dark:hover:bg-amber-900 transition"
                      >
                        {q.domain}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="p-4 rounded-xl bg-green-50 dark:bg-green-950 border border-green-200 dark:border-green-900">
                  <p className="text-sm font-semibold text-green-800 dark:text-green-200 flex items-center gap-2">
                    <Check className="w-4 h-4" />
                    Every required question is answered — your result will be marked final.
                  </p>
                </div>
              )}

              {missingOptional.length > 0 && (
                <div className="text-sm text-sage-600">
                  <p className="font-medium text-sage-800 mb-1">
                    Skipped ({missingOptional.length}, optional):
                  </p>
                  <ul className="list-disc pl-5 space-y-0.5">
                    {missingOptional.map(q => (
                      <li key={q.id}>{q.question}</li>
                    ))}
                  </ul>
                </div>
              )}

              {submitError && (
                <div className="p-3 rounded-xl bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-900 text-sm text-red-700 dark:text-red-300">
                  {submitError}
                </div>
              )}

              <div className="space-y-3">
                <Button
                  fullWidth
                  size="lg"
                  loading={stage === 'submitting'}
                  disabled={!ready}
                  onClick={finish}
                >
                  {ready
                    ? 'Save and see my results'
                    : `Answer ${missingRequired.length} more to finish`}
                </Button>

                {!ready && canFinishEarly && (
                  <Button
                    variant="secondary"
                    fullWidth
                    loading={stage === 'submitting'}
                    onClick={finish}
                  >
                    Finish now with a preliminary result
                  </Button>
                )}

                <div className="flex gap-3">
                  <Button
                    variant="ghost"
                    className="flex-1"
                    onClick={() => {
                      const firstMissing = ordered.findIndex(q => !answers[String(q.id)]);
                      setIndex(firstMissing >= 0 ? firstMissing : Math.max(ordered.length - 1, 0));
                      setStage('questions');
                    }}
                  >
                    <ChevronLeft className="w-4 h-4" />
                    Keep answering
                  </Button>
                  <Button variant="ghost" className="flex-1" onClick={startOver}>
                    <RotateCcw className="w-4 h-4" />
                    Start over
                  </Button>
                </div>
              </div>

              <p className="text-xs text-sage-500 leading-relaxed border-t border-sage-100 pt-4">
                {bank.disclaimer}
              </p>
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }

  // ---------------------------------------------------------- questions
  if (!current || !bank) return null;
  const chosen = answers[String(current.id)];
  const isPrakriti = current.phase === 'prakriti';
  const progress = ((index + 1) / ordered.length) * 100;

  return (
    <div className="min-h-screen bg-sage-50 py-8 px-4">
      <div className="max-w-2xl mx-auto">
        {/* header / progress */}
        <div className="mb-5">
          <div className="flex items-center justify-between mb-2 gap-2">
            <span
              className={clsx(
                'text-sm font-semibold flex items-center gap-1.5',
                isPrakriti ? 'text-dosha-vata' : 'text-dosha-pitta'
              )}
            >
              {isPrakriti ? <Brain className="w-4 h-4" /> : <Target className="w-4 h-4" />}
              {isPrakriti ? 'Prakriti · lifelong' : 'Vikriti · last few weeks'}
            </span>
            <span className="text-sm font-medium text-sage-700" data-testid="question-counter">
              Question {index + 1} of {ordered.length}
            </span>
          </div>
          <Progress value={progress} className="h-2" />
          <div className="flex items-center justify-between mt-1.5 text-xs text-sage-500">
            <span>{answeredCount} answered</span>
            <span>{essentialAnswered}/{essentialTotal} required</span>
          </div>
        </div>

        {/* A restored draft deserves a visible acknowledgement: the welcome
            screen (where this note also lives) is skipped when a draft exists. */}
        {resumeInfo && (
          <div
            className="flex items-center gap-1.5 text-xs text-ayurveda-700 dark:text-ayurveda-300 bg-ayurveda-50 dark:bg-ayurveda-950 border border-ayurveda-100 rounded-lg px-2.5 py-1.5 mb-3"
            data-testid="resume-note"
          >
            <Check className="w-3.5 h-3.5 flex-shrink-0" />
            {resumeInfo}
          </div>
        )}

        <AnimatePresence mode="wait">
          <motion.div
            key={current.id}
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.18 }}
          >
            <Card variant="elevated" padding="lg">
              <div className="mb-1 flex items-center gap-2 flex-wrap">
                <Badge variant="secondary" size="sm" className="capitalize">
                  {current.domain.replace(/[_-]/g, ' ')}
                </Badge>
                {!current.essential && (
                  <Badge variant="outline" size="sm">Optional — you can skip</Badge>
                )}
                {notes[String(current.id)] && (
                  <Badge variant="success" size="sm">Note added</Badge>
                )}
              </div>

              <h2 className="text-xl font-semibold text-sage-900 mt-2 mb-2 leading-snug">
                {current.question}
              </h2>
              <p className="text-sm text-sage-500 mb-5">{current.purpose}</p>

              {/* options */}
              <div
                role="radiogroup"
                aria-label={current.question}
                className="grid grid-cols-1 gap-3"
              >
                {current.options.map((option, i) => {
                  const selected = chosen === option.id;
                  const Icon = option.dosha && doshaIcon[option.dosha];
                  return (
                    <button
                      key={option.id}
                      role="radio"
                      aria-checked={selected}
                      onClick={() => selectOption(option.id)}
                      className={clsx(
                        'w-full text-left p-4 rounded-xl border-2 transition-all duration-150',
                        'hover:border-ayurveda-400 hover:bg-ayurveda-50/60 dark:hover:bg-ayurveda-950/60',
                        'focus:outline-none focus:ring-2 focus:ring-ayurveda-400 focus:ring-offset-1',
                        selected
                          ? 'border-ayurveda-500 bg-ayurveda-50 dark:bg-ayurveda-950 shadow-sm'
                          : 'border-sage-200 bg-card'
                      )}
                    >
                      <div className="flex items-start gap-3">
                        {Icon && option.dosha ? (
                          <span
                            className={clsx(
                              'w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 text-on',
                              doshaBg[option.dosha]
                            )}
                          >
                            <Icon className="w-4 h-4" />
                          </span>
                        ) : (
                          <span
                            className={clsx(
                              'w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 text-sm font-bold',
                              selected
                                ? 'bg-ayurveda-600 text-white'
                                : 'bg-sage-100 text-sage-500'
                            )}
                          >
                            {selected ? <Check className="w-4 h-4" /> : String.fromCharCode(65 + i)}
                          </span>
                        )}
                        <span className="flex-1">
                          <span className="block text-sage-900 font-medium leading-snug">
                            {option.text}
                          </span>
                          {option.dosha && option.dosha !== 'balanced' && (
                            <span className={clsx('text-xs capitalize mt-1 block', doshaColor[option.dosha])}>
                              leans {option.dosha}
                            </span>
                          )}
                          {option.dosha === 'balanced' && (
                            <span className="text-xs text-sage-500 mt-1 block">
                              balanced / mixed
                            </span>
                          )}
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>

              {/* optional free-text note */}
              <div className="mt-4">
                {noteOpen ? (
                  <div>
                    <textarea
                      value={notes[String(current.id)] || ''}
                      onChange={e => setNote(e.target.value)}
                      placeholder="Anything else you want to remember about this answer? (optional)"
                      rows={2}
                      maxLength={500}
                      className="w-full rounded-xl border border-sage-300 px-3 py-2 text-sm text-sage-800 placeholder:text-sage-400 focus:outline-none focus:ring-2 focus:ring-ayurveda-400 resize-none"
                    />
                    <div className="flex justify-between items-center mt-1">
                      <span className="text-xs text-sage-400">
                        {(notes[String(current.id)] || '').length}/500
                      </span>
                      <button
                        onClick={() => setNoteOpen(false)}
                        className="text-xs text-sage-500 hover:text-sage-700"
                      >
                        Done
                      </button>
                    </div>
                  </div>
                ) : (
                  <button
                    onClick={() => setNoteOpen(true)}
                    className="text-sm text-ayurveda-700 dark:text-ayurveda-300 hover:text-ayurveda-800 dark:hover:text-ayurveda-200 underline underline-offset-2"
                  >
                    {notes[String(current.id)]
                      ? 'Edit your note for this question'
                      : 'Add a note (optional)'}
                  </button>
                )}
              </div>

              {/* nav */}
              <div className="flex items-center gap-3 mt-6 pt-5 border-t border-sage-100">
                <Button variant="secondary" onClick={goPrev}>
                  <ChevronLeft className="w-4 h-4" />
                  {index === 0 ? 'Welcome' : 'Back'}
                </Button>

                <div className="flex-1" />

                {!current.essential && (
                  <Button variant="ghost" onClick={skipQuestion}>
                    Skip
                  </Button>
                )}
                <Button onClick={goNext} disabled={!chosen}>
                  {index === ordered.length - 1 ? 'Review' : 'Continue'}
                  <ChevronRight className="w-4 h-4" />
                </Button>
              </div>

              {index === ordered.length - 1 && canFinishEarly && (
                <button
                  onClick={() => setStage('review')}
                  className="w-full mt-3 text-sm text-sage-500 hover:text-sage-700"
                >
                  Jump to review now
                </button>
              )}
            </Card>
          </motion.div>
        </AnimatePresence>

        <div className="flex justify-between mt-4 text-xs text-sage-400">
          <span>
            Progress is saved automatically — refresh or come back later and you'll carry on
            from here.
          </span>
          <button onClick={startOver} className="hover:text-sage-600 underline">
            Start over
          </button>
        </div>
      </div>
    </div>
  );
}

export default AssessmentPage;
