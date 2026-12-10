'use client';

import { useState, useRef } from 'react';
import { motion } from 'framer-motion';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Loader2, CheckCircle, ChevronRight, ChevronLeft } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Modal } from '../components/ui/Modal';
import { toast } from 'react-hot-toast';

interface RegisterFormData {
  name: string;
  email: string;
  password: string;
  password_confirm: string;
  consent_terms: boolean;
  consent_privacy: boolean;
  consent_medical: boolean;
  consent_data_processing: boolean;
  language: string;
}

const languageOptions = [
  { code: 'en', name: 'English', native: 'English' },
  { code: 'hi', name: 'Hindi', native: 'हिन्दी' },
  { code: 'mr', name: 'Marathi', native: 'मराठी' },
];

export function RegisterPage() {
  const navigate = useNavigate();
  const { register: registerUser, isLoading: authLoading } = useAuth();
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const submittingRef = useRef(false); // blocks duplicate submits before state updates flush
  const [currentStep, setCurrentStep] = useState(1);
  const [errors, setErrors] = useState<Record<string, string>>({});
  // Which legal-summary dialog is open ('terms' | 'privacy'), or null when closed.
  const [legalModal, setLegalModal] = useState<'terms' | 'privacy' | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    setError,
    clearErrors,
    formState: { errors: formErrors },
  } = useForm<RegisterFormData>({
    defaultValues: {
      language: 'en',
      consent_terms: false,
      consent_privacy: false,
      consent_medical: false,
      consent_data_processing: false,
    },
  });

  const password = watch('password') ?? '';

  const validateStep1 = (data: Partial<RegisterFormData>): boolean => {
    const newErrors: Record<string, string> = {};

    if (!data.name?.trim()) {
      newErrors.name = 'Name is required';
    }

    if (!data.email) {
      newErrors.email = 'Email is required';
    } else if (!/^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i.test(data.email)) {
      newErrors.email = 'Invalid email address';
    }

    if (!data.password) {
      newErrors.password = 'Password is required';
    } else if (data.password.length < 8) {
      newErrors.password = 'Password must be at least 8 characters';
    } else if (!/[A-Z]/.test(data.password)) {
      newErrors.password = 'Password must contain at least one uppercase letter';
    } else if (!/[a-z]/.test(data.password)) {
      newErrors.password = 'Password must contain at least one lowercase letter';
    } else if (!/[0-9]/.test(data.password)) {
      newErrors.password = 'Password must contain at least one number';
    }

    if (!data.password_confirm) {
      newErrors.password_confirm = 'Please confirm your password';
    } else if (data.password !== data.password_confirm) {
      newErrors.password_confirm = 'Passwords do not match';
    }

    if (Object.keys(newErrors).length > 0) {
      Object.entries(newErrors).forEach(([key, message]) => setError(key as keyof RegisterFormData, { message }));
      setErrors(newErrors);
      return false;
    }

    setErrors({});
    return true;
  };

  const validateStep2 = (data: Partial<RegisterFormData>): boolean => {
    const requiredConsents = ['consent_terms', 'consent_privacy', 'consent_medical', 'consent_data_processing'];
    const newErrors: Record<string, string> = {};

    requiredConsents.forEach((consent) => {
      if (!data[consent as keyof RegisterFormData]) {
        newErrors[consent] = 'This consent is required';
      }
    });

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return false;
    }

    setErrors({});
    return true;
  };

  const onSubmit = async (data: RegisterFormData) => {
    if (submittingRef.current) return; // a second click must not fire a second request
    submittingRef.current = true;
    setIsLoading(true);
    try {
      await registerUser(data);
      toast.success('Account created successfully!');
      navigate('/onboarding');
    } catch (error) {
      // The provider throws readable messages (backend message, or a clear
      // status-based message when the body was empty/non-JSON).
      toast.error(error instanceof Error ? error.message : 'Registration failed');
    } finally {
      submittingRef.current = false;
      setIsLoading(false); // always reset, success or failure — button never sticks
    }
  };

  const nextStep = () => {
    const stepData = watch();
    if (currentStep === 1) {
      if (validateStep1(stepData)) {
        setCurrentStep(2);
      }
    } else if (currentStep === 2) {
      if (validateStep2(stepData)) {
        handleSubmit(onSubmit)();
      }
    }
  };

  const prevStep = () => {
    setCurrentStep(currentStep - 1);
    clearErrors();
    setErrors({});
  };

  return (
    <>
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="w-full"
    >
      {/* Progress Indicator */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          {[1, 2].map((step) => (
            <div key={step} className="flex items-center">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold transition-all ${
                step <= currentStep ? 'bg-ayurveda-500 text-white' : 'bg-sage-200 text-sage-500'
              }`}>
                {step <= currentStep ? <CheckCircle className="w-5 h-5" /> : step}
              </div>
              {step < 2 && (
                <div className={`hidden sm:block w-16 h-1 mx-2 transition-all ${
                  step < currentStep ? 'bg-ayurveda-500' : 'bg-sage-200'
                }`} />
              )}
            </div>
          ))}
        </div>
        <div className="flex justify-between mt-2 text-xs text-sage-500">
          <span className={currentStep === 1 ? 'font-medium text-ayurveda-600 dark:text-ayurveda-400' : ''}>Account Details</span>
          <span className={currentStep === 2 ? 'font-medium text-ayurveda-600 dark:text-ayurveda-400' : ''}>Consents & Preferences</span>
        </div>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
        {/* Step 1: Account Details */}
        {currentStep === 1 && (
          <motion.div
            key="step1"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
          >
            <div className="text-center mb-6">
              <h2 className="font-display text-xl font-bold text-sage-900">Create Your Account</h2>
              <p className="text-sage-600 mt-1">Enter your details to get started</p>
            </div>

            <div className="space-y-2">
              <label htmlFor="name" className="label">Full Name</label>
              <Input
                {...register('name', { required: 'Name is required' })}
                id="name"
                type="text"
                placeholder="John Doe"
                autoComplete="name"
                error={errors.name || formErrors.name?.message}
              />
            </div>

            <div className="space-y-2">
              <label htmlFor="email" className="label">Email Address</label>
              <Input
                {...register('email', {
                  required: 'Email is required',
                  pattern: {
                    value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
                    message: 'Invalid email address',
                  },
                })}
                id="email"
                type="email"
                placeholder="you@example.com"
                autoComplete="email"
                error={errors.email || formErrors.email?.message}
              />
            </div>

            <div className="space-y-2">
              <label htmlFor="password" className="label">Password</label>
              <Input
                {...register('password', {
                  required: 'Password is required',
                  minLength: { value: 8, message: 'Password must be at least 8 characters' },
                })}
                id="password"
                type={showPassword ? 'text' : 'password'}
                placeholder="••••••••"
                autoComplete="new-password"
                error={errors.password || formErrors.password?.message}
                rightIcon={
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="text-sage-400 hover:text-sage-600"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                }
              />
              <div className="mt-2 space-y-1 text-xs text-sage-500">
                <div className={`flex items-center gap-1.5 ${password.length >= 8 ? 'text-green-600 dark:text-green-400' : 'text-sage-400'}`}>
                  <CheckCircle className="w-3 h-3" /> At least 8 characters
                </div>
                <div className={`flex items-center gap-1.5 ${/[A-Z]/.test(password) ? 'text-green-600 dark:text-green-400' : 'text-sage-400'}`}>
                  <CheckCircle className="w-3 h-3" /> One uppercase letter
                </div>
                <div className={`flex items-center gap-1.5 ${/[a-z]/.test(password) ? 'text-green-600 dark:text-green-400' : 'text-sage-400'}`}>
                  <CheckCircle className="w-3 h-3" /> One lowercase letter
                </div>
                <div className={`flex items-center gap-1.5 ${/[0-9]/.test(password) ? 'text-green-600 dark:text-green-400' : 'text-sage-400'}`}>
                  <CheckCircle className="w-3 h-3" /> One number
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <label htmlFor="password_confirm" className="label">Confirm Password</label>
              <Input
                {...register('password_confirm', { required: 'Please confirm your password' })}
                id="password_confirm"
                type={showConfirmPassword ? 'text' : 'password'}
                placeholder="••••••••"
                autoComplete="new-password"
                error={errors.password_confirm || formErrors.password_confirm?.message}
                rightIcon={
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="text-sage-400 hover:text-sage-600"
                    aria-label={showConfirmPassword ? 'Hide password' : 'Show password'}
                  >
                    {showConfirmPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                }
              />
            </div>

            <div className="space-y-2">
              <label className="label">Preferred Language</label>
              <select
                {...register('language')}
                className="input w-full"
              >
                {languageOptions.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.name} ({lang.native})
                  </option>
                ))}
              </select>
            </div>
          </motion.div>
        )}

        {/* Step 2: Consents & Preferences */}
        {currentStep === 2 && (
          <motion.div
            key="step2"
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: 20 }}
          >
            <div className="text-center mb-6">
              <h2 className="font-display text-xl font-bold text-sage-900">Consents & Preferences</h2>
              <p className="text-sage-600 mt-1">Please review and accept the required agreements</p>
            </div>

            <div className="space-y-4">
              <div className="p-4 bg-sage-50 rounded-xl border border-sage-200">
                <div className="flex items-start gap-3">
                  <input
                    {...register('consent_terms')}
                    id="consent_terms"
                    type="checkbox"
                    className="w-5 h-5 mt-0.5 rounded border-sage-300 text-ayurveda-600 dark:text-ayurveda-400 focus:ring-ayurveda-500"
                    required
                  />
                  <div>
                    <label htmlFor="consent_terms" className="font-medium text-sage-900">
                      Terms of Service <span className="text-red-500">*</span>
                    </label>
                    <p className="text-sm text-sage-600 mt-1">
                      I agree to the <button type="button" onClick={() => setLegalModal('terms')} className="text-ayurveda-600 dark:text-ayurveda-400 hover:underline cursor-pointer">Terms of Service</button> governing the use of AyuCare.
                    </p>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-sage-50 rounded-xl border border-sage-200">
                <div className="flex items-start gap-3">
                  <input
                    {...register('consent_privacy')}
                    id="consent_privacy"
                    type="checkbox"
                    className="w-5 h-5 mt-0.5 rounded border-sage-300 text-ayurveda-600 dark:text-ayurveda-400 focus:ring-ayurveda-500"
                    required
                  />
                  <div>
                    <label htmlFor="consent_privacy" className="font-medium text-sage-900">
                      Privacy Policy <span className="text-red-500">*</span>
                    </label>
                    <p className="text-sm text-sage-600 mt-1">
                      I have read and accept the <button type="button" onClick={() => setLegalModal('privacy')} className="text-ayurveda-600 dark:text-ayurveda-400 hover:underline cursor-pointer">Privacy Policy</button> regarding my personal data.
                    </p>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-amber-50 dark:bg-amber-950 rounded-xl border border-amber-200 dark:border-amber-900">
                <div className="flex items-start gap-3">
                  <input
                    {...register('consent_medical')}
                    id="consent_medical"
                    type="checkbox"
                    className="w-5 h-5 mt-0.5 rounded border-sage-300 text-ayurveda-600 dark:text-ayurveda-400 focus:ring-ayurveda-500"
                    required
                  />
                  <div>
                    <label htmlFor="consent_medical" className="font-medium text-sage-900">
                      Medical Disclaimer <span className="text-red-500">*</span>
                    </label>
                    <p className="text-sm text-sage-600 mt-1">
                      I understand that AyuCare provides wellness information only, not medical advice, diagnosis, or treatment.
                      I will consult qualified healthcare professionals for medical concerns.
                    </p>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-sage-50 rounded-xl border border-sage-200">
                <div className="flex items-start gap-3">
                  <input
                    {...register('consent_data_processing')}
                    id="consent_data_processing"
                    type="checkbox"
                    className="w-5 h-5 mt-0.5 rounded border-sage-300 text-ayurveda-600 dark:text-ayurveda-400 focus:ring-ayurveda-500"
                    required
                  />
                  <div>
                    <label htmlFor="consent_data_processing" className="font-medium text-sage-900">
                      Data Processing <span className="text-red-500">*</span>
                    </label>
                    <p className="text-sm text-sage-600 mt-1">
                      I consent to the processing of my health data for personalized wellness recommendations as described in the Privacy Policy.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* Navigation Buttons */}
        <div className="flex gap-3 pt-4">
          {currentStep === 1 && (
            <Button
              type="button"
              variant="primary"
              size="lg"
              className="w-full"
              onClick={nextStep}
            >
              Continue
              <ChevronRight className="w-5 h-5" />
            </Button>
          )}

          {currentStep === 2 && (
            <>
              <Button
                type="button"
                variant="secondary"
                size="lg"
                className="flex-1"
                onClick={prevStep}
              >
                <ChevronLeft className="w-5 h-5 mr-1" />
                Back
              </Button>
              <Button
                type="submit"
                variant="primary"
                size="lg"
                className="flex-1"
                loading={isLoading || authLoading}
              >
                Create Account
                <Loader2 className="w-5 h-5" />
              </Button>
            </>
          )}
        </div>
      </form>

      <div className="mt-6 text-center">
        <p className="text-sm text-sage-600">
          Already have an account?{' '}
          <Link to="/login" className="font-medium text-ayurveda-600 dark:text-ayurveda-400 hover:text-ayurveda-700 dark:hover:text-ayurveda-300">
            Sign in
          </Link>
        </p>
      </div>
    </motion.div>

    {/* Plain-language summaries for the two legal links (no legal document route exists) */}
    <Modal
      isOpen={legalModal !== null}
      onClose={() => setLegalModal(null)}
      title={legalModal === 'privacy' ? 'Privacy Policy — Summary' : 'Terms of Service — Summary'}
      description="A plain-language summary of what you are agreeing to. This is not the full legal document."
    >
      {legalModal === 'privacy' ? (
        <div className="space-y-3 text-sm text-sage-700">
          <ul className="list-disc pl-5 space-y-2">
            <li>
              We store the name, email, and password you provide, your consent choices, your
              language preference, and the wellness information you enter to get recommendations.
            </li>
            <li>
              We use this data to run your account and generate your recommendations.
              We do not sell your personal data.
            </li>
            <li>
              AyuCare provides wellness information only — not medical advice, diagnosis, or treatment.
            </li>
          </ul>
          <p className="text-xs text-sage-500">
            This is a summary for clarity. A full Privacy Policy document is not published in this
            app yet.
          </p>
        </div>
      ) : (
        <div className="space-y-3 text-sm text-sage-700">
          <ul className="list-disc pl-5 space-y-2">
            <li>You are responsible for keeping your login credentials safe.</li>
            <li>
              AyuCare provides wellness information only — not medical advice, diagnosis, or
              treatment, and it does not replace a qualified healthcare professional.
            </li>
            <li>The account you create is personal to you.</li>
          </ul>
          <p className="text-xs text-sage-500">
            This is a summary for clarity. A full Terms of Service document is not published in this
            app yet.
          </p>
        </div>
      )}
      <div className="mt-4 flex justify-end">
        <Button variant="secondary" type="button" onClick={() => setLegalModal(null)}>
          Close
        </Button>
      </div>
    </Modal>
    </>
  );
}
