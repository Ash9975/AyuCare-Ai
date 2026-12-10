'use client';

import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Plus, Loader2, AlertTriangle, TrendingUp, ChevronDown, ChevronRight,
  Calendar, CheckCircle, ArrowRight,
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import {
  AssessmentSummary, fetchHistory, fetchProgress,
} from '../lib/symptomApi';

interface ProgressData {
  runs: any[];
  total: number;
  symptom_frequency: any[];
  recurring_symptoms: any[];
  outcomes: Record<string, number>;
  note: string;
}

function statusBadge(status: string) {
  if (status === 'escalated') return <Badge variant="error" size="sm">Safety escalation</Badge>;
  if (status === 'insufficient_information') {
    return <Badge variant="warning" size="sm">Not enough to rank</Badge>;
  }
  return <Badge variant="success" size="sm">Completed</Badge>;
}

function outcomeBadge(outcome: string | null) {
  if (!outcome) return <Badge variant="outline" size="sm">No follow-up yet</Badge>;
  const map: Record<string, { label: string; variant: 'success' | 'warning' | 'error' }> = {
    improved: { label: 'Improved', variant: 'success' },
    same: { label: 'About the same', variant: 'warning' },
    worsened: { label: 'Worsened', variant: 'error' },
    flared_up: { label: 'Flared up', variant: 'error' },
  };
  const entry = map[outcome] || { label: outcome, variant: 'warning' as const };
  return <Badge variant={entry.variant} size="sm">{entry.label}</Badge>;
}

export function SymptomHistoryPage() {
  const [history, setHistory] = useState<AssessmentSummary[]>([]);
  const [progress, setProgress] = useState<ProgressData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [compareOpen, setCompareOpen] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [hist, prog] = await Promise.all([fetchHistory(50), fetchProgress()]);
      setHistory(hist.assessments);
      setProgress(prog);
    } catch {
      setError('Could not load your assessment history. Please try again.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  if (loading) {
    return (
      <div className="min-h-[50vh] flex items-center justify-center text-sage-500">
        <Loader2 className="w-6 h-6 animate-spin mr-2" /> Loading your assessments…
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-[50vh] flex flex-col items-center justify-center gap-4 text-center">
        <AlertTriangle className="w-10 h-10 text-amber-500" />
        <p className="text-sage-600">{error}</p>
        <Button variant="secondary" onClick={load}>Retry</Button>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-sage-50">
      <header className="bg-card border-b border-sage-100 sticky top-0 z-30">
        <div className="container-main px-4 py-4 flex items-center justify-between gap-4">
          <div>
            <h1 className="font-display text-xl font-bold text-sage-900">
              Previous Assessments
            </h1>
            <p className="text-sm text-sage-500">
              {history.length
                ? `${history.length} assessment${history.length === 1 ? '' : 's'} — compare symptoms over time`
                : 'Your symptom checks will appear here'}
            </p>
          </div>
          <Link to="/symptoms">
            <Button size="sm"><Plus className="w-4 h-4 mr-1.5" /> New check</Button>
          </Link>
        </div>
      </header>

      <main className="container-main px-4 py-6 max-w-5xl">
        {history.length === 0 ? (
          <div className="bg-card rounded-2xl border border-sage-200 p-10 text-center">
            <div className="w-16 h-16 rounded-full bg-ayurveda-50 dark:bg-ayurveda-950 flex items-center justify-center mx-auto mb-4">
              <TrendingUp className="w-8 h-8 text-ayurveda-500" />
            </div>
            <h2 className="font-display text-lg font-bold text-sage-900 mb-2">
              No assessments yet
            </h2>
            <p className="text-sage-500 mb-6 max-w-md mx-auto">
              Check your symptoms to get possible conditions with an explanation and
              personalised care guidance — then come back to see how things went.
            </p>
            <Link to="/symptoms">
              <Button><Plus className="w-4 h-4 mr-2" /> Check your symptoms</Button>
            </Link>
          </div>
        ) : (
          <>
            {/* ------------------------------------------- progress over time */}
            {progress && progress.total >= 2 && (
              <motion.section
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-card rounded-2xl border border-sage-200 p-5 mb-6"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2.5">
                    <div className="w-9 h-9 rounded-xl bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center">
                      <TrendingUp className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
                    </div>
                    <div>
                      <h2 className="font-semibold text-sage-900">Health Progress</h2>
                      <p className="text-sm text-sage-500">
                        Comparing your {progress.total} assessments
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={() => setCompareOpen((v) => !v)}
                    className="text-sm text-ayurveda-600 dark:text-ayurveda-400 hover:underline flex items-center gap-1"
                    aria-expanded={compareOpen}
                  >
                    {compareOpen ? 'Hide comparison' : 'Compare symptoms'}
                    {compareOpen
                      ? <ChevronDown className="w-4 h-4" />
                      : <ChevronRight className="w-4 h-4" />}
                  </button>
                </div>

                {/* Recurring symptoms — the core "over time" signal */}
                {progress.recurring_symptoms.length > 0 ? (
                  <div className="p-3 rounded-xl bg-ayurveda-50/60 dark:bg-ayurveda-950/60 border border-ayurveda-100 mb-3">
                    <p className="text-xs font-semibold text-ayurveda-700 dark:text-ayurveda-300 uppercase tracking-wide mb-2">
                      Symptoms you have reported more than once
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {progress.recurring_symptoms.map((entry: any) => (
                        <span
                          key={entry.symptom}
                          className="px-3 py-1 rounded-full bg-card border border-ayurveda-200 dark:border-ayurveda-900 text-ayurveda-800 dark:text-ayurveda-300 text-sm"
                          title={`First seen ${new Date(entry.first_seen).toLocaleDateString()} · last ${new Date(entry.last_seen).toLocaleDateString()}`}
                        >
                          {entry.symptom}
                          <span className="ml-1.5 text-xs text-ayurveda-600 dark:text-ayurveda-400">×{entry.count}</span>
                        </span>
                      ))}
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-sage-500 mb-3">
                    No symptoms have repeated across assessments yet.
                  </p>
                )}

                {/* Outcomes roll-up */}
                {Object.keys(progress.outcomes).length > 0 && (
                  <div className="flex flex-wrap gap-2 mb-3">
                    {Object.entries(progress.outcomes).map(([key, count]) => (
                      <span key={key} className="text-xs px-2.5 py-1 rounded-full bg-sage-100 text-sage-600 capitalize">
                        {key.replace('_', ' ')}: {count}
                      </span>
                    ))}
                  </div>
                )}

                <p className="text-xs text-sage-400">{progress.note}</p>

                {/* Side-by-side comparison table */}
                {compareOpen && (
                  <div className="mt-4 overflow-x-auto border-t border-sage-100 pt-4">
                    <table className="w-full text-sm min-w-[640px]">
                      <thead>
                        <tr className="text-left text-xs uppercase tracking-wide text-sage-400">
                          <th className="py-2 pr-3">Date</th>
                          <th className="py-2 pr-3">Symptoms reported</th>
                          <th className="py-2 pr-3">Top suggestion</th>
                          <th className="py-2 pr-3">Follow-up</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-sage-100">
                        {progress.runs.map((run) => (
                          <tr key={run.id} className="align-top">
                            <td className="py-2.5 pr-3 text-sage-500 whitespace-nowrap">
                              <Link
                                to={`/symptoms/${run.id}`}
                                className="text-ayurveda-600 dark:text-ayurveda-400 hover:underline flex items-center gap-1"
                              >
                                <Calendar className="w-3.5 h-3.5" />
                                {run.created_at ? new Date(run.created_at).toLocaleDateString() : '—'}
                              </Link>
                            </td>
                            <td className="py-2.5 pr-3 text-sage-700">
                              {run.symptoms.join(', ') || '—'}
                            </td>
                            <td className="py-2.5 pr-3 text-sage-700">
                              {run.top_condition || (
                                <span className="text-sage-400">Stopped by safety screening</span>
                              )}
                            </td>
                            <td className="py-2.5 pr-3">{outcomeBadge(run.outcome)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </motion.section>
            )}

            {/* ------------------------------------------- history list */}
            <div className="space-y-3">
              {history.map((row, i) => (
                <motion.div
                  key={row.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.04 }}
                >
                  <Link
                    to={`/symptoms/${row.id}`}
                    className="block bg-card rounded-2xl border border-sage-200 p-4 hover:border-ayurveda-300 dark:hover:border-ayurveda-700 hover:shadow-sm transition-all"
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2 mb-1.5">
                          <span className="text-sm font-medium text-sage-900">
                            {row.created_at ? new Date(row.created_at).toLocaleString() : '—'}
                          </span>
                          {statusBadge(row.status)}
                          {row.safety_decision && row.safety_decision !== 'routine' && (
                            <Badge variant="warning" size="sm">{row.safety_decision} screen</Badge>
                          )}
                          {row.information_level && (
                            <Badge variant="outline" size="sm">
                              {row.information_level} info
                            </Badge>
                          )}
                        </div>

                        <div className="flex flex-wrap gap-1.5 mb-1.5">
                          {row.reported_labels.slice(0, 6).map((label) => (
                            <span
                              key={label}
                              className="px-2 py-0.5 rounded-full bg-sage-100 text-sage-600 text-xs"
                            >
                              {label}
                            </span>
                          ))}
                          {row.reported_labels.length > 6 && (
                            <span className="text-xs text-sage-400 self-center">
                              +{row.reported_labels.length - 6} more
                            </span>
                          )}
                        </div>

                        {row.top_condition ? (
                          <p className="text-sm text-sage-600">
                            Top suggestion:{' '}
                            <span className="font-medium text-sage-900">{row.top_condition}</span>
                            {row.candidates.length > 1 && (
                              <span className="text-sage-400">
                                {' '}(+{row.candidates.length - 1} other
                                {row.candidates.length - 1 === 1 ? '' : 's'})
                              </span>
                            )}
                          </p>
                        ) : row.status === 'insufficient_information' ? (
                          <p className="text-sm text-amber-700 dark:text-amber-300">
                            Not enough consistent information — no condition was
                            ranked
                          </p>
                        ) : (
                          <p className="text-sm text-red-600 dark:text-red-400">
                            Stopped by safety screening — no conditions were suggested
                          </p>
                        )}
                      </div>

                      <div className="flex flex-col items-end gap-2 flex-shrink-0">
                        {outcomeBadge(row.outcome)}
                        <ArrowRight className="w-4 h-4 text-sage-300" />
                      </div>
                    </div>
                  </Link>
                </motion.div>
              ))}
            </div>

            <p className="mt-6 text-xs text-sage-400 leading-relaxed flex items-start gap-1.5">
              <CheckCircle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
              Past suggestions are not confirmed diagnoses. Each row shows what the
              model suggested at the time and what you later reported — nothing more.
            </p>
          </>
        )}
      </main>
    </div>
  );
}

export default SymptomHistoryPage;
