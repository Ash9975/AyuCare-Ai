'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { Mail, Loader2, ArrowLeft, Leaf, CheckCircle } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Card } from '../components/ui/Card';
import { toast } from 'react-hot-toast';

interface ForgotPasswordFormData {
  email: string;
}

/**
 * Reads a response body as JSON without ever throwing.
 * Empty/non-JSON bodies resolve to null (same pattern as app/providers.tsx)
 * so callers can surface a readable, status-based error.
 */
async function readJson(response: Response): Promise<any | null> {
  let text = '';
  try {
    text = await response.text();
  } catch {
    return null;
  }
  if (!text.trim()) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

/** Prefers the backend's own message, then its error code, then a status-based fallback. */
function serverMessage(result: any, response: Response, fallback: string): string {
  if (result && typeof result.message === 'string' && result.message) return result.message;
  if (result && typeof result.error === 'string' && result.error) return result.error;
  return `${fallback} (HTTP ${response.status})`;
}

export function ForgotPasswordPage() {
  const [isLoading, setIsLoading] = useState(false);
  const [isSent, setIsSent] = useState(false);
  const [sentMessage, setSentMessage] = useState('');
  const [devToken, setDevToken] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotPasswordFormData>();

  const onSubmit = async (data: ForgotPasswordFormData) => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const response = await fetch('/api/auth/forgot-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: data.email }),
      });
      const result = await readJson(response);

      if (!response.ok) {
        // 400 validation errors and other HTTP failures: show the server's
        // message inline — never a fake success.
        setErrorMessage(serverMessage(result, response, 'Failed to send reset email'));
        return;
      }

      const message =
        result && typeof result.message === 'string' && result.message
          ? result.message
          : 'If email exists, reset instructions sent';
      setSentMessage(message);
      // dev_token is only returned when FLASK_ENV=development.
      setDevToken(result && typeof result.dev_token === 'string' ? result.dev_token : null);
      setIsSent(true);
      toast.success(message);
    } catch {
      // Network-level failure only (fetch itself threw).
      toast.error('Could not reach the server. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  if (isSent) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full"
      >
        <div className="text-center mb-8">
          <Link to="/login" className="inline-flex items-center gap-1 text-sage-600 hover:text-sage-900 mb-6">
            <ArrowLeft className="w-4 h-4" />
            Back to Sign In
          </Link>
          <div className="w-20 h-20 rounded-full bg-green-100 dark:bg-green-900 flex items-center justify-center mx-auto mb-4">
            <CheckCircle className="w-10 h-10 text-green-600 dark:text-green-400" />
          </div>
          <h1 className="font-display text-2xl font-bold text-sage-900">Check Your Email</h1>
          <p className="text-sage-600 mt-1">{sentMessage}</p>
        </div>

        <Card variant="outlined" padding="lg" className="bg-green-50 dark:bg-green-950 border-green-200 dark:border-green-900">
          <div className="text-center">
            <Mail className="w-8 h-8 mx-auto mb-3 text-green-600 dark:text-green-400" />
            <h3 className="font-semibold text-sage-900 mb-2">Next Steps</h3>
            {devToken ? (
              <div className="mb-4 p-3 rounded-lg bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900 text-left">
                <p className="text-sm font-semibold text-amber-800 dark:text-amber-200">
                  Development mode: the backend returned the reset token directly instead of sending an email.
                </p>
                <p className="text-sm text-amber-700 dark:text-amber-300 mt-2">
                  <Link
                    to={`/reset-password?token=${encodeURIComponent(devToken)}`}
                    className="font-medium underline"
                  >
                    Continue to reset password
                  </Link>
                </p>
                <code className="block mt-2 text-xs text-amber-900 dark:text-amber-100 break-all">{devToken}</code>
              </div>
            ) : (
              <p className="text-sage-600 mb-4">
                Follow the link in the email to choose a new password.
              </p>
            )}
            <Link to="/login">
              <Button variant="primary" className="w-full">
                Back to Sign In
              </Button>
            </Link>
          </div>
        </Card>
      </motion.div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="w-full"
    >
      <div className="text-center mb-8">
        <Link to="/login" className="inline-flex items-center gap-1 text-sage-600 hover:text-sage-900 mb-6">
          <ArrowLeft className="w-4 h-4" />
          Back to Sign In
        </Link>
        <div className="w-16 h-16 rounded-full bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center mx-auto mb-4">
          <Leaf className="w-8 h-8 text-ayurveda-600 dark:text-ayurveda-400" />
        </div>
        <h1 className="font-display text-2xl font-bold text-sage-900">Forgot Password</h1>
        <p className="text-sage-600 mt-1">Enter your email and we'll send you a link to reset your password</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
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
            error={errors.email?.message}
          />
        </div>

        {errorMessage && (
          <p role="alert" className="text-sm text-red-600 dark:text-red-400">
            {errorMessage}
          </p>
        )}

        <Button
          type="submit"
          className="w-full"
          size="lg"
          loading={isLoading}
        >
          <Loader2 className="w-5 h-5" />
          Send Reset Link
        </Button>
      </form>

      <div className="mt-6 text-center">
        <p className="text-sm text-sage-600">
          Remember your password?{' '}
          <Link to="/login" className="font-medium text-ayurveda-600 dark:text-ayurveda-400 hover:text-ayurveda-700 dark:hover:text-ayurveda-300">
            Sign in
          </Link>
        </p>
      </div>
    </motion.div>
  );
}
