'use client';

import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Search, X, AlertTriangle, ArrowRight, ArrowLeft, Stethoscope, ChevronDown, Loader2, Info } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import {
  CatalogResponse, FollowupQuestion, PreviewResponse, SafetyDecision,
  fetchCatalog, previewAssessment, runAssessment,
} from '../lib/symptomApi';

type Step = 'symptoms' | 'questions' | 'review';

export function SymptomCheckPage() {
  const navigate = useNavigate();

  // --- step 1: symptom entry -------------------------------------------
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<string[]>([]);
  const [selectedLabels, setSelectedLabels] = useState<Record<string, string>>({});
  const [freeText, setFreeText] = useState('');
  const [expandedCategory, setExpandedCategory] = useState<string | null>(null);

  // --- step 2: follow-up questions --------------------------------------
  const [step, setStep] = useState<Step>('symptoms');
  const [questions, setQuestions] = useState<FollowupQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [previewSafety, setPreviewSafety] = useState<SafetyDecision | null>(null);
  const [previewNotes, setPreviewNotes] = useState<string[]>([]);

  // --- submit -----------------------------------------------------------
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchCatalog()
      .then((data) => { if (!cancelled) setCatalog(data); })
      .catch(() => { if (!cancelled) setCatalog(null); });
    return () => { cancelled = true; };
  }, []);

  const filteredCategories = useMemo(() => {
    if (!catalog) return [];
    const needle = search.trim().toLowerCase();
    if (!needle) return catalog.categories;
    return catalog.categories
      .map((cat) => ({
        ...cat,
        symptoms: cat.symptoms.filter(
          (s) =>
            s.label.toLowerCase().includes(needle) ||
            s.key.toLowerCase().includes(needle),
        ),
      }))
      .filter((cat) => cat.symptoms.length > 0);
  }, [catalog, search]);

  const toggleSymptom = (key: string, label: string) => {
    setSelected((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key],
    );
    setSelectedLabels((prev) => {
      const next = { ...prev };
      if (next[key]) delete next[key];
      else next[key] = label;
      return next;
    });
  };

  const removeSymptom = (key: string) => {
    setSelected((prev) => prev.filter((k) => k !== key));
    setSelectedLabels((prev) => {
      const next = { ...prev };
      delete next[key];
      return next;
    });
  };

  // Step 1 -> 2: ask the backend which questions apply, and run the early
  // safety screen so a red flag surfaces before the questionnaire.
  const goToQuestions = async () => {
    setError(null);
    if (selected.length === 0 && !freeText.trim()) {
      setError('Pick at least one symptom, or describe what you feel in your own words.');
      return;
    }
    setSubmitting(true);
    try {
      const preview: PreviewResponse = await previewAssessment({
        symptoms: selected,
        free_text: freeText.trim(),
      });
      setQuestions(preview.questions);
      setPreviewSafety(preview.safety);
      setPreviewNotes(
        preview.unknown_symptoms.length
          ? [`We did not recognise: ${preview.unknown_symptoms.join(', ')}. You can still continue.`]
          : [],
      );
      setStep('questions');
    } catch (err: any) {
      setError(err?.message || 'We could not prepare the questions. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const answerQuestion = (id: string, value: string) => {
    setAnswers((prev) => ({ ...prev, [id]: value }));
  };

  // Step 2 -> 3: the server screens again, runs the model, and saves.
  const submit = async () => {
    setError(null);
    setSubmitting(true);
    try {
      const { assessment } = await runAssessment({
        symptoms: selected,
        free_text: freeText.trim(),
        answers,
      });
      navigate(`/symptoms/${assessment.id}`);
    } catch (err: any) {
      if (err?.code === 'no_match') {
        setError(
          'We could not match what you described to a symptom the model knows. Try picking from the list, or describe it differently.',
        );
        setStep('symptoms');
      } else {
        setError(err?.message || 'Something went wrong running the assessment. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  const answeredCount = questions.filter((q) => answers[q.id]).length;

  return (
    <div className="min-h-screen bg-sage-50">
      {/* Header with step indicator */}
      <header className="bg-card border-b border-sage-100 sticky top-0 z-30">
        <div className="container-main px-4 py-4">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h1 className="font-display text-xl font-bold text-sage-900">
                Check Your Symptoms
              </h1>
              <p className="text-sm text-sage-500">
                Tell us what you feel — we screen for red flags first, then look for possible conditions.
              </p>
            </div>
            <div className="hidden sm:flex items-center gap-2 text-sm">
              {(['symptoms', 'questions', 'review'] as Step[]).map((s, i) => {
                const active = step === s;
                const done =
                  (s === 'symptoms' && step !== 'symptoms') ||
                  (s === 'questions' && step === 'review');
                return (
                  <span key={s} className="flex items-center gap-2">
                    {i > 0 && <span className="w-6 h-px bg-sage-200" />}
                    <span
                      className={
                        active
                          ? 'px-3 py-1 rounded-full bg-ayurveda-600 text-white font-medium'
                          : done
                            ? 'px-3 py-1 rounded-full bg-ayurveda-50 dark:bg-ayurveda-950 text-ayurveda-700 dark:text-ayurveda-300 font-medium'
                            : 'px-3 py-1 rounded-full bg-sage-100 text-sage-500 font-medium'
                      }
                    >
                      {i + 1}. {s === 'symptoms' ? 'Symptoms' : s === 'questions' ? 'Questions' : 'Review'}
                    </span>
                  </span>
                );
              })}
            </div>
          </div>
        </div>
      </header>

      <main className="container-main px-4 py-6 max-w-4xl">
        {error && (
          <div
            role="alert"
            className="mb-4 p-4 rounded-xl bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-300 text-sm flex items-start gap-2"
          >
            <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {previewNotes.map((note) => (
          <div
            key={note}
            className="mb-4 p-3 rounded-xl bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900 text-amber-800 dark:text-amber-200 text-sm flex items-start gap-2"
          >
            <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
            <span>{note}</span>
          </div>
        ))}

        {/* ================================================== STEP 1 */}
        {step === 'symptoms' && (
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
            {/* Selected symptoms */}
            <div className="bg-card rounded-2xl border border-sage-200 p-5 mb-4">
              <h2 className="font-semibold text-sage-900 mb-1">What are you feeling?</h2>
              <p className="text-sm text-sage-500 mb-4">
                Pick from the list below, or type it in your own words.
              </p>

              {selected.length > 0 ? (
                <div className="flex flex-wrap gap-2 mb-4">
                  {selected.map((key) => (
                    <span
                      key={key}
                      className="inline-flex items-center gap-1.5 pl-3 pr-2 py-1.5 rounded-full bg-ayurveda-50 dark:bg-ayurveda-950 border border-ayurveda-200 dark:border-ayurveda-900 text-ayurveda-800 dark:text-ayurveda-300 text-sm font-medium"
                    >
                      {selectedLabels[key] || key}
                      <button
                        onClick={() => removeSymptom(key)}
                        aria-label={`Remove ${selectedLabels[key] || key}`}
                        className="p-0.5 rounded-full hover:bg-ayurveda-100 dark:hover:bg-ayurveda-900"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-sage-400 mb-4">No symptoms selected yet.</p>
              )}

              {/* Free text */}
              <label htmlFor="symptom-free-text" className="label">Or describe it</label>
              <textarea
                id="symptom-free-text"
                value={freeText}
                onChange={(e) => setFreeText(e.target.value)}
                rows={2}
                placeholder="e.g. I have a headache and feel nauseous since yesterday"
                className="input resize-none"
              />

              {/* Search */}
              <div className="relative mt-4">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-sage-400" />
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search symptoms…"
                  aria-label="Search symptoms"
                  className="input pl-10"
                />
              </div>
            </div>

            {/* Symptom catalog grouped by category */}
            <div className="bg-card rounded-2xl border border-sage-200 overflow-hidden">
              {!catalog ? (
                <div className="p-8 text-center text-sage-500 flex items-center justify-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin" /> Loading symptoms…
                </div>
              ) : filteredCategories.length === 0 ? (
                <div className="p-8 text-center text-sage-500">
                  No symptoms match “{search}”. Try a different word, or describe it above.
                </div>
              ) : (
                filteredCategories.map((cat) => {
                  const open = expandedCategory === cat.name || (!!search && !expandedCategory);
                  return (
                    <div key={cat.name} className="border-b border-sage-100 last:border-b-0">
                      <button
                        onClick={() => setExpandedCategory(open && !search ? null : cat.name)}
                        className="w-full flex items-center justify-between px-5 py-3.5 hover:bg-sage-50 text-left"
                        aria-expanded={open}
                      >
                        <span className="font-medium text-sage-900 capitalize">
                          {cat.name.replace(/_/g, ' ')}
                          <span className="ml-2 text-xs font-normal text-sage-400">
                            {cat.symptoms.length}
                          </span>
                        </span>
                        <ChevronDown
                          className={`w-4 h-4 text-sage-400 transition-transform ${open ? 'rotate-180' : ''}`}
                        />
                      </button>
                      {open && (
                        <div className="px-5 pb-4 flex flex-wrap gap-2">
                          {cat.symptoms.map((s) => {
                            const on = selected.includes(s.key);
                            return (
                              <button
                                key={s.key}
                                onClick={() => toggleSymptom(s.key, s.label)}
                                aria-pressed={on}
                                className={
                                  on
                                    ? 'px-3 py-1.5 rounded-full bg-ayurveda-600 text-white text-sm font-medium flex items-center gap-1.5'
                                    : 'px-3 py-1.5 rounded-full bg-sage-100 text-sage-700 text-sm hover:bg-ayurveda-50 dark:hover:bg-ayurveda-950 hover:text-ayurveda-700 dark:hover:text-ayurveda-300 flex items-center gap-1.5'
                                }
                              >
                                {on && <X className="w-3 h-3" />}
                                {s.label}
                              </button>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>

            <div className="mt-6 flex justify-end">
              <Button onClick={goToQuestions} disabled={submitting} className="px-6">
                {submitting ? (
                  <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Preparing…</>
                ) : (
                  <>Continue <ArrowRight className="w-4 h-4 ml-2" /></>
                )}
              </Button>
            </div>
          </motion.div>
        )}

        {/* ================================================== STEP 2 */}
        {step === 'questions' && (
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
            {/* Safety banner if the early screen flagged something */}
            {previewSafety && previewSafety.alerts.length > 0 && (
              <div
                className={`mb-4 p-4 rounded-xl border flex items-start gap-3 ${
                  previewSafety.blocked
                    ? 'bg-red-50 dark:bg-red-950 border-red-200 dark:border-red-900 text-red-800 dark:text-red-200'
                    : 'bg-amber-50 dark:bg-amber-950 border-amber-200 dark:border-amber-900 text-amber-800 dark:text-amber-200'
                }`}
              >
                <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" />
                <div className="text-sm">
                  <p className="font-semibold mb-1">
                    {previewSafety.blocked
                      ? 'Some of what you described needs urgent attention'
                      : 'A couple of things you reported are worth watching closely'}
                  </p>
                  <ul className="list-disc pl-5 space-y-0.5">
                    {previewSafety.alerts.map((a) => (
                      <li key={a.code}>{a.title}</li>
                    ))}
                  </ul>
                  {previewSafety.blocked && (
                    <p className="mt-2 font-medium">
                      If this is happening now, please seek emergency care rather than
                      waiting for an assessment.
                    </p>
                  )}
                </div>
              </div>
            )}

            <div className="bg-card rounded-2xl border border-sage-200 p-5 mb-4">
              <h2 className="font-semibold text-sage-900 mb-1">A few quick questions</h2>
              <p className="text-sm text-sage-500 mb-1">
                Tap an answer for each. These shape how your symptoms are interpreted.
              </p>
              <p className="text-xs text-sage-400 mb-4">
                {answeredCount} of {questions.length} answered
                {answeredCount < questions.length && ' — you can skip any you are unsure about'}
              </p>

              {questions.length === 0 ? (
                <p className="text-sm text-sage-500">
                  No extra questions for these symptoms — you can go straight to the review.
                </p>
              ) : (
                <div className="space-y-5">
                  {questions.map((q) => (
                    <fieldset key={q.id}>
                      <legend className="text-sm font-medium text-sage-800 mb-2">
                        {q.question}
                      </legend>
                      <div className="flex flex-wrap gap-2">
                        {q.options.map((opt) => {
                          const on = answers[q.id] === opt.id;
                          return (
                            <button
                              key={opt.id}
                              type="button"
                              onClick={() => answerQuestion(q.id, opt.id)}
                              aria-pressed={on}
                              className={
                                on
                                  ? 'px-4 py-2 rounded-xl bg-ayurveda-600 text-white text-sm font-medium'
                                  : 'px-4 py-2 rounded-xl bg-sage-100 text-sage-700 text-sm hover:bg-ayurveda-50 dark:hover:bg-ayurveda-950 hover:text-ayurveda-700 dark:hover:text-ayurveda-300'
                              }
                            >
                              {opt.label}
                            </button>
                          );
                        })}
                      </div>
                    </fieldset>
                  ))}
                </div>
              )}
            </div>

            <div className="flex justify-between">
              <Button variant="ghost" onClick={() => setStep('symptoms')}>
                <ArrowLeft className="w-4 h-4 mr-2" /> Back
              </Button>
              <Button onClick={() => setStep('review')} className="px-6">
                Review <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            </div>
          </motion.div>
        )}

        {/* ================================================== STEP 3 */}
        {step === 'review' && (
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
            <div className="bg-card rounded-2xl border border-sage-200 p-5 mb-4">
              <h2 className="font-semibold text-sage-900 mb-4">Ready to check</h2>

              <div className="mb-4">
                <p className="text-xs uppercase tracking-wide text-sage-400 mb-2">
                  Symptoms ({selected.length + (freeText.trim() ? 1 : 0)})
                </p>
                <div className="flex flex-wrap gap-2">
                  {selected.map((key) => (
                    <Badge key={key} variant="secondary" size="sm">
                      {selectedLabels[key] || key}
                    </Badge>
                  ))}
                  {freeText.trim() && (
                    <Badge variant="outline" size="sm">“{freeText.trim()}”</Badge>
                  )}
                </div>
              </div>

              <div className="mb-4">
                <p className="text-xs uppercase tracking-wide text-sage-400 mb-2">
                  Answers ({answeredCount})
                </p>
                {answeredCount === 0 ? (
                  <p className="text-sm text-sage-500">No follow-up answers — we will use your symptoms alone.</p>
                ) : (
                  <ul className="text-sm text-sage-700 space-y-1">
                    {questions
                      .filter((q) => answers[q.id])
                      .map((q) => {
                        const opt = q.options.find((o) => o.id === answers[q.id]);
                        return (
                          <li key={q.id} className="flex justify-between gap-4 border-b border-sage-50 pb-1">
                            <span className="text-sage-500">{q.question}</span>
                            <span className="font-medium text-right">{opt?.label || answers[q.id]}</span>
                          </li>
                        );
                      })}
                  </ul>
                )}
              </div>

              <div className="p-3 rounded-xl bg-sage-50 border border-sage-100 text-sm text-sage-600 flex items-start gap-2">
                <Stethoscope className="w-4 h-4 mt-0.5 flex-shrink-0 text-sage-400" />
                <span>
                  Safety screening runs first. If anything you reported needs urgent
                  care, we will tell you straight away instead of showing a routine
                  assessment.
                </span>
              </div>
            </div>

            <div className="flex justify-between">
              <Button variant="ghost" onClick={() => setStep('questions')}>
                <ArrowLeft className="w-4 h-4 mr-2" /> Back
              </Button>
              <Button onClick={submit} disabled={submitting} className="px-6">
                {submitting ? (
                  <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Checking…</>
                ) : (
                  <>Check my symptoms <ArrowRight className="w-4 h-4 ml-2" /></>
                )}
              </Button>
            </div>
          </motion.div>
        )}
      </main>
    </div>
  );
}

export default SymptomCheckPage;
