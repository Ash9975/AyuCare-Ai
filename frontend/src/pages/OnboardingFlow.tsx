'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight, ArrowLeft, Target, Brain, Heart, Leaf, Zap,
  CheckCircle, AlertCircle, Loader2, Weight, Moon, Sun,
  Utensils, Dumbbell, Bed, GlassWater, Sparkles, User, Shield, Globe
} from 'lucide-react';
import { useForm } from 'react-hook-form';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Card } from '../components/ui/Card';
import { toast } from 'react-hot-toast';

type OnboardingStep = 'welcome' | 'basics' | 'health-goals' | 'conditions' | 'preferences' | 'complete';

interface OnboardingData {
  // Basics
  name: string;
  date_of_birth: string;
  gender: 'male' | 'female' | 'other';
  height_cm: number;
  weight_kg: number;
  // Health goals
  wellness_goals: string[];
  focus_areas: string[];
  // Conditions
  conditions: Array<{ name: string; severity: string; diagnosed_date: string }>;
  allergies: Array<{ allergen: string; severity: string }>;
  medications: Array<{ name: string; dosage: string }>;
  // Preferences
  diet_type: string;
  exercise_frequency: string;
  sleep_hours: number;
  stress_level: string;
  language: string;
}

const GENDER_OPTIONS = [
  { value: 'male', label: 'Male', icon: '♂' },
  { value: 'female', label: 'Female', icon: '♀' },
  { value: 'other', label: 'Other', icon: '⚧' },
] as const;

const WELLNESS_GOALS = [
  { id: 'stress_reduction', label: 'Reduce Stress & Anxiety', icon: Brain },
  { id: 'better_sleep', label: 'Improve Sleep Quality', icon: Moon },
  { id: 'digestive_health', label: 'Better Digestion', icon: Utensils },
  { id: 'energy_boost', label: 'Increase Energy', icon: Zap },
  { id: 'weight_management', label: 'Healthy Weight', icon: Weight },
  { id: 'immunity', label: 'Boost Immunity', icon: Shield },
  { id: 'skin_health', label: 'Healthy Skin', icon: Sparkles },
  { id: 'joint_mobility', label: 'Joint Health', icon: Dumbbell },
];

const FOCUS_AREAS = [
  { id: 'nutrition', label: 'Nutrition & Diet', icon: Utensils },
  { id: 'exercise', label: 'Exercise & Movement', icon: Dumbbell },
  { id: 'sleep', label: 'Sleep & Recovery', icon: Bed },
  { id: 'stress', label: 'Stress Management', icon: Brain },
  { id: 'hydration', label: 'Hydration', icon: GlassWater },
  { id: 'daily_routine', label: 'Daily Routine (Dinacharya)', icon: Sun },
  { id: 'herbal', label: 'Herbal Support', icon: Leaf },
  { id: 'mindfulness', label: 'Mindfulness & Meditation', icon: Sparkles },
];

const DIET_TYPES = [
  { value: 'vegetarian', label: 'Vegetarian' },
  { value: 'vegan', label: 'Vegan' },
  { value: 'omnivore', label: 'Omnivore' },
  { value: 'ayurvedic', label: 'Ayurvedic (Personalized)' },
  { value: 'other', label: 'Other' },
];

const EXERCISE_FREQUENCY = [
  { value: 'none', label: 'None' },
  { value: 'occasional', label: 'Occasional (1-2/week)' },
  { value: 'regular', label: 'Regular (3-4/week)' },
  { value: 'intense', label: 'Intense (5+/week)' },
];

const STRESS_LEVELS = [
  { value: 'low', label: 'Low' },
  { value: 'moderate', label: 'Moderate' },
  { value: 'high', label: 'High' },
  { value: 'very-high', label: 'Very High' },
];

const LANGUAGE_OPTIONS = [
  { code: 'en', name: 'English', native: 'English' },
  { code: 'hi', name: 'Hindi', native: 'हिन्दी' },
  { code: 'mr', name: 'Marathi', native: 'मराठी' },
];

const STEP_CONFIG: Record<OnboardingStep, { title: string; description: string; icon: any }> = {
  welcome: { title: 'Welcome to AyuCare', description: 'Let\'s personalize your wellness journey', icon: Sparkles },
  basics: { title: 'Basic Information', description: 'Help us understand your body better', icon: User },
  'health-goals': { title: 'Wellness Goals', description: 'What would you like to achieve?', icon: Target },
  conditions: { title: 'Health History', description: 'Current conditions, allergies & medications', icon: Heart },
  preferences: { title: 'Lifestyle & Preferences', description: 'Diet, exercise, sleep & stress', icon: Leaf },
  complete: { title: 'All Set!', description: 'Your profile is ready', icon: CheckCircle },
};

function getStepIndex(step: OnboardingStep): number {
  const steps: OnboardingStep[] = ['welcome', 'basics', 'health-goals', 'conditions', 'preferences', 'complete'];
  return steps.indexOf(step);
}

export function OnboardingFlow() {
  const navigate = useNavigate();
  const { refreshUser } = useAuth();
  const [currentStep, setCurrentStep] = useState<OnboardingStep>('welcome');
  const [isLoading, setIsLoading] = useState(false);
  const [completedSteps, setCompletedSteps] = useState<Set<OnboardingStep>>(new Set());

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<OnboardingData>({
    defaultValues: {
      gender: 'male',
      height_cm: 170,
      weight_kg: 70,
      wellness_goals: [],
      focus_areas: [],
      conditions: [],
      allergies: [],
      medications: [],
      diet_type: 'vegetarian',
      exercise_frequency: 'regular',
      sleep_hours: 7,
      stress_level: 'moderate',
      language: 'en',
    },
  });

  const progress = ((getStepIndex(currentStep) + 1) / 6) * 100;

  const nextStep = () => {
    const steps: OnboardingStep[] = ['welcome', 'basics', 'health-goals', 'conditions', 'preferences', 'complete'];
    const currentIndex = steps.indexOf(currentStep);
    if (currentIndex < steps.length - 1) {
      if (currentStep === 'basics') {
        // Validate the basics form before advancing; only proceed when clean.
        handleSubmit(() => {
          setCompletedSteps(prev => new Set(prev).add(currentStep));
          setCurrentStep(steps[currentIndex + 1]);
        })();
        return;
      }
      if (currentStep !== 'welcome') {
        setCompletedSteps(prev => new Set(prev).add(currentStep));
      }
      setCurrentStep(steps[currentIndex + 1]);
    }
  };

  const prevStep = () => {
    const steps: OnboardingStep[] = ['welcome', 'basics', 'health-goals', 'conditions', 'preferences', 'complete'];
    const currentIndex = steps.indexOf(currentStep);
    if (currentIndex > 0) {
      setCurrentStep(steps[currentIndex - 1]);
    }
  };

  /**
   * One place for authenticated JSON calls so every failure surfaces a real
   * server message instead of a generic toast.
   */
  const apiCall = async (url: string, method: string, body?: unknown) => {
    const res = await fetch(url, {
      method,
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${localStorage.getItem('access_token')}`,
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const payload = await res.json().catch(() => ({}));
    if (!res.ok) {
      const detail = typeof payload.detail === 'string' ? payload.detail : null;
      throw new Error(detail || payload.message || `${method} ${url} failed (${res.status})`);
    }
    return payload;
  };

  const onSubmit = async (data: OnboardingData) => {
    setIsLoading(true);
    try {
      // 1. Account basics.
      if (data.name?.trim()) {
        await apiCall('/api/users/me', 'PATCH', { name: data.name.trim() });
      }

      // 2. Health profile. Prakriti/vikriti are deliberately NOT sent here:
      //    onboarding never asks the constitution questions, so writing
      //    invented numbers would poison the profile. Those scores only come
      //    from the guided assessment at /assessment.
      const lifestyle = {
        date_of_birth: data.date_of_birth ? `${data.date_of_birth}T00:00:00` : undefined,
        gender: data.gender,
        height_cm: data.height_cm,
        weight_kg: data.weight_kg,
        diet_type: data.diet_type,
        exercise_frequency: data.exercise_frequency,
        sleep_hours: data.sleep_hours,
        stress_level: data.stress_level,
      };
      const existing = await apiCall('/api/users/me/health-profile', 'GET');
      if (existing?.health_profile) {
        await apiCall('/api/users/me/health-profile', 'PATCH', lifestyle);
      } else {
        await apiCall('/api/users/me/health-profile', 'POST', lifestyle);
      }

      // 3. Health history — every row the user typed becomes a real record.
      //    A single bad row must not throw away the rest of the form, so
      //    failures are collected and reported after the save.
      const skipped: string[] = [];
      const saveAll = async (
        rows: Array<Record<string, string>>,
        url: string,
        label: (row: Record<string, string>) => string,
        build: (row: Record<string, string>) => Record<string, unknown>,
      ) => {
        for (const row of rows) {
          try {
            await apiCall(url, 'POST', build(row));
          } catch {
            skipped.push(label(row));
          }
        }
      };

      await saveAll(
        data.conditions as unknown as Array<Record<string, string>>,
        '/api/users/me/conditions',
        (row) => `condition “${row.name}”`,
        (row) => ({
          name: row.name.trim(),
          severity: row.severity,
          ...(row.diagnosed_date ? { diagnosed_date: `${row.diagnosed_date}T00:00:00` } : {}),
        }),
      );
      await saveAll(
        data.allergies as unknown as Array<Record<string, string>>,
        '/api/users/me/allergies',
        (row) => `allergy “${row.allergen}”`,
        (row) => ({ allergen: row.allergen.trim(), severity: row.severity }),
      );
      await saveAll(
        data.medications as unknown as Array<Record<string, string>>,
        '/api/users/me/medications',
        (row) => `medication “${row.name}”`,
        (row) => ({
          name: row.name.trim(),
          // MedicationCreate has no free-text "dosage" field; instructions is
          // the one that keeps "500mg twice daily" verbatim instead of
          // silently dropping it.
          ...(row.dosage?.trim() ? { instructions: row.dosage.trim() } : {}),
        }),
      );

      // 4. Goals, focus areas and language live in the preferences record.
      await apiCall('/api/users/me/preferences', 'PATCH', {
        language: data.language,
        focus_areas: data.focus_areas,
        wellness_goals: data.wellness_goals.map((id) => ({
          id,
          label: WELLNESS_GOALS.find((goal) => goal.id === id)?.label ?? id,
        })),
      });

      await refreshUser();
      if (skipped.length > 0) {
        toast(`Saved, but these items were rejected: ${skipped.join(', ')}`, { icon: '⚠️' });
      } else {
        toast.success('Profile saved.');
      }
      setCurrentStep('complete');
    } catch (error) {
      // Stay on the step so nothing the user typed is lost.
      toast.error(error instanceof Error ? error.message : 'Failed to complete onboarding');
    } finally {
      setIsLoading(false);
    }
  };

  const addCondition = () => {
    const conditions = watch('conditions') || [];
    setValue('conditions', [...conditions, { name: '', severity: 'mild', diagnosed_date: '' }]);
  };

  const removeCondition = (index: number) => {
    const conditions = watch('conditions') || [];
    setValue('conditions', conditions.filter((_, i) => i !== index));
  };

  const addAllergy = () => {
    const allergies = watch('allergies') || [];
    setValue('allergies', [...allergies, { allergen: '', severity: 'mild' }]);
  };

  const removeAllergy = (index: number) => {
    const allergies = watch('allergies') || [];
    setValue('allergies', allergies.filter((_, i) => i !== index));
  };

  const addMedication = () => {
    const medications = watch('medications') || [];
    setValue('medications', [...medications, { name: '', dosage: '' }]);
  };

  const removeMedication = (index: number) => {
    const medications = watch('medications') || [];
    setValue('medications', medications.filter((_, i) => i !== index));
  };

  const toggleGoal = (goalId: string) => {
    const goals = watch('wellness_goals') || [];
    if (goals.includes(goalId)) {
      setValue('wellness_goals', goals.filter(id => id !== goalId));
    } else {
      setValue('wellness_goals', [...goals, goalId]);
    }
  };

  const toggleFocus = (focusId: string) => {
    const focuses = watch('focus_areas') || [];
    if (focuses.includes(focusId)) {
      setValue('focus_areas', focuses.filter(id => id !== focusId));
    } else {
      setValue('focus_areas', [...focuses, focusId]);
    }
  };

  return (
    <div className="min-h-screen bg-sage-50">
      {/* Progress Bar */}
      <div className="fixed top-0 left-0 right-0 z-40 h-1.5 bg-sage-200">
        <motion.div
          style={{ width: `${progress}%` }}
          className="h-full bg-gradient-to-r from-ayurveda-500 to-dosha-kapha rounded-r-full"
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.5 }}
        />
      </div>

      {/* Step Indicator */}
      <div className="fixed top-6 left-6 right-6 z-30 flex justify-center">
        <div className="flex items-center gap-1 bg-card/80 backdrop-blur-sm rounded-full px-4 py-2 shadow-lg border border-sage-100">
          {['welcome', 'basics', 'health-goals', 'conditions', 'preferences', 'complete'].map((step, i) => {
            const isActive = i === getStepIndex(currentStep);
            const isCompleted = completedSteps.has(step as OnboardingStep);
            return (
              <motion.div
                key={step}
                initial={{ scale: 0.8 }}
                animate={{ scale: 1 }}
                className="flex items-center gap-1"
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold transition-all ${
                  isActive ? 'bg-ayurveda-600 text-white' :
                  isCompleted ? 'bg-green-500 text-on' :
                  'bg-sage-200 text-sage-500'
                }`}>
                  {isCompleted ? <CheckCircle className="w-4 h-4" /> : i + 1}
                </div>
                {i < 5 && (
                  <motion.div
                    className={`w-10 h-0.5 rounded transition-all ${
                      isCompleted ? 'bg-green-500' :
                      i < getStepIndex(currentStep) ? 'bg-ayurveda-500' :
                      'bg-sage-200'
                    }`}
                    initial={{ scaleX: 0 }}
                    animate={{ scaleX: isCompleted || i < getStepIndex(currentStep) ? 1 : 0 }}
                    transition={{ duration: 0.3 }}
                  />
                )}
              </motion.div>
            );
          })}
        </div>
      </div>

      <div className="pt-20 pb-12 px-4">
        <div className="container-main max-w-3xl">
          {/* Step Header */}
          <motion.div
            key={currentStep}
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            className="text-center mb-8"
          >
            <div className="w-14 h-14 rounded-2xl flex items-center justify-center mx-auto mb-4 bg-ayurveda-100 dark:bg-ayurveda-900">
              {(() => {
                const IconComponent = STEP_CONFIG[currentStep].icon;
                return <IconComponent className="w-7 h-7 text-ayurveda-600 dark:text-ayurveda-400" />;
              })()}
            </div>
            <h1 className="font-display text-2xl font-bold text-sage-900">{STEP_CONFIG[currentStep].title}</h1>
            <p className="text-sage-600 mt-1">{STEP_CONFIG[currentStep].description}</p>
          </motion.div>

          {/* Step Content */}
          <AnimatePresence mode="wait">
            {currentStep === 'welcome' && (
              <motion.div
                key="welcome"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -20 }}
                className="space-y-6"
              >
                <Card variant="elevated" padding="lg" className="text-center">
                  <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center mx-auto mb-6">
                    <Sparkles className="w-10 h-10 text-white" />
                  </div>
                  <h2 className="text-2xl font-bold text-sage-900 mb-3">Welcome to AyuCare</h2>
                  <p className="text-sage-600 mb-6 max-w-md mx-auto">
                    We'll help you create a personalized Ayurvedic wellness profile. This takes about 5 minutes and will enable:
                  </p>
                  <div className="grid sm:grid-cols-2 gap-4 text-left max-w-md mx-auto">
                    {[
                      { icon: Brain, text: 'AI-powered symptom analysis' },
                      { icon: Target, text: 'Dosha constitution assessment' },
                      { icon: Leaf, text: 'Classical herbal formulations' },
                      { icon: Shield, text: 'Safety-checked recommendations' },
                      { icon: Utensils, text: 'Personalized nutrition (Pathya/Apathya)' },
                      { icon: Dumbbell, text: 'Daily lifestyle routines (Dinacharya)' },
                    ].map((item, i) => (
                      <div key={i} className="flex items-center gap-3 p-3 bg-sage-50 rounded-xl">
                        <item.icon className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
                        <span className="text-sm text-sage-700">{item.text}</span>
                      </div>
                    ))}
                  </div>
                </Card>

                <Button size="lg" className="w-full" onClick={nextStep}>
                  <ArrowRight className="w-5 h-5 mr-2" />
                  Let's Begin
                </Button>
              </motion.div>
            )}

            {currentStep === 'basics' && (
              <motion.div
                key="basics"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-5"
              >
                {/* No <form onSubmit>: submitting here would fire the final
                    save. Validation happens in nextStep via handleSubmit. */}
                <div className="space-y-5">
                  <div className="grid sm:grid-cols-2 gap-5">
                    <div className="space-y-2">
                      <label className="label">Full Name</label>
                      <Input
                        {...register('name', { required: 'Name is required' })}
                        placeholder="Your name"
                        error={errors.name?.message}
                      />
                    </div>
                    <div className="space-y-2">
                      <label className="label">Date of Birth</label>
                      <Input
                        {...register('date_of_birth', { required: 'Date of birth is required' })}
                        type="date"
                        max={new Date().toISOString().split('T')[0]}
                        error={errors.date_of_birth?.message}
                      />
                    </div>
                  </div>

                  <div className="space-y-2">
                    <label className="label">Gender</label>
                    <div className="grid grid-cols-3 gap-3">
                      {GENDER_OPTIONS.map((option) => (
                        <motion.button
                          key={option.value}
                          type="button"
                          onClick={() => setValue('gender', option.value)}
                          initial={{ scale: 0.9 }}
                          animate={{ scale: 1 }}
                          whileTap={{ scale: 0.95 }}
                          className={`p-4 rounded-xl border-2 text-center transition-all ${
                            watch('gender') === option.value
                              ? 'border-ayurveda-500 bg-ayurveda-50 dark:bg-ayurveda-950'
                              : 'border-sage-200 hover:border-ayurveda-300 dark:hover:border-ayurveda-700'
                          }`}
                        >
                          <span className="text-2xl block mb-1">{option.icon}</span>
                          <span className="font-medium text-sm">{option.label}</span>
                        </motion.button>
                      ))}
                    </div>
                  </div>

                  <div className="grid sm:grid-cols-2 gap-5">
                    <div className="space-y-2">
                      <label className="label">Height (cm)</label>
                      <Input
                        {...register('height_cm', { required: true, min: 50, max: 250, valueAsNumber: true })}
                        type="number"
                        placeholder="170"
                        error={errors.height_cm?.message}
                      />
                    </div>
                    <div className="space-y-2">
                      <label className="label">Weight (kg)</label>
                      <Input
                        {...register('weight_kg', { required: true, min: 20, max: 300, valueAsNumber: true })}
                        type="number"
                        placeholder="70"
                        error={errors.weight_kg?.message}
                      />
                    </div>
                  </div>

                  <Button type="button" size="lg" className="w-full" onClick={nextStep}>
                    Continue
                    <ArrowRight className="w-5 h-5 ml-2" />
                  </Button>
                </div>
              </motion.div>
            )}

            {currentStep === 'health-goals' && (
              <motion.div
                key="health-goals"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
              >
                <p className="text-center text-sage-600 max-w-md mx-auto mb-4">
                  Select your wellness goals and areas you'd like to focus on. This helps us tailor recommendations.
                </p>

                <Card variant="outlined" padding="lg">
                  <h3 className="font-semibold text-sage-900 mb-4 flex items-center gap-2">
                    <Target className="w-5 h-5 text-dosha-vata" />
                    Wellness Goals (select all that apply)
                  </h3>
                  <div className="grid sm:grid-cols-2 gap-3">
                    {WELLNESS_GOALS.map((goal) => (
                      <motion.button
                        key={goal.id}
                        type="button"
                        onClick={() => toggleGoal(goal.id)}
                        initial={{ scale: 0.9 }}
                        animate={{ scale: 1 }}
                        whileTap={{ scale: 0.95 }}
                        className={`p-4 rounded-xl border-2 text-left transition-all flex items-center gap-3 ${
                          watch('wellness_goals').includes(goal.id)
                            ? 'border-dosha-vata bg-dosha-vata/5'
                            : 'border-sage-200 hover:border-dosha-vata/50'
                        }`}
                      >
                        <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ backgroundColor: 'var(--dosha-vata)' }}>
                          <goal.icon className="w-5 h-5 text-on" />
                        </div>
                        <div>
                          <p className="font-medium text-sage-900">{goal.label}</p>
                          <p className="text-xs text-sage-500">Goal</p>
                        </div>
                        {watch('wellness_goals').includes(goal.id) && (
                          <CheckCircle className="w-5 h-5 ml-auto text-dosha-vata" />
                        )}
                      </motion.button>
                    ))}
                  </div>
                </Card>

                <Card variant="outlined" padding="lg">
                  <h3 className="font-semibold text-sage-900 mb-4 flex items-center gap-2">
                    <Leaf className="w-5 h-5 text-dosha-kapha" />
                    Focus Areas (select all that apply)
                  </h3>
                  <div className="grid sm:grid-cols-2 gap-3">
                    {FOCUS_AREAS.map((focus) => (
                      <motion.button
                        key={focus.id}
                        type="button"
                        onClick={() => toggleFocus(focus.id)}
                        initial={{ scale: 0.9 }}
                        animate={{ scale: 1 }}
                        whileTap={{ scale: 0.95 }}
                        className={`p-4 rounded-xl border-2 text-left transition-all flex items-center gap-3 ${
                          watch('focus_areas').includes(focus.id)
                            ? 'border-dosha-kapha bg-dosha-kapha/5'
                            : 'border-sage-200 hover:border-dosha-kapha/50'
                        }`}
                      >
                        <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ backgroundColor: 'var(--dosha-kapha)' }}>
                          <focus.icon className="w-5 h-5 text-on" />
                        </div>
                        <div>
                          <p className="font-medium text-sage-900">{focus.label}</p>
                          <p className="text-xs text-sage-500">Focus Area</p>
                        </div>
                        {watch('focus_areas').includes(focus.id) && (
                          <CheckCircle className="w-5 h-5 ml-auto text-dosha-kapha" />
                        )}
                      </motion.button>
                    ))}
                  </div>
                </Card>

                <Button size="lg" className="w-full" onClick={nextStep}>
                  Continue
                  <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              </motion.div>
            )}

            {currentStep === 'conditions' && (
              <motion.div
                key="conditions"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
              >
                <p className="text-center text-sage-600 max-w-md mx-auto mb-4">
                  Add any current health conditions, allergies, and medications. This helps us provide safer recommendations.
                </p>

                {/* Conditions */}
                <Card variant="outlined" padding="lg">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-sage-900 flex items-center gap-2">
                      <Heart className="w-5 h-5 text-dosha-pitta" />
                      Health Conditions
                    </h3>
                    <Button variant="ghost" size="sm" onClick={addCondition}>
                      <span className="w-5 h-5">+</span> Add
                    </Button>
                  </div>

                  <div className="space-y-3">
                    {watch('conditions').map((condition, index) => (
                      <motion.div
                        key={index}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="p-4 bg-sage-50 rounded-xl border border-sage-200 flex flex-col sm:flex-row gap-3"
                      >
                        <div className="flex-1 space-y-2">
                          <Input
                            {...register(`conditions.${index}.name`, { required: 'Condition name is required' })}
                            placeholder="Condition name (e.g., Hypertension, Diabetes)"
                            error={errors.conditions?.[index]?.name?.message}
                          />
                          <div className="grid sm:grid-cols-3 gap-3">
                            <select
                              {...register(`conditions.${index}.severity`)}
                              className="input"
                            >
                              <option value="mild">Mild</option>
                              <option value="moderate">Moderate</option>
                              <option value="severe">Severe</option>
                              <option value="critical">Critical</option>
                            </select>
                            <Input
                              {...register(`conditions.${index}.diagnosed_date`)}
                              type="date"
                              max={new Date().toISOString().split('T')[0]}
                              placeholder="Diagnosed date"
                            />
                          </div>
                        </div>
                        <Button variant="ghost" size="sm" onClick={() => removeCondition(index)} className="text-red-600 dark:text-red-400">
                          <AlertCircle className="w-4 h-4" />
                        </Button>
                      </motion.div>
                    ))}
                    {watch('conditions').length === 0 && (
                      <div className="text-center py-8 text-sage-500">
                        <p>No conditions added yet. Click "Add" to add one.</p>
                      </div>
                    )}
                  </div>
                </Card>

                {/* Allergies */}
                <Card variant="outlined" padding="lg">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-sage-900 flex items-center gap-2">
                      <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400" />
                      Allergies & Sensitivities
                    </h3>
                    <Button variant="ghost" size="sm" onClick={addAllergy}>
                      <span className="w-5 h-5">+</span> Add
                    </Button>
                  </div>

                  <div className="space-y-3">
                    {watch('allergies').map((allergy, index) => (
                      <motion.div
                        key={index}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="p-4 bg-sage-50 rounded-xl border border-sage-200 flex flex-col sm:flex-row gap-3"
                      >
                        <div className="flex-1 space-y-2">
                          <Input
                            {...register(`allergies.${index}.allergen`, { required: 'Allergen name is required' })}
                            placeholder="Allergen (e.g., Peanuts, Penicillin, Pollen)"
                            error={errors.allergies?.[index]?.allergen?.message}
                          />
                          <select
                            {...register(`allergies.${index}.severity`)}
                            className="input w-full sm:w-auto"
                          >
                            <option value="mild">Mild</option>
                            <option value="moderate">Moderate</option>
                            <option value="severe">Severe</option>
                            <option value="anaphylactic">Anaphylactic</option>
                          </select>
                        </div>
                        <Button variant="ghost" size="sm" onClick={() => removeAllergy(index)} className="text-red-600 dark:text-red-400">
                          <AlertCircle className="w-4 h-4" />
                        </Button>
                      </motion.div>
                    ))}
                    {watch('allergies').length === 0 && (
                      <div className="text-center py-8 text-sage-500">
                        <p>No allergies added yet. Click "Add" to add one.</p>
                      </div>
                    )}
                  </div>
                </Card>

                {/* Medications */}
                <Card variant="outlined" padding="lg">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-sage-900 flex items-center gap-2">
                      <Utensils className="w-5 h-5 text-dosha-kapha" />
                      Current Medications & Supplements
                    </h3>
                    <Button variant="ghost" size="sm" onClick={addMedication}>
                      <span className="w-5 h-5">+</span> Add
                    </Button>
                  </div>

                  <div className="space-y-3">
                    {watch('medications').map((med, index) => (
                      <motion.div
                        key={index}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="p-4 bg-sage-50 rounded-xl border border-sage-200 flex flex-col sm:flex-row gap-3"
                      >
                        <div className="flex-1 space-y-2">
                          <Input
                            {...register(`medications.${index}.name`, { required: 'Medication name is required' })}
                            placeholder="Medication/Supplement name"
                            error={errors.medications?.[index]?.name?.message}
                          />
                          <Input
                            {...register(`medications.${index}.dosage`)}
                            placeholder="Dosage (e.g., 500mg twice daily)"
                          />
                        </div>
                        <Button variant="ghost" size="sm" onClick={() => removeMedication(index)} className="text-red-600 dark:text-red-400">
                          <AlertCircle className="w-4 h-4" />
                        </Button>
                      </motion.div>
                    ))}
                    {watch('medications').length === 0 && (
                      <div className="text-center py-8 text-sage-500">
                        <p>No medications added yet. Click "Add" to add one.</p>
                      </div>
                    )}
                  </div>
                </Card>

                <Button size="lg" className="w-full" onClick={nextStep}>
                  Continue
                  <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              </motion.div>
            )}

            {currentStep === 'preferences' && (
              <motion.div
                key="preferences"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
              >
                <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
                  <Card variant="outlined" padding="lg">
                    <h3 className="font-semibold text-sage-900 mb-4 flex items-center gap-2">
                      <Utensils className="w-5 h-5 text-dosha-kapha" />
                      Diet & Nutrition
                    </h3>
                    <div className="space-y-4">
                      <div className="space-y-2">
                        <label className="label">Diet Type</label>
                        <select {...register('diet_type')} className="input">
                          {DIET_TYPES.map((diet) => (
                            <option key={diet.value} value={diet.value}>{diet.label}</option>
                          ))}
                        </select>
                      </div>
                    </div>
                  </Card>

                  <Card variant="outlined" padding="lg">
                    <h3 className="font-semibold text-sage-900 mb-4 flex items-center gap-2">
                      <Dumbbell className="w-5 h-5 text-dosha-vata" />
                      Exercise & Activity
                    </h3>
                    <div className="space-y-4">
                      <div className="space-y-2">
                        <label className="label">Exercise Frequency</label>
                        <select {...register('exercise_frequency')} className="input">
                          {EXERCISE_FREQUENCY.map((ex) => (
                            <option key={ex.value} value={ex.value}>{ex.label}</option>
                          ))}
                        </select>
                      </div>
                    </div>
                  </Card>

                  <Card variant="outlined" padding="lg">
                    <h3 className="font-semibold text-sage-900 mb-4 flex items-center gap-2">
                      <Bed className="w-5 h-5 text-dosha-vata" />
                      Sleep & Stress
                    </h3>
                    <div className="grid sm:grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <label className="label">Sleep Hours (per night)</label>
                        <Input
                          {...register('sleep_hours', { required: true, min: 0, max: 24, valueAsNumber: true })}
                          type="number"
                          placeholder="7"
                        />
                      </div>
                      <div className="space-y-2">
                        <label className="label">Stress Level</label>
                        <select {...register('stress_level')} className="input">
                          {STRESS_LEVELS.map((sl) => (
                            <option key={sl.value} value={sl.value}>{sl.label}</option>
                          ))}
                        </select>
                      </div>
                    </div>
                  </Card>

                  <Card variant="outlined" padding="lg">
                    <h3 className="font-semibold text-sage-900 mb-4 flex items-center gap-2">
                      <Globe className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
                      Language Preference
                    </h3>
                    <select {...register('language')} className="input">
                      {LANGUAGE_OPTIONS.map((lang) => (
                        <option key={lang.code} value={lang.code}>{lang.name} ({lang.native})</option>
                      ))}
                    </select>
                  </Card>

                  <Button type="submit" size="lg" className="w-full" loading={isLoading}>
                    Complete Setup
                    <Loader2 className="w-5 h-5 ml-2" />
                  </Button>
                </form>
              </motion.div>
            )}

            {currentStep === 'complete' && (
              <motion.div
                key="complete"
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                className="text-center space-y-6"
              >
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: 'spring', stiffness: 200, damping: 15 }}
                  className="w-24 h-24 rounded-full bg-gradient-to-br from-green-500 to-emerald-600 dark:bg-none dark:bg-green-600 flex items-center justify-center mx-auto mb-6"
                >
                  <CheckCircle className="w-12 h-12 text-white dark:text-on" />
                </motion.div>

                <h2 className="font-display text-3xl font-bold text-sage-900">You're All Set!</h2>
                <p className="text-sage-600 max-w-md mx-auto">
                  Your details, goals and health history are saved to your
                  account. Take the constitution assessment whenever you want
                  Prakriti &amp; Vikriti insights on top of this.
                </p>

                <Card variant="elevated" padding="lg" className="max-w-md mx-auto">
                  <h3 className="font-semibold text-sage-900 mb-4">What's Next?</h3>
                  <div className="space-y-3 text-left">
                    {[
                      'Start a conversation with your AI wellness assistant',
                      'Complete your dosha assessment for deeper insights',
                      'Log your first daily wellness entry',
                      'Explore personalized herbal formulations',
                      'Set up daily reminders and tracking',
                    ].map((item, i) => (
                      <div key={i} className="flex items-center gap-3 p-3 bg-sage-50 rounded-xl">
                        <div className="w-8 h-8 rounded-lg bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center">
                          <CheckCircle className="w-4 h-4 text-ayurveda-600 dark:text-ayurveda-400" />
                        </div>
                        <span className="text-sm text-sage-700">{item}</span>
                      </div>
                    ))}
                  </div>
                </Card>

                <div className="flex flex-col sm:flex-row gap-3 justify-center">
                  <Button size="lg" onClick={() => navigate('/dashboard')}>
                    <Sparkles className="w-5 h-5 mr-2" />
                    Go to Dashboard
                  </Button>
                  <Button size="lg" variant="secondary" onClick={() => navigate('/chat')}>
                    <Zap className="w-5 h-5 mr-2" />
                    Chat with AI
                  </Button>
                </div>
              </motion.div>
            )}

            {/* Navigation Buttons */}
            <div className="flex gap-3 pt-4 justify-between">
              {currentStep !== 'welcome' && currentStep !== 'complete' && (
                <Button variant="secondary" size="lg" onClick={prevStep}>
                  <ArrowLeft className="w-5 h-5 mr-2" />
                  Back
                </Button>
              )}
              {currentStep !== 'complete' && (
                <Button
                  size="lg"
                  onClick={currentStep === 'preferences' ? () => handleSubmit(onSubmit)() : nextStep}
                  disabled={isLoading}
                  className={currentStep === 'welcome' ? 'w-full' : 'flex-1'}
                >
                  {currentStep === 'preferences' ? 'Complete Setup' : 'Continue'}
                  <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              )}
            </div>
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}
