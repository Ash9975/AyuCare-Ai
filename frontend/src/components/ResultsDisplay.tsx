'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  AlertTriangle, CheckCircle, XCircle, Info, AlertCircle,
  Leaf, Flame, Droplet, Zap, Heart, Brain,
  Utensils, Dumbbell, Moon, Sun, Shield,
  Clock, ChevronDown, ChevronUp,
  Download, Printer, Share2, ExternalLink, Calendar
} from 'lucide-react';
import { clsx } from 'clsx';
import {
  Diagnosis,
  TreatmentPlan,
  PrescribedFormulation,
  DietRecommendation,
  LifestyleRecommendation,
  DoshaType
} from '../types/ayurveda';
import { Button } from './ui/Button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from './ui/Card';
import { Badge } from './ui/Badge';

interface ResultsDisplayProps {
  diagnosis: Diagnosis;
  treatmentPlan: TreatmentPlan;
  patientProfile?: any;
  onExport?: () => void;
  onPrint?: () => void;
  onShare?: () => void;
  onConsultPractitioner?: () => void;
}

const DOSHA_ICONS: Record<DoshaType, React.ComponentType<{ className?: string }>> = {
  vata: Zap,
  pitta: Flame,
  kapha: Droplet,
};

const DOSHA_COLORS: Record<DoshaType, string> = {
  vata: 'dosha-vata',
  pitta: 'dosha-pitta',
  kapha: 'dosha-kapha',
};

export function ResultsDisplay({
  diagnosis,
  treatmentPlan,
  onExport,
  onPrint,
  onShare,
  onConsultPractitioner
}: ResultsDisplayProps) {
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({
    formulations: true,
    diet: true,
    lifestyle: true,
    safety: true,
    followup: true,
  });

  const toggleSection = (section: string) => {
    setExpandedSections(prev => ({ ...prev, [section]: !prev[section] }));
  };

  const formatDosha = (dosha: DoshaType) => {
    const Icon = DOSHA_ICONS[dosha];
    return (
      <span className="flex items-center gap-1.5">
        <Icon className={`w-4 h-4 text-${DOSHA_COLORS[dosha]}`} />
        <span className="capitalize">{dosha}</span>
      </span>
    );
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 80) return 'text-green-600 bg-green-100';
    if (confidence >= 60) return 'text-amber-600 bg-amber-100';
    return 'text-red-600 bg-red-100';
  };

  const getPrognosisColor = (prognosis: string) => {
    switch (prognosis) {
      case 'sadhya': return 'text-green-600 bg-green-100';
      case 'krichra_sadhya': return 'text-amber-600 bg-amber-100';
      case 'yapya': return 'text-blue-600 bg-blue-100';
      case 'asadhya': return 'text-red-600 bg-red-100';
      default: return 'text-sage-600 bg-sage-100';
    }
  };

  const prognosisLabels: Record<string, string> = {
    sadhya: 'Curable (Sadhya)',
    krichra_sadhya: 'Difficult to Cure (Krichra Sadhya)',
    yapya: 'Manageable (Yapya)',
    asadhya: 'Incurable (Asadhya)',
  };

  const stageLabels: Record<string, string> = {
    sanchaya: 'Accumulation (Sanchaya)',
    prakopa: 'Aggravation (Prakopa)',
    prasara: 'Spread (Prasara)',
    sthana_samshraya: 'Localization (Sthana Samshraya)',
    vyakti: 'Manifestation (Vyakti)',
    bheda: 'Differentiation/Complications (Bheda)',
  };

  return (
    <div className="space-y-6 animate-in">
      {/* Safety Disclaimer Banner */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-start gap-3"
        role="alert"
      >
        <AlertTriangle className="w-5 h-5 text-amber-600 mt-0.5 flex-shrink-0" />
        <div className="flex-1 text-sm text-amber-800">
          <p className="font-semibold mb-1">Important Medical Disclaimer</p>
          <p>
            This Ayurvedic assessment is for educational and informational purposes only.
            It is <strong>not a substitute for professional medical advice, diagnosis, or treatment</strong>.
            Always consult a qualified Ayurvedic practitioner or healthcare provider before starting any herbal regimen,
            especially if you are pregnant, nursing, taking medications, or have existing health conditions.
          </p>
        </div>
      </motion.div>

      {/* Header with Diagnosis */}
      <Card variant="elevated" padding="lg">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 mb-6">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <h1 className="text-2xl lg:text-3xl font-bold text-sage-900">{diagnosis.conditionName}</h1>
              {diagnosis.sanskritName && (
                <span className="px-3 py-1 bg-sage-100 text-sage-700 rounded-full text-sm font-medium font-devanagari">
                  {diagnosis.sanskritName}
                </span>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-4 text-sm text-sage-600">
              <span className="flex items-center gap-1.5">
                <CheckCircle className="w-4 h-4" />
                Confidence: <span className="font-semibold text-sage-900">{diagnosis.confidence}%</span>
              </span>
              <span className="flex items-center gap-1.5">
                <Info className="w-4 h-4" />
                Stage: <span className="font-semibold text-sage-900">{stageLabels[diagnosis.stage] || diagnosis.stage}</span>
              </span>
              <span className={clsx('badge', getPrognosisColor(diagnosis.prognosis))}>
                {prognosisLabels[diagnosis.prognosis] || diagnosis.prognosis}
              </span>
            </div>
          </div>
          <div className="flex flex-wrap gap-3 lg:justify-end">
            {onExport && <Button variant="secondary" size="sm" onClick={onExport}><Download className="w-4 h-4 mr-1" />Export PDF</Button>}
            {onPrint && <Button variant="ghost" size="sm" onClick={onPrint}><Printer className="w-4 h-4 mr-1" />Print</Button>}
            {onShare && <Button variant="ghost" size="sm" onClick={onShare}><Share2 className="w-4 h-4 mr-1" />Share</Button>}
            {onConsultPractitioner && (
              <Button variant="primary" size="sm" onClick={onConsultPractitioner}>
                <ExternalLink className="w-4 h-4 mr-1" />
                Consult Practitioner
              </Button>
            )}
          </div>
        </div>

        {/* Dosha Involvement */}
        <div className="grid grid-cols-3 gap-4 mb-6">
          {(Object.keys(diagnosis.doshaInvolvement) as DoshaType[]).map(dosha => {
            const score = diagnosis.doshaInvolvement[dosha] || 0;
            const Icon = DOSHA_ICONS[dosha];
            return (
              <motion.div
                key={dosha}
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                className={clsx(
                  'p-4 rounded-xl text-center',
                  score > 50 ? `bg-${DOSHA_COLORS[dosha]}/10 border-2 border-${DOSHA_COLORS[dosha]}` : 'bg-white border border-sage-200'
                )}
              >
                <div className="w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-2" style={{ backgroundColor: `var(--${DOSHA_COLORS[dosha]})` }}>
                  <Icon className="w-6 h-6 text-white" />
                </div>
                <div className="text-3xl font-bold text-sage-900">{score}%</div>
                <div className="text-sm font-medium text-sage-700 capitalize">{dosha}</div>
                <div className="text-xs text-sage-500 mt-1">Involvement</div>
              </motion.div>
            );
          })}
        </div>

        {/* Dhatu & Srotas */}
        <div className="grid grid-cols-2 gap-4">
          <div className="p-4 bg-sage-50 rounded-xl">
            <h4 className="font-medium text-sage-900 mb-2 flex items-center gap-2">
              <Brain className="w-4 h-4 text-sage-600" />
              Dhatus Involved
            </h4>
            <div className="flex flex-wrap gap-2">
              {diagnosis.dhatuInvolvement.map(dhatu => (
                <Badge key={dhatu} variant="secondary" className="capitalize">{dhatu}</Badge>
              ))}
            </div>
          </div>
          <div className="p-4 bg-sage-50 rounded-xl">
            <h4 className="font-medium text-sage-900 mb-2 flex items-center gap-2">
              <Heart className="w-4 h-4 text-sage-600" />
              Srotas Involved
            </h4>
            <div className="flex flex-wrap gap-2">
              {diagnosis.srotasInvolvement.map(srotas => (
                <Badge key={srotas} variant="outline" className="capitalize">{srotas.replace('vaha', ' vaha')}</Badge>
              ))}
            </div>
          </div>
        </div>
      </Card>

      {/* Differential Diagnoses */}
      {diagnosis.differentialDiagnoses.length > 0 && (
        <Card variant="outlined" padding="md">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertCircle className="w-5 h-5 text-amber-600" />
              Differential Diagnoses
            </CardTitle>
            <CardDescription>Other conditions to consider based on symptom overlap</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {diagnosis.differentialDiagnoses.map((diff, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="p-3 bg-sage-50 rounded-lg border border-sage-200"
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium text-sage-900">{diff.conditionName}</p>
                      <p className="text-sm text-sage-600">Confidence: {diff.confidence}%</p>
                    </div>
                    <Badge variant="outline">{diff.confidence}%</Badge>
                  </div>
                  {diff.distinguishingFeatures.length > 0 && (
                    <p className="text-xs text-sage-500 mt-2">
                      Distinguishing: {diff.distinguishingFeatures.join(', ')}
                    </p>
                  )}
                </motion.div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Formulations */}
      <AnimatePresence>
        <motion.div
          key="formulations"
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
        >
          <Card variant="elevated" padding="md">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Leaf className="w-5 h-5 text-ayurveda-600" />
                    Herbal Formulations
                  </CardTitle>
                  <CardDescription>{treatmentPlan.formulations.length} formulation(s) prescribed</CardDescription>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => toggleSection('formulations')}
                >
                  {expandedSections.formulations ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </Button>
              </div>
            </CardHeader>
            {expandedSections.formulations && (
              <CardContent>
                <div className="space-y-4">
                  {[
                    { items: treatmentPlan.formulations.filter(f => f.priority === 'essential'), label: 'Essential', color: 'dosha-pitta', icon: Flame },
                    { items: treatmentPlan.formulations.filter(f => f.priority === 'supportive'), label: 'Supportive', color: 'dosha-kapha', icon: Droplet },
                    { items: treatmentPlan.formulations.filter(f => f.priority === 'adjunct'), label: 'Adjunct', color: 'dosha-vata', icon: Zap },
                  ].map(({ items, label, color, icon: Icon }) => {
                    if (items.length === 0) return null;
                    return (
                      <motion.div key={label} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                        <h5 className="flex items-center gap-2 text-sm font-semibold text-sage-700 mb-3">
                          <Icon className={`w-4 h-4 text-${color}`} />
                          {label} Formulations ({items.length})
                        </h5>
                        <div className="space-y-3">
                          {items.map((form, i) => (
                            <FormulationCard key={`${label}-${i}`} formulation={form} priority={label.toLowerCase() as any} />
                          ))}
                        </div>
                      </motion.div>
                    );
                  })}
                </div>
              </CardContent>
            )}
          </Card>
        </motion.div>
      </AnimatePresence>

      {/* Diet Recommendations */}
      <AnimatePresence>
        <motion.div
          key="diet"
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
        >
          <Card variant="outlined" padding="md">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Utensils className="w-5 h-5 text-dosha-kapha" />
                    Dietary Recommendations (Pathya/Apathya)
                  </CardTitle>
                  <CardDescription>Foods to favor and avoid based on your dosha imbalance</CardDescription>
                </div>
                <Button variant="ghost" size="sm" onClick={() => toggleSection('diet')}>
                  {expandedSections.diet ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </Button>
              </div>
            </CardHeader>
            {expandedSections.diet && (
              <CardContent>
                <div className="grid md:grid-cols-2 gap-6">
                  {treatmentPlan.dietRecommendations.map((diet, i) => (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className={clsx('p-4 rounded-xl', diet.category === 'pathya' ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200')}
                    >
                      <div className="flex items-center gap-2 mb-3">
                        <Badge variant={diet.category === 'pathya' ? 'success' : 'error'}>
                          {diet.category === 'pathya' ? '✓ Pathya (Favorable)' : '✗ Apathya (Avoid)'}
                        </Badge>
                      </div>
                      <p className="text-sm text-sage-600 mb-3">{diet.explanation}</p>
                      <ul className="space-y-2">
                        {diet.items.map((item, j) => (
                          <li key={j} className="flex items-start gap-2 text-sm text-sage-700">
                            <span className={clsx('w-1.5 h-1.5 rounded-full mt-2 flex-shrink-0', diet.category === 'pathya' ? 'bg-green-500' : 'bg-red-500')} />
                            <span>{item.food}</span>
                            {item.preparation && <span className="text-sage-500"> — {item.preparation}</span>}
                            {item.frequency && <span className="text-sage-400"> ({item.frequency})</span>}
                          </li>
                        ))}
                      </ul>
                    </motion.div>
                  ))}
                </div>
              </CardContent>
            )}
          </Card>
        </motion.div>
      </AnimatePresence>

      {/* Lifestyle Recommendations */}
      <AnimatePresence>
        <motion.div
          key="lifestyle"
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
        >
          <Card variant="outlined" padding="md">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Dumbbell className="w-5 h-5 text-dosha-vata" />
                    Lifestyle Recommendations
                  </CardTitle>
                  <CardDescription>Daily routine, exercise, sleep, and mental practices</CardDescription>
                </div>
                <Button variant="ghost" size="sm" onClick={() => toggleSection('lifestyle')}>
                  {expandedSections.lifestyle ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </Button>
              </div>
            </CardHeader>
            {expandedSections.lifestyle && (
              <CardContent>
                <div className="space-y-4">
                  {['dinacharya', 'ritucharya', 'vyayama', 'nidra', 'manas', 'achara'].map(category => {
                    const items = treatmentPlan.lifestyleRecommendations.filter(r => r.category === category);
                    if (items.length === 0) return null;
                    const categoryIcons: Record<string, any> = {
                      dinacharya: Sun,
                      ritucharya: Leaf,
                      vyayama: Dumbbell,
                      nidra: Moon,
                      manas: Brain,
                      achara: Shield,
                    };
                    const Icon = categoryIcons[category] || Shield;
                    return (
                      <motion.div key={category} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                        <h5 className="flex items-center gap-2 text-sm font-semibold text-sage-700 mb-3 capitalize">
                          <Icon className="w-4 h-4 text-ayurveda-600" />
                          {category.replace('dinacharya', 'Daily Routine').replace('ritucharya', 'Seasonal').replace('vyayama', 'Exercise').replace('nidra', 'Sleep').replace('manas', 'Mental').replace('achara', 'Conduct')}
                        </h5>
                        <div className="space-y-2">
                          {items.map((item, i) => (
                            <div key={i} className="p-3 bg-sage-50 rounded-lg border border-sage-200">
                              <div className="flex items-start gap-3">
                                <Badge variant={item.priority === 'high' ? 'error' : item.priority === 'medium' ? 'warning' : 'default'} size="sm">
                                  {item.priority}
                                </Badge>
                                <div className="flex-1">
                                  <p className="text-sage-700">{item.recommendation}</p>
                                  {item.sanskritTerm && <p className="text-xs text-sage-500 font-devanagari mt-1">{item.sanskritTerm}</p>}
                                  <p className="text-xs text-sage-400 mt-1">Duration: {item.duration}</p>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </motion.div>
                    );
                  })}
                </div>
              </CardContent>
            )}
          </Card>
        </motion.div>
      </AnimatePresence>

      {/* Safety & Interactions */}
      <AnimatePresence>
        <motion.div
          key="safety"
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
        >
          <Card variant="outlined" padding="md" className="border-amber-200 bg-amber-50">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <AlertCircle className="w-5 h-5 text-amber-600" />
                    Safety, Contraindications & Interactions
                  </CardTitle>
                  <CardDescription>Important precautions and herb-drug interactions</CardDescription>
                </div>
                <Button variant="ghost" size="sm" onClick={() => toggleSection('safety')}>
                  {expandedSections.safety ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </Button>
              </div>
            </CardHeader>
            {expandedSections.safety && (
              <CardContent>
                <div className="space-y-4">
                  {/* Formulation Contraindications */}
                  <div>
                    <h5 className="font-medium text-sage-900 mb-3 flex items-center gap-2">
                      <XCircle className="w-4 h-4 text-red-500" />
                      Contraindications
                    </h5>
                    <div className="space-y-2">
                      {treatmentPlan.formulations.flatMap(f =>
                        // In real app, would fetch from formulation data
                        ['Pregnancy', 'Severe Pitta conditions', 'Active bleeding'].map((c, i) => (
                          <div key={`${f.formulationId}-${i}`} className="flex items-center gap-2 text-sm text-amber-800 p-2 bg-white rounded-lg border border-amber-200">
                            <XCircle className="w-4 h-4 text-red-500 flex-shrink-0" />
                            <span>{c} — Avoid {f.formulationName}</span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>

                  {/* Herb-Drug Interactions */}
                  <div>
                    <h5 className="font-medium text-sage-900 mb-3 flex items-center gap-2">
                      <Shield className="w-4 h-4 text-blue-500" />
                      Potential Herb-Drug Interactions
                    </h5>
                    <div className="space-y-2">
                      {[
                        { herb: 'Ashwagandha', drug: 'Thyroid medication', severity: 'moderate', note: 'May increase thyroid hormone levels' },
                        { herb: 'Guggulu', drug: 'Blood thinners', severity: 'moderate', note: 'May increase bleeding risk' },
                        { herb: 'Guduchi', drug: 'Immunosuppressants', severity: 'major', note: 'Contraindicated - immunostimulatory' },
                      ].map((interaction, i) => (
                        <div key={i} className={clsx('p-3 rounded-lg border', interaction.severity === 'major' ? 'bg-red-50 border-red-200' : 'bg-amber-50 border-amber-200')}>
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                              <Badge variant={interaction.severity === 'major' ? 'error' : 'warning'} size="sm">{interaction.severity}</Badge>
                              <span className="font-medium text-sage-900">{interaction.herb}</span>
                              <span className="text-sage-500">+</span>
                              <span className="font-medium text-sage-900">{interaction.drug}</span>
                            </div>
                          </div>
                          <p className="text-sm text-sage-600 mt-1 ml-6">{interaction.note}</p>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Red Flags */}
                  <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
                    <h5 className="font-medium text-red-800 mb-2 flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4" />
                      Seek Immediate Medical Attention If:
                    </h5>
                    <ul className="space-y-1 text-sm text-red-700">
                      {treatmentPlan.followUp.redFlags.map((flag, i) => (
                        <li key={i} className="flex items-center gap-2">
                          <XCircle className="w-4 h-4 flex-shrink-0" />
                          {flag}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </CardContent>
            )}
          </Card>
        </motion.div>
      </AnimatePresence>

      {/* Follow-up Plan */}
      <AnimatePresence>
        <motion.div
          key="followup"
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
        >
          <Card variant="elevated" padding="md">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Clock className="w-5 h-5 text-ayurveda-600" />
                    Follow-up Plan
                  </CardTitle>
                  <CardDescription>Monitoring schedule and next assessment</CardDescription>
                </div>
                <Button variant="ghost" size="sm" onClick={() => toggleSection('followup')}>
                  {expandedSections.followup ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </Button>
              </div>
            </CardHeader>
            {expandedSections.followup && (
              <CardContent>
                <div className="grid md:grid-cols-3 gap-6">
                  <div className="p-4 bg-ayurveda-50 rounded-xl">
                    <h5 className="font-medium text-ayurveda-800 mb-2 flex items-center gap-2">
                      <Clock className="w-4 h-4" />
                      Next Follow-up
                    </h5>
                    <p className="text-2xl font-bold text-ayurveda-600">{treatmentPlan.followUp.interval}</p>
                    <p className="text-sm text-sage-600">{treatmentPlan.followUp.nextAssessment}</p>
                  </div>
                  <div className="p-4 bg-sage-50 rounded-xl">
                    <h5 className="font-medium text-sage-800 mb-2 flex items-center gap-2">
                      <Shield className="w-4 h-4" />
                      Parameters to Monitor
                    </h5>
                    <ul className="space-y-1 text-sm text-sage-700">
                      {treatmentPlan.followUp.parameters.map((param, i) => (
                        <li key={i} className="flex items-center gap-2">
                          <CheckCircle className="w-4 h-4 text-green-500 flex-shrink-0" />
                          {param}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="p-4 bg-blue-50 rounded-xl">
                    <h5 className="font-medium text-blue-800 mb-2 flex items-center gap-2">
                      <Info className="w-4 h-4" />
                      Red Flags (Return Immediately)
                    </h5>
                    <ul className="space-y-1 text-sm text-blue-700">
                      {treatmentPlan.followUp.redFlags.map((flag, i) => (
                        <li key={i} className="flex items-center gap-2">
                          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                          {flag}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </CardContent>
            )}
          </Card>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}

function FormulationCard({ formulation, priority }: { formulation: PrescribedFormulation; priority: 'essential' | 'supportive' | 'adjunct' }) {
  const priorityStyles = {
    essential: { bg: 'bg-dosha-pitta/10', border: 'border-dosha-pitta', badge: 'error' as const },
    supportive: { bg: 'bg-dosha-kapha/10', border: 'border-dosha-kapha', badge: 'success' as const },
    adjunct: { bg: 'bg-dosha-vata/10', border: 'border-dosha-vata', badge: 'default' as const },
  };

  const style = priorityStyles[priority];

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      className={clsx('p-4 rounded-xl border', style.bg, style.border)}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1">
          <div className="flex items-center gap-3 mb-2">
            <h5 className="font-semibold text-sage-900">{formulation.formulationName}</h5>
            <Badge variant={style.badge} size="sm">{priority}</Badge>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
            <div className="flex items-center gap-1.5 text-sage-600">
              <span className="w-4 h-4"><Utensils className="w-4 h-4" /></span>
              <span>{formulation.dosage}</span>
            </div>
            <div className="flex items-center gap-1.5 text-sage-600">
              <span className="w-4 h-4"><Clock className="w-4 h-4" /></span>
              <span>{formulation.frequency}</span>
            </div>
            <div className="flex items-center gap-1.5 text-sage-600">
              <span className="w-4 h-4"><Leaf className="w-4 h-4" /></span>
              <span>{formulation.timing.replace('_', ' ')}</span>
            </div>
            <div className="flex items-center gap-1.5 text-sage-600">
              <span className="w-4 h-4"><Calendar className="w-4 h-4" /></span>
              <span>{formulation.duration}</span>
            </div>
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {(Array.isArray(formulation.anupana) ? formulation.anupana : [formulation.anupana]).map((anupana: string, i: number) => (
              <Badge key={i} variant="outline" size="sm">Anupana: {anupana}</Badge>
            ))}
          </div>
          {formulation.specialInstructions && (
            <p className="text-xs text-amber-700 mt-2 bg-amber-50 px-2 py-1 rounded">
              ⚠ {formulation.specialInstructions}
            </p>
          )}
        </div>
      </div>
    </motion.div>
  );
}