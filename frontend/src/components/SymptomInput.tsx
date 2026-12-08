'use client';

import { useState, useCallback, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Mic, X, ChevronDown, ChevronUp, Search, AlertCircle, CheckCircle, Loader2 } from 'lucide-react';
import { clsx } from 'clsx';
import { recognizeSymptoms, SYMPTOM_DATABASE, getSymptomsByCategory, SYMPTOM_CLUSTERS, type ParsedSymptoms, type SymptomMatch } from '../lib/symptom-recognition';
import { Button } from './ui/Button';
import { Input } from './ui/Input';
import { Textarea } from './ui/Input';
import { Card, CardContent } from './ui/Card';
import { Badge } from './ui/Badge';

interface SymptomInputProps {
  onSymptomsRecognized: (parsed: ParsedSymptoms) => void;
  initialText?: string;
  placeholder?: string;
}

const CATEGORIES = [
  { key: 'digestive', label: 'Digestive', icon: '🍽️', color: 'bg-amber-100 text-amber-700' },
  { key: 'respiratory', label: 'Respiratory', icon: '🫁', color: 'bg-blue-100 text-blue-700' },
  { key: 'cardiovascular', label: 'Cardiovascular', icon: '❤️', color: 'bg-red-100 text-red-700' },
  { key: 'nervous', label: 'Nervous', icon: '🧠', color: 'bg-purple-100 text-purple-700' },
  { key: 'musculoskeletal', label: 'Musculoskeletal', icon: '🦴', color: 'bg-orange-100 text-orange-700' },
  { key: 'skin', label: 'Skin', icon: '🩹', color: 'bg-pink-100 text-pink-700' },
  { key: 'urinary', label: 'Urinary', icon: '💧', color: 'bg-cyan-100 text-cyan-700' },
  { key: 'reproductive', label: 'Reproductive', icon: '🌸', color: 'bg-rose-100 text-rose-700' },
  { key: 'general', label: 'General', icon: '🌡️', color: 'bg-sage-100 text-sage-700' },
  { key: 'mental', label: 'Mental', icon: '💭', color: 'bg-indigo-100 text-indigo-700' },
];

export function SymptomInput({ onSymptomsRecognized, initialText = '', placeholder = 'Describe your symptoms in your own words...' }: SymptomInputProps) {
  const [text, setText] = useState(initialText);
  const [parsed, setParsed] = useState<ParsedSymptoms | null>(null);
  const [isListening, setIsListening] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [activeCategory, setActiveCategory] = useState<string | null>(null);
  const [recognitionError, setRecognitionError] = useState<string | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const recognitionRef = useRef<any>(null);

  // Initialize speech recognition
  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (SpeechRecognition) {
      recognitionRef.current = new SpeechRecognition();
      recognitionRef.current.continuous = true;
      recognitionRef.current.interimResults = true;
      recognitionRef.current.lang = 'en-US';

      recognitionRef.current.onresult = (event: any) => {
        let finalTranscript = '';

        for (let i = event.resultIndex; i < event.results.length; i++) {
          const transcript = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscript += transcript;
          }
        }

        if (finalTranscript) {
          const newText = (text || '') + ' ' + finalTranscript;
          setText(newText);
          recognizeAndUpdate(newText);
        }
      };

      recognitionRef.current.onerror = (event: any) => {
        console.error('Speech recognition error:', event.error);
        setRecognitionError(`Speech recognition error: ${event.error}`);
        setIsListening(false);
      };

      recognitionRef.current.onend = () => {
        setIsListening(false);
      };
    }
  }, []);

  const recognizeAndUpdate = useCallback((newText: string) => {
    if (newText.trim().length < 3) {
      setParsed(null);
      onSymptomsRecognized({ originalText: newText, matches: [], unmatched: [], clusters: [], confidence: 0 });
      return;
    }

    const result = recognizeSymptoms(newText);
    setParsed(result);
    onSymptomsRecognized(result);
  }, [onSymptomsRecognized]);

  const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const newText = e.target.value;
    setText(newText);
    recognizeAndUpdate(newText);
    setShowSuggestions(true);
  };

  const handleFocus = () => setShowSuggestions(true);
  const handleBlur = () => setTimeout(() => setShowSuggestions(false), 200);

  const startListening = () => {
    if (recognitionRef.current && !isListening) {
      setRecognitionError(null);
      setIsListening(true);
      recognitionRef.current.start();
    }
  };

  const stopListening = () => {
    if (recognitionRef.current && isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    }
  };

  const toggleCategory = (categoryKey: string) => {
    setActiveCategory(activeCategory === categoryKey ? null : categoryKey);
  };

  const addSymptomFromCategory = (symptomName: string) => {
    const newText = text ? `${text}, ${symptomName}` : symptomName;
    setText(newText);
    recognizeAndUpdate(newText);
  };

  const removeMatchedSymptom = (symptomId: string) => {
    // Remove from text - simple approach: rebuild from remaining matches
    if (!parsed) return;
    const remainingMatches = parsed.matches.filter(m => m.symptom.id !== symptomId);
    const newText = remainingMatches.map(m => m.matchedText).join(', ');
    setText(newText);
    recognizeAndUpdate(newText);
  };

  const getCategorySymptoms = (category: string) => {
    return getSymptomsByCategory(category as any).slice(0, 8);
  };

  if (!parsed && !text) {
    return (
      <Card variant="elevated" padding="lg">
        <div className="text-center py-12">
          <div className="w-20 h-20 rounded-full bg-ayurveda-100 flex items-center justify-center mx-auto mb-6">
            <Search className="w-10 h-10 text-ayurveda-600" />
          </div>
          <h3 className="text-xl font-semibold text-sage-900 mb-2">Describe Your Symptoms</h3>
          <p className="text-sage-600 mb-8 max-w-md mx-auto">
            Type or speak your symptoms naturally. Our Ayurvedic engine understands synonyms, variations, and identifies dosha patterns automatically.
          </p>
          <div className="flex flex-wrap justify-center gap-3 mb-6">
            <Button variant="ghost" size="sm" onClick={() => setText("I have acidity, bloating after meals, and burning in chest")}>
              Try: Acidity & Bloating
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setText("Dry cough, wheezing, tightness in chest, worse at night")}>
              Try: Asthma Symptoms
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setText("Joint pain, morning stiffness, cracking knees, fatigue")}>
              Try: Joint Issues
            </Button>
          </div>
        </div>
      </Card>
    );
  }

  return (
    <Card variant="elevated" padding="lg">
      <div className="space-y-6">
        {/* Input Area */}
        <div className="relative">
          <Textarea
            ref={textareaRef}
            value={text}
            onChange={handleTextChange}
            onFocus={handleFocus}
            onBlur={handleBlur}
            placeholder={placeholder}
            rows={4}
            className={clsx('pr-16', isListening && 'ring-2 ring-ayurveda-500')}
          />
          <div className="absolute right-3 bottom-3 flex items-center gap-2">
            <Button
              variant={isListening ? 'pitta' : 'ghost'}
              size="sm"
              onClick={isListening ? stopListening : startListening}
              disabled={!recognitionRef.current}
              aria-label={isListening ? 'Stop voice input' : 'Start voice input'}
            >
              <Mic className="w-4 h-4" />
              {isListening ? 'Listening...' : 'Speak'}
            </Button>
            {recognitionError && (
              <div className="text-xs text-red-600 mr-2">{recognitionError}</div>
            )}
          </div>
        </div>

        {/* Voice Input Indicator */}
        {isListening && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex items-center gap-3 p-3 bg-ayurveda-50 rounded-xl border border-ayurveda-200"
          >
            <Loader2 className="w-5 h-5 text-ayurveda-600 animate-spin" />
            <span className="text-sm text-ayurveda-800">Listening... Speak naturally. Click microphone to stop.</span>
          </motion.div>
        )}

        {/* Recognized Symptoms */}
        <AnimatePresence mode="wait">
          {parsed && parsed.matches.length > 0 && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="space-y-4"
            >
              <div className="flex items-center justify-between">
                <h4 className="font-semibold text-sage-900 flex items-center gap-2">
                  <CheckCircle className="w-5 h-5 text-green-500" />
                  Recognized Symptoms ({parsed.matches.length})
                </h4>
                <span className={clsx('badge', parsed.confidence > 0.7 ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700')}>
                  Confidence: {Math.round(parsed.confidence * 100)}%
                </span>
              </div>

              <div className="flex flex-wrap gap-2">
                {parsed.matches.map((match: SymptomMatch, index: number) => (
                  <motion.div
                    key={`${match.symptom.id}-${index}`}
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.9 }}
                    className="flex items-center gap-2 px-3 py-1.5 bg-sage-50 rounded-xl border border-sage-200"
                  >
                    <Badge variant={match.matchedBy === 'exact' ? 'default' : match.matchedBy === 'synonym' ? 'secondary' : 'outline'}>
                      {match.symptom.name}
                    </Badge>
                    <span className="text-xs text-sage-500">({match.matchedBy})</span>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="p-1 text-sage-400 hover:text-red-500"
                      onClick={() => removeMatchedSymptom(match.symptom.id)}
                      aria-label={`Remove ${match.symptom.name}`}
                    >
                      <X className="w-3 h-3" />
                    </Button>
                  </motion.div>
                ))}
              </div>

              {/* Detected Clusters */}
              {parsed.clusters.length > 0 && (
                <div className="space-y-3">
                  <h5 className="text-sm font-medium text-sage-700">Detected Ayurvedic Patterns</h5>
                  {parsed.clusters.map((cluster, clusterIndex) => (
                    <motion.div
                      key={cluster.clusterId}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      className="p-4 bg-dosha-vata/5 border border-dosha-vata/20 rounded-xl"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1">
                          <h6 className="font-medium text-dosha-vata">{cluster.name}</h6>
                          <p className="text-sm text-sage-600 mt-1">
                            {cluster.matchedSymptoms.length} of {SYMPTOM_CLUSTERS.find(c => c.name === cluster.name)?.symptoms.length || 0} symptoms matched
                          </p>
                          {cluster.suggestedQuestions.length > 0 && (
                            <div className="mt-2 space-y-1">
                              {cluster.suggestedQuestions.map((q: string, i: number) => (
                                <Button
                                  key={i}
                                  variant="ghost"
                                  size="sm"
                                  className="text-left justify-start p-2 text-xs"
                                  onClick={() => {
                                    const newText = text ? `${text}, ${q.replace('Do you also experience ', '').replace('?', '')}` : q.replace('Do you also experience ', '').replace('?', '');
                                    setText(newText);
                                    recognizeAndUpdate(newText);
                                  }}
                                >
                                  + {q}
                                </Button>
                              ))}
                            </div>
                          )}
                        </div>
                        <div className="text-right">
                          <div className="text-2xl font-bold text-dosha-vata">{Math.round(cluster.confidence * 100)}%</div>
                          <div className="text-xs text-sage-500">Match</div>
                        </div>
                      </div>
                    </motion.div>
                  ))}
                </div>
              )}

              {/* Dosha Analysis Preview */}
              {parsed.matches.length > 0 && (
                <DoshaAnalysisPreview matches={parsed.matches} />
              )}

              {/* Unmatched */}
              {parsed.unmatched.length > 0 && (
                <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl">
                  <div className="flex items-center gap-2 text-amber-800 mb-2">
                    <AlertCircle className="w-4 h-4" />
                    <span className="font-medium">Unrecognized terms:</span>
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {parsed.unmatched.map((term: string, i: number) => (
                      <span key={i} className="text-xs px-2 py-1 bg-amber-100 rounded-full">{term}</span>
                    ))}
                  </div>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {/* Quick-add Category Chips */}
        <AnimatePresence>
          {showSuggestions && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="space-y-4 pt-4 border-t border-sage-100"
            >
              <h5 className="text-sm font-medium text-sage-700">Quick Add by Category</h5>
              <div className="flex flex-wrap gap-2">
                {CATEGORIES.map(cat => (
                  <Button
                    key={cat.key}
                    variant={activeCategory === cat.key ? 'primary' : 'ghost'}
                    size="sm"
                    onClick={() => toggleCategory(cat.key)}
                    className={clsx(cat.color)}
                  >
                    {cat.icon} {cat.label}
                    {activeCategory === cat.key && <ChevronUp className="w-3 h-3" />}
                    {activeCategory !== cat.key && <ChevronDown className="w-3 h-3" />}
                  </Button>
                ))}
              </div>

              {activeCategory && (
                <AnimatePresence>
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                    className="flex flex-wrap gap-2 p-3 bg-sage-50 rounded-xl"
                  >
                    {getCategorySymptoms(activeCategory).map(symptom => (
                      <Button
                        key={symptom.id}
                        variant="ghost"
                        size="sm"
                        onClick={() => addSymptomFromCategory(symptom.name)}
                        className="text-left justify-start"
                      >
                        {symptom.name}
                      </Button>
                    ))}
                  </motion.div>
                </AnimatePresence>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </Card>
  );
}

function DoshaAnalysisPreview({ matches }: { matches: SymptomMatch[] }) {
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

  if (totalWeight === 0) return null;

  scores.vata = Math.round((scores.vata / totalWeight) * 100);
  scores.pitta = Math.round((scores.pitta / totalWeight) * 100);
  scores.kapha = Math.round((scores.kapha / totalWeight) * 100);

  const maxDosha = Object.entries(scores).sort((a, b) => b[1] - a[1])[0][0];

  const doshaInfo = {
    vata: { label: 'Vata', color: 'dosha-vata', icon: '💨', desc: 'Air & Space - Movement, dryness, cold' },
    pitta: { label: 'Pitta', color: 'dosha-pitta', icon: '🔥', desc: 'Fire & Water - Heat, metabolism, transformation' },
    kapha: { label: 'Kapha', color: 'dosha-kapha', icon: '🌊', desc: 'Earth & Water - Structure, stability, lubrication' },
  };

  return (
    <div className="p-4 bg-sage-50 border border-sage-200 rounded-xl">
      <h5 className="font-medium text-sage-900 mb-3 flex items-center gap-2">
        <span className="w-6 h-6 rounded-full bg-ayurveda-100 flex items-center justify-center text-ayurveda-600 text-xs">⚖️</span>
        Dosha Pattern Analysis
      </h5>
      <div className="grid grid-cols-3 gap-3">
        {(Object.keys(doshaInfo) as Array<'vata' | 'pitta' | 'kapha'>).map(dosha => {
          const info = doshaInfo[dosha];
          const score = scores[dosha];
          const isPrimary = dosha === maxDosha;
          return (
            <div
              key={dosha}
              className={clsx(
                'p-3 rounded-xl text-center',
                isPrimary ? `bg-${info.color}/10 border-2 border-${info.color}` : 'bg-white border border-sage-200'
              )}
            >
              <div className="text-2xl mb-1">{info.icon}</div>
              <div className="font-semibold text-sage-900">{info.label}</div>
              <div className={clsx('text-2xl font-bold', isPrimary ? `text-${info.color}` : 'text-sage-600')}>{score}%</div>
              {isPrimary && <div className="text-xs text-ayurveda-600 mt-1">Primary</div>}
            </div>
          );
        })}
      </div>
      <p className="text-sm text-sage-600 mt-3 text-center">
        Primary imbalance: <strong className={`text-${doshaInfo[maxDosha as keyof typeof doshaInfo].color}`}>{doshaInfo[maxDosha as keyof typeof doshaInfo].label}</strong> — {doshaInfo[maxDosha as keyof typeof doshaInfo].desc}
      </p>
    </div>
  );
}