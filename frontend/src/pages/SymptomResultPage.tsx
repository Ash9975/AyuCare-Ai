'use client';

import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  AlertTriangle, ChevronDown, ChevronRight, Sparkles, Loader2,
  ArrowRight, CheckCircle, Activity, ShieldAlert, RefreshCw, BookOpen,
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import {
  Assessment, ConditionCard, AssessmentResult,
  fetchAssessment, explainAssessment, saveFollowup,
  GuidanceSource, DietItem, HerbItem, MedicineItem,
} from '../lib/symptomApi';

// ------------------------------------------------------------ expandable
function Expandable({
  title,
  children,
  defaultOpen = false,
  count,
}: {
  title: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
  count?: number;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border-t border-sage-100 first:border-t-0">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between py-3 text-left hover:bg-sage-50 px-1 -mx-1 rounded"
        aria-expanded={open}
      >
        <span className="text-sm font-medium text-sage-800">
          {title}
          {count !== undefined && (
            <span className="ml-1.5 text-xs font-normal text-sage-400">({count})</span>
          )}
        </span>
        {open
          ? <ChevronDown className="w-4 h-4 text-sage-400" />
          : <ChevronRight className="w-4 h-4 text-sage-400" />}
      </button>
      {open && <div className="pb-4 text-sm text-sage-700">{children}</div>}
    </div>
  );
}

function Bullets({ items }: { items: string[] }) {
  if (!items || items.length === 0) return <p className="text-sage-400">Nothing noted.</p>;
  return (
    <ul className="space-y-1.5">
      {items.map((item, i) => (
        <li key={i} className="flex items-start gap-2">
          <span className="mt-1.5 w-1 h-1 rounded-full bg-sage-400 flex-shrink-0" />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

// ---------------------------------------------------------------- sources
function SourcesSection({ result }: { result: AssessmentResult }) {
  const sources = result.sources;
  if (!sources) return null;
  return (
    <div className="mt-6 bg-card rounded-2xl border border-sage-200 p-5">
      <div className="flex items-center gap-2.5 mb-2">
        <div className="w-9 h-9 rounded-xl bg-sage-100 flex items-center justify-center">
          <BookOpen className="w-5 h-5 text-sage-600" />
        </div>
        <div>
          <h2 className="font-display text-base font-bold text-sage-900">
            Where this wording came from
          </h2>
          <p className="text-xs text-sage-500">
            Reviewed {sources.reviewed_on} · nothing here is a diagnosis or
            medical advice
          </p>
        </div>
      </div>

      <p className="text-sm text-sage-600 leading-relaxed mb-3">{sources.note}</p>

      <Expandable title="Reference files used on this page" count={sources.local_files.length}>
        <ul className="space-y-3">
          {sources.local_files.map((f) => (
            <li key={f.file}>
              <p className="font-medium text-sage-800">{f.file}</p>
              <p className="text-sage-600">{f.used_for}</p>
              <p className="text-xs text-sage-500">
                Attribution: {f.attribution} · reviewed {f.reviewed_on}
              </p>
              {f.limitation && (
                <p className="text-xs text-amber-700 dark:text-amber-300 mt-0.5">{f.limitation}</p>
              )}
            </li>
          ))}
        </ul>
      </Expandable>

      <Expandable title="Independent places to read more" count={sources.independent_references.length}>
        <ul className="space-y-2.5">
          {sources.independent_references.map((ref) => (
            <li key={ref.url}>
              <a
                href={ref.url}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-ayurveda-600 dark:text-ayurveda-400 hover:underline"
              >
                {ref.name}
              </a>
              <p className="text-sage-600">{ref.note}</p>
            </li>
          ))}
        </ul>
        <p className="text-xs text-sage-400 mt-2">
          These organisations were not the source of anything on this page —
          they are where to check it.
        </p>
      </Expandable>
    </div>
  );
}

// -------------------------------------------------------- condition card
function ConditionCardView({ card, expanded }: { card: ConditionCard; expanded: boolean }) {
  const urgent = card.when_to_consult.urgency === 'emergency' || card.when_to_consult.urgency === 'urgent';
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-card rounded-2xl border border-sage-200 overflow-hidden"
    >
      <div className="p-5">
        <div className="flex items-start justify-between gap-3 mb-2">
          <div className="flex items-center gap-2.5">
            <span
              className={`w-7 h-7 rounded-lg flex items-center justify-center text-sm font-bold flex-shrink-0 ${
                card.is_ranked === false
                  ? 'bg-sage-200 text-sage-500'
                  : card.is_top_candidate
                    ? 'bg-ayurveda-600 text-white'
                    : 'bg-sage-100 text-sage-600'
              }`}
            >
              {card.is_ranked === false ? '–' : card.rank}
            </span>
            <h3 className="font-semibold text-sage-900">{card.condition}</h3>
          </div>
          {card.is_ranked === false ? (
            <Badge variant="outline" size="sm">Consistent, not ranked</Badge>
          ) : card.is_top_candidate ? (
            <Badge variant="secondary" size="sm">Most consistent</Badge>
          ) : null}
        </div>

        <p className="text-sm text-sage-600 mb-3">{card.description}</p>

        {/* Why this was considered — always visible, it's the core question */}
        <div className="p-3 rounded-xl bg-ayurveda-50/60 dark:bg-ayurveda-950/60 border border-ayurveda-100 mb-3">
          <p className="text-xs font-semibold text-ayurveda-700 dark:text-ayurveda-300 uppercase tracking-wide mb-1">
            Why it was considered
          </p>
          <p className="text-sm text-sage-700">{card.why_considered}</p>
        </div>

        {/* Supporting / missing at a glance */}
        <div className="grid sm:grid-cols-2 gap-3 mb-1">
          <div>
            <p className="text-xs font-semibold text-sage-500 uppercase tracking-wide mb-1.5">
              Matches your symptoms
            </p>
            {card.supporting_symptoms.length ? (
              <div className="flex flex-wrap gap-1.5">
                {card.supporting_symptoms.map((s) => (
                  <span key={s} className="px-2 py-0.5 rounded-full bg-green-50 dark:bg-green-950 border border-green-200 dark:border-green-900 text-green-700 dark:text-green-300 text-xs">
                    {s}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-sage-400">None directly matched.</p>
            )}
          </div>
          <div>
            <p className="text-xs font-semibold text-sage-500 uppercase tracking-wide mb-1.5">
              Typical symptoms you did not report
            </p>
            {card.missing_symptoms.length ? (
              <div className="flex flex-wrap gap-1.5">
                {card.missing_symptoms.map((s) => (
                  <span key={s} className="px-2 py-0.5 rounded-full bg-sage-50 border border-sage-200 text-sage-500 text-xs">
                    {s}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-sage-400">None listed.</p>
            )}
          </div>
        </div>
        <p className="text-xs text-sage-400 mb-1">{card.missing_note}</p>
      </div>

      {/* Expandable detail */}
      <div className="px-5 pb-2">
        <Expandable title="Common symptoms" count={card.common_symptoms.length}>
          <Bullets items={card.common_symptoms} />
        </Expandable>
        <Expandable title="Symptoms that do not fit this condition">
          {card.not_matching_symptoms.length ? (
            <Bullets items={card.not_matching_symptoms} />
          ) : (
            <p className="text-sage-400">Everything you reported fits this pattern.</p>
          )}
        </Expandable>
        <Expandable title="What severity changes here">
          <p>{card.severity_considerations}</p>
        </Expandable>
        <Expandable title="Suggested next steps">
          <Bullets items={card.next_steps} />
        </Expandable>
        <Expandable title="When to consult a professional" defaultOpen={expanded}>
          <div className={`p-3 rounded-xl border ${urgent ? 'bg-red-50 dark:bg-red-950 border-red-200 dark:border-red-900' : 'bg-sage-50 border-sage-200'}`}>
            <p className={`font-medium mb-1 ${urgent ? 'text-red-700 dark:text-red-300' : 'text-sage-800'}`}>
              {card.when_to_consult.timeframe}
            </p>
            <p className={urgent ? 'text-red-700 dark:text-red-300 text-sm' : 'text-sage-600 text-sm'}>
              {card.when_to_consult.reason}
            </p>
          </div>
        </Expandable>
      </div>
    </motion.div>
  );
}

// ------------------------------------------------- guidance source lines
function SourceLine({ source }: { source?: GuidanceSource | null }) {
  if (!source || !source.url) return null;
  return (
    <p className="mt-3 pt-2 border-t border-sage-100 text-xs text-sage-500 leading-relaxed">
      Source:{' '}
      <a
        href={source.url}
        target="_blank"
        rel="noopener noreferrer"
        className="font-medium text-ayurveda-600 dark:text-ayurveda-400 hover:underline"
      >
        {source.name || source.url}
      </a>
      {source.section ? ` · ${source.section}` : ''}
      {source.license ? ` · ${source.license}` : ''}
      {source.reviewed ? ` · reviewed ${source.reviewed}` : ''}
      {source.fetched ? ` · retrieved ${source.fetched}` : ''}
    </p>
  );
}

/** The honest empty state: either no source exists, or it names nothing. */
function SectionEmpty({ note, sourced }: { note?: string | null; sourced?: boolean }) {
  return (
    <div className="p-3 rounded-xl bg-sage-50 dark:bg-sage-900/60 border border-sage-200 dark:border-sage-800">
      <p className="text-sm text-sage-600 dark:text-sage-400 leading-relaxed">
        {note
          || (sourced
            ? 'The source page for this condition lists nothing in this section.'
            : 'No sourced information is available for this condition.')}
      </p>
    </div>
  );
}

function HerbCard({ item }: { item: HerbItem }) {
  const label = item.evidence_class.replace(/_/g, ' ');
  return (
    <div className="p-3 mb-2 rounded-xl border border-sage-200 dark:border-sage-800 bg-sage-50/60 dark:bg-sage-900/40">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
        <p className="font-medium text-sage-900 dark:text-sage-100">{item.herb}</p>
        <span className="px-2 py-0.5 rounded-full bg-white dark:bg-sage-800 border border-sage-200 dark:border-sage-700 text-[11px] text-sage-600 dark:text-sage-300 capitalize">
          {label}
        </span>
      </div>
      {item.purpose_verbatim && (
        <p className="text-sm text-sage-700 dark:text-sage-300 mb-1">{item.purpose_verbatim}</p>
      )}
      {item.evidence_verbatim && (
        <p className="text-sm text-sage-600 dark:text-sage-400 mb-1">
          <span className="font-medium text-sage-700 dark:text-sage-300">Evidence: </span>
          {item.evidence_verbatim}
        </p>
      )}
      {item.risks_verbatim && (
        <p className="text-sm text-amber-800 dark:text-amber-300">
          <span className="font-medium">Risks: </span>
          {item.risks_verbatim}
        </p>
      )}
      {item.contraindications_verbatim && (
        <p className="text-sm text-amber-800 dark:text-amber-300 mt-1">
          <span className="font-medium">Cautions: </span>
          {item.contraindications_verbatim}
        </p>
      )}
      {item.interactions_verbatim && (
        <p className="text-sm text-amber-800 dark:text-amber-300 mt-1">
          <span className="font-medium">Interactions: </span>
          {item.interactions_verbatim}
        </p>
      )}
      <p className="mt-2 text-xs text-sage-400">
        <a
          href={item.source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-ayurveda-600 dark:text-ayurveda-400 hover:underline"
        >
          {item.source_name || 'Source page'}
        </a>
        {' · quoted verbatim — traditional use is not proof it works for you'}
      </p>
    </div>
  );
}

function MedicineRow({ item }: { item: MedicineItem }) {
  return (
    <li className="p-3 rounded-xl border border-sage-200 dark:border-sage-800 bg-sage-50/60 dark:bg-sage-900/40">
      <p className="font-medium text-sage-900 dark:text-sage-100">{item.name}</p>
      {item.purpose_verbatim && (
        <p className="text-sm text-sage-600 dark:text-sage-400 mt-0.5">{item.purpose_verbatim}</p>
      )}
      {item.warnings_verbatim && (
        <p className="text-sm text-amber-800 dark:text-amber-300 mt-1">
          <span className="font-medium">Warning: </span>
          {item.warnings_verbatim}
        </p>
      )}
    </li>
  );
}

function WarningList({ title, items }: { title: string; items: string[] }) {
  if (!items || items.length === 0) return null;
  return (
    <div className="mt-2 p-3 rounded-xl bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900">
      <p className="text-xs font-semibold text-amber-800 dark:text-amber-200 uppercase tracking-wide mb-1">
        {title}
      </p>
      <Bullets items={items} />
    </div>
  );
}

// ------------------------------------------------------------ care guidance
function CareGuidanceSection({ result }: { result: AssessmentResult }) {
  const guidance = result.guidance;
  if (!guidance) return null;
  const evaluation = guidance.medical_evaluation;
  const precautions = guidance.precautions;
  const diet = guidance.diet;
  const lifestyle = guidance.lifestyle;
  const herbs = guidance.ayurvedic;
  const meds = guidance.medications;

  const dietAdvice = diet.items.filter((i: DietItem) => i.kind === 'advice');
  const dietInclude = diet.items.filter((i: DietItem) => i.kind === 'include');
  const dietLimit = diet.items.filter((i: DietItem) => i.kind === 'limit');

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.15 }}
      className="mt-6"
      id="care-guidance"
    >
      <div className="flex items-center gap-2.5 mb-1">
        <div className="w-9 h-9 rounded-xl bg-green-100 dark:bg-green-900 flex items-center justify-center">
          <Activity className="w-5 h-5 text-green-600 dark:text-green-400" />
        </div>
        <div>
          <h2 className="font-display text-lg font-bold text-sage-900">Care Guidance</h2>
          <p className="text-sm text-sage-500">
            Practical, general steps — separate from the possible conditions above
          </p>
        </div>
      </div>

      {/* Whether to be evaluated — first, because it matters most */}
      <div
        className={`mt-4 p-4 rounded-2xl border ${
          evaluation.recommended
            ? 'bg-amber-50 dark:bg-amber-950 border-amber-200 dark:border-amber-900'
            : 'bg-green-50 dark:bg-green-950 border-green-200 dark:border-green-900'
        }`}
      >
        <div className="flex items-start gap-3">
          {evaluation.recommended ? (
            <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
          ) : (
            <CheckCircle className="w-5 h-5 text-green-600 dark:text-green-400 flex-shrink-0 mt-0.5" />
          )}
          <div>
            <p className={`font-semibold ${evaluation.recommended ? 'text-amber-800 dark:text-amber-200' : 'text-green-800 dark:text-green-200'}`}>
              {evaluation.recommended ? 'Consider being evaluated: ' : 'Routine check-up not needed right now: '}
              {evaluation.timeframe}
            </p>
            <p className={`text-sm mt-0.5 ${evaluation.recommended ? 'text-amber-700 dark:text-amber-300' : 'text-green-700 dark:text-green-300'}`}>
              {evaluation.reason}
            </p>
          </div>
        </div>
      </div>

      {/* Urgent-care triggers — always visible, never buried */}
      <div className="mt-4 p-4 rounded-2xl bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-900">
        <div className="flex items-center gap-2 mb-2">
          <ShieldAlert className="w-4 h-4 text-red-600 dark:text-red-400" />
          <h3 className="font-semibold text-red-800 dark:text-red-200 text-sm">Get urgent care if…</h3>
        </div>
        <Bullets items={guidance.urgent_care_triggers} />
      </div>

      <div className="mt-4 bg-card rounded-2xl border border-sage-200 p-5">
        <div className="grid md:grid-cols-2 gap-x-8 gap-y-1">
          <div>
            <Expandable title="General information" defaultOpen>
              <Bullets items={guidance.general_information} />
            </Expandable>
            <Expandable title="Sleep & activity">
              <Bullets items={guidance.sleep_and_activity} />
            </Expandable>
          </div>
          <div>
            <Expandable title="What to monitor">
              <Bullets items={guidance.monitoring} />
            </Expandable>
          </div>
        </div>

        {/* The five condition-specific sections, each with its own source */}
        <div className="mt-4 pt-3 border-t border-sage-100 dark:border-sage-800">
          <p className="text-xs font-semibold uppercase tracking-wide text-sage-500 mb-1">
            Condition-specific guidance
            {guidance.condition ? ` for ${guidance.condition}` : ''}
          </p>

          <Expandable title="Precautions — see a professional if" defaultOpen count={precautions.items.length}>
            {precautions.available && precautions.items.length > 0 ? (
              <>
                <Bullets items={precautions.items as string[]} />
                <SourceLine source={precautions.source} />
              </>
            ) : (
              <>
                <SectionEmpty note={precautions.note} sourced={precautions.available} />
                <SourceLine source={precautions.source} />
              </>
            )}
          </Expandable>

          <Expandable title="Diet & nutrition" count={diet.items.length}>
            {diet.available && diet.items.length > 0 ? (
              <>
                {dietAdvice.length > 0 && <Bullets items={dietAdvice.map((i) => i.text)} />}
                {dietInclude.length > 0 && (
                  <div className="mt-2">
                    <p className="text-xs font-semibold uppercase tracking-wide text-sage-500 mb-1.5">
                      The source says include
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {dietInclude.map((i, idx) => (
                        <span key={idx} className="px-2 py-0.5 rounded-full bg-green-50 dark:bg-green-950 border border-green-200 dark:border-green-900 text-green-700 dark:text-green-300 text-xs">
                          {i.text}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {dietLimit.length > 0 && (
                  <div className="mt-2">
                    <p className="text-xs font-semibold uppercase tracking-wide text-sage-500 mb-1.5">
                      The source says limit
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {dietLimit.map((i, idx) => (
                        <span key={idx} className="px-2 py-0.5 rounded-full bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900 text-amber-700 dark:text-amber-300 text-xs">
                          {i.text}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                <SourceLine source={diet.source} />
              </>
            ) : (
              <>
                <SectionEmpty note={diet.note} sourced={diet.available} />
                <SourceLine source={diet.source} />
              </>
            )}
          </Expandable>

          <Expandable title="Lifestyle changes" count={lifestyle.items.length}>
            {lifestyle.available && lifestyle.items.length > 0 ? (
              <>
                <Bullets items={lifestyle.items as string[]} />
                <SourceLine source={lifestyle.source} />
              </>
            ) : (
              <>
                <SectionEmpty note={lifestyle.note} sourced={lifestyle.available} />
                <SourceLine source={lifestyle.source} />
              </>
            )}
          </Expandable>

          <Expandable title="Ayurvedic herbs (information only)" count={herbs.items.length}>
            {!herbs.available ? (
              <SectionEmpty note={herbs.note} />
            ) : herbs.items.length === 0 ? (
              <SectionEmpty note={herbs.note} sourced />
            ) : (
              <>
                {herbs.items.map((item) => (
                  <HerbCard key={item.herb} item={item} />
                ))}
                <WarningList title="Safety warnings from the source" items={herbs.warnings || []} />
                <WarningList title="About Ayurveda in general" items={herbs.global_warnings || []} />
                {herbs.consult_note && (
                  <p className="mt-2 text-sm text-sage-600 dark:text-sage-400 italic">
                    {herbs.consult_note}
                  </p>
                )}
                <SourceLine source={herbs.source} />
              </>
            )}
            {herbs.disclaimer && (
              <p className="mt-3 text-xs text-sage-500 italic border-t border-sage-100 pt-2">
                {herbs.disclaimer}
              </p>
            )}
          </Expandable>

          <Expandable title="Medicines the source mentions (not advice)" count={meds.items.length}>
            {meds.never_a_prescription && (
              <div className="mb-2 p-3 rounded-xl bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-900 text-sm text-red-800 dark:text-red-200">
                {meds.never_a_prescription}
              </div>
            )}
            {!meds.available ? (
              <SectionEmpty note={meds.note} />
            ) : meds.items.length === 0 ? (
              <SectionEmpty note={meds.note} sourced />
            ) : (
              <>
                <ul className="space-y-2">
                  {meds.items.map((item) => (
                    <MedicineRow key={item.name} item={item} />
                  ))}
                </ul>
                <WarningList title="Warnings from the source" items={meds.warnings || []} />
                <SourceLine source={meds.source} />
              </>
            )}
          </Expandable>
        </div>

        <p className="text-xs text-sage-400 border-t border-sage-100 pt-3 mt-1">
          {guidance.note}
        </p>
      </div>
    </motion.section>
  );
}

// ------------------------------------------------------------ AI explanation
function AiExplanation({ assessment, onUpdated }: {
  assessment: Assessment;
  onUpdated: (a: Assessment) => void;
}) {
  const [focus, setFocus] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);

  const existing = assessment.result?.ai_explanation;

  const generate = async () => {
    setLoading(true);
    setError(null);
    try {
      const { assessment: updated } = await explainAssessment(assessment.id, focus.trim() || undefined);
      onUpdated(updated);
      setOpen(true);
      setFocus('');
    } catch (err: any) {
      if (err?.code === 'llm_unavailable') {
        setError('The AI explanation service is unavailable right now. Everything else on this page is unaffected.');
      } else if (err?.code === 'safety_blocked') {
        setError('That note describes something urgent — please seek care rather than asking for an explanation.');
      } else if (err?.code === 'nothing_to_explain') {
        setError('There are no model results to explain for this assessment.');
      } else {
        setError(err?.message || 'Could not generate an explanation. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.25 }}
      className="mt-6 bg-card rounded-2xl border border-sage-200 p-5"
    >
      <div className="flex items-center gap-2.5 mb-1">
        <div className="w-9 h-9 rounded-xl bg-purple-100 dark:bg-purple-900 flex items-center justify-center">
          <Sparkles className="w-5 h-5 text-purple-600 dark:text-purple-400" />
        </div>
        <div>
          <h2 className="font-display text-lg font-bold text-sage-900">Plain-English Explanation</h2>
          <p className="text-sm text-sage-500">
            The AI explains the result above — it cannot change it
          </p>
        </div>
      </div>

      {existing ? (
        <div className="mt-4">
          <button
            onClick={() => setOpen((v) => !v)}
            className="w-full flex items-center justify-between p-3 rounded-xl bg-sage-50 hover:bg-sage-100 text-left"
            aria-expanded={open}
          >
            <span className="text-sm font-medium text-sage-700">
              {open ? 'Hide explanation' : 'Show explanation'}
            </span>
            {open
              ? <ChevronDown className="w-4 h-4 text-sage-400" />
              : <ChevronRight className="w-4 h-4 text-sage-400" />}
          </button>
          {open && (
            <div className="mt-3 p-4 rounded-xl border border-sage-200 bg-card">
              <div className="text-sm text-sage-700 whitespace-pre-wrap leading-relaxed">
                {existing.content}
              </div>
              <p className="mt-4 pt-3 border-t border-sage-100 text-xs text-sage-400">
                Generated {new Date(existing.generated_at).toLocaleString()}
                {existing.model ? ` · ${existing.model}` : ''} · grounded in the model output
                stored with this assessment
              </p>
            </div>
          )}
        </div>
      ) : (
        <div className="mt-4">
          <label htmlFor="explain-focus" className="label">Anything specific you want covered? (optional)</label>
          <input
            id="explain-focus"
            value={focus}
            onChange={(e) => setFocus(e.target.value)}
            maxLength={500}
            placeholder="e.g. Why is this condition on the list?"
            className="input"
          />
        </div>
      )}

      {error && (
        <p role="alert" className="mt-3 text-sm text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-900 rounded-xl p-3">
          {error}
        </p>
      )}

      <div className="mt-4 flex items-center gap-3">
        <Button variant="secondary" onClick={generate} disabled={loading}>
          {loading ? (
            <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Explaining…</>
          ) : existing ? (
            <><RefreshCw className="w-4 h-4 mr-2" /> Regenerate</>
          ) : (
            <><Sparkles className="w-4 h-4 mr-2" /> Explain in plain English</>
          )}
        </Button>
        <span className="text-xs text-sage-400">
          Uses the AI provider; on failure nothing is invented
        </span>
      </div>
    </motion.section>
  );
}

// ------------------------------------------------------------ follow-up
function FollowupSection({ assessment, onUpdated }: {
  assessment: Assessment;
  onUpdated: (a: Assessment) => void;
}) {
  const [notes, setNotes] = useState(assessment.outcome_notes || '');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const options = [
    { id: 'improved', label: 'Improved', color: 'green' },
    { id: 'same', label: 'About the same', color: 'amber' },
    { id: 'worsened', label: 'Worsened', color: 'red' },
    { id: 'flared_up', label: 'Flared up', color: 'red' },
  ] as const;

  const record = async (outcome: string) => {
    setSaving(true);
    setError(null);
    try {
      const { assessment: updated } = await saveFollowup(assessment.id, {
        outcome,
        notes: notes.trim() || undefined,
      });
      onUpdated(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch (err: any) {
      setError(err?.message || 'Could not save your follow-up.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="mt-6 bg-card rounded-2xl border border-sage-200 p-5"
    >
      <h2 className="font-display text-lg font-bold text-sage-900 mb-1">How did it go?</h2>
      <p className="text-sm text-sage-500 mb-4">
        Tell us how your symptoms actually turned out. This is added alongside the
        original result — it never changes what the model said.
      </p>

      {assessment.outcome ? (
        <div className="flex items-center gap-2 mb-3">
          <Badge
            variant={
              assessment.outcome === 'improved' ? 'success'
              : assessment.outcome === 'worsened' || assessment.outcome === 'flared_up' ? 'error'
              : 'warning'
            }
          >
            Recorded: {options.find((o) => o.id === assessment.outcome)?.label || assessment.outcome}
          </Badge>
          {assessment.outcome_at && (
            <span className="text-xs text-sage-400">
              {new Date(assessment.outcome_at).toLocaleDateString()}
            </span>
          )}
        </div>
      ) : null}

      <div className="flex flex-wrap gap-2 mb-3">
        {options.map((o) => (
          <button
            key={o.id}
            onClick={() => record(o.id)}
            disabled={saving}
            className={`px-4 py-2 rounded-xl text-sm font-medium border transition-colors disabled:opacity-50 ${
              assessment.outcome === o.id
                ? 'bg-ayurveda-600 border-ayurveda-600 text-white'
                : 'bg-card border-sage-200 text-sage-700 hover:border-ayurveda-300 dark:hover:border-ayurveda-700 hover:bg-ayurveda-50 dark:hover:bg-ayurveda-950'
            }`}
          >
            {o.label}
          </button>
        ))}
      </div>

      <label htmlFor="followup-notes" className="label">Notes (optional)</label>
      <textarea
        id="followup-notes"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        rows={2}
        maxLength={4000}
        placeholder="e.g. Slept better after two days, headache gone by Friday"
        className="input resize-none"
      />

      <div className="mt-3 flex items-center gap-3">
        <Button
          variant="secondary"
          onClick={() => record(assessment.outcome || 'same')}
          disabled={saving || !assessment.outcome}
        >
          {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : null}
          Save notes
        </Button>
        {saved && (
          <span className="text-sm text-green-600 dark:text-green-400 flex items-center gap-1">
            <CheckCircle className="w-4 h-4" /> Saved
          </span>
        )}
        {error && <span role="alert" className="text-sm text-red-600 dark:text-red-400">{error}</span>}
      </div>
    </motion.section>
  );
}

// ------------------------------------------------------------ escalation
function EscalationPanel({ result }: { result: AssessmentResult }) {
  const esc = result.escalation;
  if (!esc) return null;
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      className="rounded-2xl border-2 border-red-300 dark:border-red-700 bg-red-50 dark:bg-red-950 p-6"
      role="alert"
    >
      <div className="flex items-start gap-3">
        <div className="w-11 h-11 rounded-xl bg-red-600 flex items-center justify-center flex-shrink-0">
          <AlertTriangle className="w-6 h-6 text-white" />
        </div>
        <div className="flex-1">
          <h2 className="font-display text-xl font-bold text-red-800 dark:text-red-200 mb-2">
            {esc.headline}
          </h2>
          <ul className="space-y-2 mb-4">
            {esc.actions.map((action, i) => (
              <li key={i} className="flex items-start gap-2 text-red-800 dark:text-red-200">
                <span className="mt-2 w-1.5 h-1.5 rounded-full bg-red-500 flex-shrink-0" />
                <span className="text-sm font-medium">{action}</span>
              </li>
            ))}
          </ul>
          {esc.note && <p className="text-sm text-red-700 dark:text-red-300">{esc.note}</p>}

          <div className="mt-4 p-4 rounded-xl bg-card border border-red-200 dark:border-red-900 text-sm text-sage-700">
            <p className="font-semibold text-sage-900 mb-1">What was screened</p>
            <ul className="space-y-1">
              {result.safety.alerts.map((a) => (
                <li key={a.code} className="flex items-center gap-2">
                  <AlertTriangle className="w-3.5 h-3.5 text-red-500 flex-shrink-0" />
                  {a.title}
                </li>
              ))}
            </ul>
          </div>

          <p className="mt-4 text-xs text-red-700 dark:text-red-300">
            {result.disclaimer}
          </p>
        </div>
      </div>
    </motion.div>
  );
}

// ------------------------------------------------------------ page
export function SymptomResultPage() {
  const { id } = useParams<{ id: string }>();
  const [assessment, setAssessment] = useState<Assessment | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const { assessment: row } = await fetchAssessment(id!);
      setAssessment(row);
    } catch (err: any) {
      setLoadError(
        err?.code === 'assessment_not_found'
          ? 'That assessment could not be found.'
          : 'Could not load this assessment. Please try again.',
      );
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => { load(); }, [load]);

  if (loading) {
    return (
      <div className="min-h-[50vh] flex items-center justify-center text-sage-500">
        <Loader2 className="w-6 h-6 animate-spin mr-2" /> Loading assessment…
      </div>
    );
  }

  if (loadError || !assessment) {
    return (
      <div className="min-h-[50vh] flex flex-col items-center justify-center text-center gap-4">
        <AlertTriangle className="w-10 h-10 text-amber-500" />
        <p className="text-sage-600">{loadError}</p>
        <Link to="/symptoms/history">
          <Button variant="secondary">Back to my assessments</Button>
        </Link>
      </div>
    );
  }

  const result = assessment.result;
  // Only a real safety block is an escalation.  An abstention with no
  // cards ("no consistent condition") must NOT be shown as a safety result.
  const escalated = assessment.status === 'escalated';
  const insufficient = assessment.status === 'insufficient_information';

  return (
    <div className="min-h-screen bg-sage-50">
      <header className="bg-card border-b border-sage-100 sticky top-0 z-30">
        <div className="container-main px-4 py-4 flex items-center justify-between gap-4">
          <div>
            <h1 className="font-display text-xl font-bold text-sage-900">
              {escalated
                ? 'Safety Screening Result'
                : insufficient
                  ? 'We could not narrow this down'
                  : 'Your Possible Conditions'}
            </h1>
            <p className="text-sm text-sage-500">
              {assessment.created_at
                ? `Assessed ${new Date(assessment.created_at).toLocaleString()}`
                : ''}
              {' · '}
              <Link to="/symptoms/history" className="text-ayurveda-600 dark:text-ayurveda-400 hover:underline">
                Previous assessments
              </Link>
            </p>
          </div>
          <Link to="/symptoms">
            <Button size="sm">
              <RefreshCw className="w-4 h-4 mr-1.5" /> New check
            </Button>
          </Link>
        </div>
      </header>

      <main className="container-main px-4 py-6 max-w-4xl">
        {!result ? (
          <div className="p-6 rounded-2xl bg-card border border-sage-200 text-sage-600">
            This assessment has no stored result.
          </div>
        ) : escalated ? (
          <EscalationPanel result={result} />
        ) : (
          <>
            {/* Summary strip */}
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-card rounded-2xl border border-sage-200 p-5 mb-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0">
                  <p className="text-xs uppercase tracking-wide text-sage-400 mb-1.5">
                    You reported
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {result.reported_labels.map((label) => (
                      <Badge key={label} variant="secondary" size="sm">{label}</Badge>
                    ))}
                    {result.negated_symptoms.length > 0 && (
                      <Badge variant="outline" size="sm">
                        not: {result.negated_symptoms.join(', ')}
                      </Badge>
                    )}
                  </div>
                </div>

                {/* Honest uncertainty — qualitative, never a probability */}
                {result.prediction && (
                  <div className="p-3 rounded-xl bg-sage-50 border border-sage-200 text-sm">
                    <p className="text-sage-500 mb-1">
                      How much the model could go on:{' '}
                      <span className="font-semibold text-sage-800 capitalize">
                        {result.prediction.uncertainty.information_level}
                      </span>
                    </p>
                    <p className="text-xs text-sage-500">
                      {result.prediction.uncertainty.symptom_count} symptom
                      {result.prediction.uncertainty.symptom_count === 1 ? '' : 's'} reported
                      {' · '}
                      {insufficient ? 'leading candidate' : 'top result'} held for{' '}
                      {Math.round(result.prediction.uncertainty.stability * 100)}% of
                      leave-one-out checks
                    </p>
                    <p className="text-xs text-sage-400 mt-1.5">
                      These are stability measures, not the chance that you have a condition.
                    </p>
                  </div>
                )}
              </div>

              {result.safety.decision !== 'routine' && (
                <div className="mt-4 p-3 rounded-xl bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900 flex items-start gap-2 text-sm text-amber-800 dark:text-amber-200">
                  <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>
                    Screening raised {result.safety.alerts.length} thing
                    {result.safety.alerts.length === 1 ? '' : 's'} to watch:
                    {' '}{result.safety.alerts.map((a) => a.title).join('; ')}
                  </span>
                </div>
              )}

              {result.unknown_symptoms.length > 0 && (
                <p className="mt-3 text-xs text-sage-400">
                  Not recognised by the model (excluded from the check):{' '}
                  {result.unknown_symptoms.join(', ')}
                </p>
              )}
            </motion.div>

            {/* We deliberately declined to rank — say so before anything
                that could be mistaken for a result is shown. */}
            {insufficient && result.insufficiency && (
              <div className="mb-4 p-5 rounded-2xl bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900">
                <p className="font-semibold text-amber-900 dark:text-amber-100 flex items-center gap-2 mb-2">
                  <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                  No conditions were ranked for this check
                </p>
                <p className="text-sm text-amber-800 dark:text-amber-200 leading-relaxed">
                  {result.insufficiency.message}
                </p>
                {result.insufficiency.suggested_labels.length > 0 && (
                  <p className="text-sm text-amber-800 dark:text-amber-200 mt-3">
                    Only if you genuinely have them, adding any of these would
                    help narrow it down:{' '}
                    <span className="font-medium">
                      {result.insufficiency.suggested_labels.join(', ')}
                    </span>
                    .
                  </p>
                )}
                <p className="text-xs text-amber-700 dark:text-amber-300 mt-3 leading-relaxed">
                  {result.insufficiency.note}
                </p>
              </div>
            )}

            {/* Condition cards */}
            {insufficient && result.condition_cards.length > 0 && (
              <h2 className="font-display text-base font-bold text-sage-800 mb-3">
                Conditions consistent with what you reported
                <span className="block text-xs font-normal text-sage-500 mt-1">
                  Not ordered by likelihood — the training data does not
                  separate them.
                </span>
              </h2>
            )}
            <div className="space-y-4">
              {result.condition_cards.map((card) => (
                <ConditionCardView
                  key={card.condition}
                  card={card}
                  expanded={card.is_top_candidate}
                />
              ))}
            </div>

            {/* Care guidance is its own section, not inside a card */}
            <CareGuidanceSection result={result} />

            <AiExplanation assessment={assessment} onUpdated={setAssessment} />

            <FollowupSection assessment={assessment} onUpdated={setAssessment} />

            <SourcesSection result={result} />

            <p className="mt-6 text-xs text-sage-400 leading-relaxed">
              {result.disclaimer}
            </p>

            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/symptoms">
                <Button><ArrowRight className="w-4 h-4 mr-2" /> Start a new check</Button>
              </Link>
              <Link to="/symptoms/history">
                <Button variant="secondary">View previous assessments</Button>
              </Link>
            </div>
          </>
        )}
      </main>
    </div>
  );
}

export default SymptomResultPage;
