'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Link, useSearchParams } from 'react-router-dom';
import { Loader2, ArrowLeft, Leaf, CheckCircle, AlertCircle } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { toast } from 'react-hot-toast';

interface ResetPasswordFormData {
  token: string;
  password: string;
  password_confirm: string;
}

/**
 * Reads a response body as JSON without ever throwing.
 * Empty/non-JSON bodies resolve to null (same pattern as app/providers.tsx).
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

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const tokenFromUrl = searchParams.get('token');
  const [isLoading, setIsLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [tokenError, setTokenError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<ResetPasswordFormData>({
    defaultValues: {
      token: tokenFromUrl ?? '',
      password: '',
      password_confirm: '',
    },
  });

  const password = watch('password');

  const onSubmit = async (data: ResetPasswordFormData) => {
    const resetToken = (tokenFromUrl ?? data.token).trim();
    if (!resetToken) {
      setSubmitError('Reset token is required');
      return;
    }
    setIsLoading(true);
    setSubmitError(null);
    try {
      const response = await fetch('/api/auth/reset-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          token: resetToken,
          password: data.password,
          password_confirm: data.password_confirm,
        }),
      });
      const result = await readJson(response);

      if (!response.ok) {
        if (result && result.error === 'invalid_token') {
          // Show the failure screen with the server's message.
          setTokenError(serverMessage(result, response, 'Invalid or expired reset token'));
          return;
        }
        // validation_error and other HTTP failures: inline, never a fake success.
        setSubmitError(serverMessage(result, response, 'Failed to reset password'));
        return;
      }

      if (!result || result.success !== true) {
        setSubmitError(
          `Failed to reset password: the server returned an unexpected response (HTTP ${response.status})`
        );
        return;
      }

      setIsSuccess(true);
      toast.success(
        typeof result.message === 'string' && result.message
          ? result.message
          : 'Password reset successful'
      );
    } catch {
      // Network-level failure only (fetch itself threw).
      toast.error('Could not reach the server. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  if (tokenError) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full text-center"
      >
        <Link to="/login" className="inline-flex items-center gap-1 text-sage-600 hover:text-sage-900 mb-6">
          <ArrowLeft className="w-4 h-4" />
          Back to Sign In
        </Link>
        <div className="w-16 h-16 rounded-full bg-red-100 dark:bg-red-900 flex items-center justify-center mx-auto mb-4">
          <AlertCircle className="w-8 h-8 text-red-600 dark:text-red-400" />
        </div>
        <h1 className="font-display text-2xl font-bold text-sage-900">Invalid Reset Link</h1>
        <p className="text-sage-600 mt-1">{tokenError}</p>
        <Link to="/forgot-password">
          <Button variant="primary" className="mt-4 w-full">
            Request New Reset Link
          </Button>
        </Link>
      </motion.div>
    );
  }

  if (isSuccess) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full text-center"
      >
        <div className="w-20 h-20 rounded-full bg-green-100 dark:bg-green-900 flex items-center justify-center mx-auto mb-4">
          <CheckCircle className="w-10 h-10 text-green-600 dark:text-green-400" />
        </div>
        <h1 className="font-display text-2xl font-bold text-sage-900">Password Reset Successful</h1>
        <p className="text-sage-600 mt-1">Your password has been updated successfully</p>
        <Link to="/login">
          <Button variant="primary" className="mt-6 w-full">
            Sign In with New Password
          </Button>
        </Link>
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
        <h1 className="font-display text-2xl font-bold text-sage-900">Reset Password</h1>
        <p className="text-sage-600 mt-1">Enter your new password below</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
        {!tokenFromUrl && (
          <div className="space-y-2">
            <label htmlFor="token" className="label">Reset Token</label>
            <Input
              {...register('token', {
                required: 'Reset token is required',
              })}
              id="token"
              type="text"
              placeholder="Paste the token from your reset email"
              autoComplete="off"
              error={errors.token?.message}
            />
            <p className="text-xs text-sage-500">
              Your reset link did not include a token. Paste the token from your password reset email to continue.
            </p>
          </div>
        )}

        <div className="space-y-2">
          <label htmlFor="password" className="label">New Password</label>
          <Input
            {...register('password', {
              required: 'Password is required',
              minLength: { value: 8, message: 'Password must be at least 8 characters' },
            })}
            id="password"
            type="password"
            placeholder="••••••••"
            autoComplete="new-password"
            error={errors.password?.message}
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
          <label htmlFor="password_confirm" className="label">Confirm New Password</label>
          <Input
            {...register('password_confirm', {
              required: 'Please confirm your password',
              validate: (value) => value === password || 'Passwords do not match',
            })}
            id="password_confirm"
            type="password"
            placeholder="••••••••"
            autoComplete="new-password"
            error={errors.password_confirm?.message}
          />
        </div>

        {submitError && (
          <p role="alert" className="text-sm text-red-600 dark:text-red-400">
            {submitError}
          </p>
        )}

        <Button
          type="submit"
          className="w-full"
          size="lg"
          loading={isLoading}
        >
          <Loader2 className="w-5 h-5" />
          Reset Password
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
