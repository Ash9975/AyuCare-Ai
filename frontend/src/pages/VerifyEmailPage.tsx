'use client';

import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Link, useSearchParams } from 'react-router-dom';
import { Mail, Loader2, ArrowLeft, Leaf, CheckCircle, AlertCircle, Clock } from 'lucide-react';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';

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

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const { refreshUser } = useAuth();
  const [_isLoading, setIsLoading] = useState(false);
  const [isVerified, setIsVerified] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // The verification token is single-use on the backend; never fire twice for
  // the same token (React StrictMode runs effects twice in development).
  const attemptedTokenRef = useRef<string | null>(null);

  useEffect(() => {
    if (token && attemptedTokenRef.current !== token) {
      attemptedTokenRef.current = token;
      verifyEmail(token);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const verifyEmail = async (verificationToken: string) => {
    setIsLoading(true);
    setError(null);
    try {
      // user_id is required by POST /api/auth/verify-email and is not in the
      // URL — resolve it from the API session.
      const accessToken = localStorage.getItem('access_token');
      if (!accessToken) {
        setError(
          'Please sign in to your account first, then open the verification link again.'
        );
        return;
      }

      const meResponse = await fetch('/api/users/me', {
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      const meData = await readJson(meResponse);
      if (!meResponse.ok || !meData || !meData.user || typeof meData.user.id !== 'number') {
        setError(
          'Your session could not be loaded. Please sign in again, then open the verification link.'
        );
        return;
      }

      const response = await fetch('/api/auth/verify-email', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token: verificationToken, user_id: meData.user.id }),
      });
      const result = await readJson(response);

      if (!response.ok) {
        if (result && typeof result.message === 'string' && result.message) {
          setError(result.message);
        } else if (result && result.error === 'user_id_required') {
          setError('Your account could not be identified. Please sign in again, then reopen this link.');
        } else {
          setError('Invalid or expired verification link');
        }
        return;
      }

      setIsVerified(true);
      try {
        // Refresh the session so email_verified reflects the new state.
        await refreshUser();
      } catch {
        // Verification already succeeded; a session refresh failure is non-fatal.
      }
    } catch {
      setError('Could not reach the server to verify your email. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  if (!token) {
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
        <h1 className="font-display text-2xl font-bold text-sage-900">Invalid Verification Link</h1>
        <p className="text-sage-600 mt-1">This email verification link is missing or invalid.</p>
        <Link to="/register">
          <Button variant="primary" className="mt-4 w-full">
            Sign Up Instead
          </Button>
        </Link>
      </motion.div>
    );
  }

  if (isVerified) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full text-center"
      >
        <div className="w-20 h-20 rounded-full bg-green-100 dark:bg-green-900 flex items-center justify-center mx-auto mb-4">
          <CheckCircle className="w-10 h-10 text-green-600 dark:text-green-400" />
        </div>
        <h1 className="font-display text-2xl font-bold text-sage-900">Email Verified Successfully</h1>
        <p className="text-sage-600 mt-1">Your email has been verified. You can now sign in to your account.</p>
        <Link to="/login">
          <Button variant="primary" className="mt-6 w-full">
            <Mail className="w-5 h-5 mr-2" />
            Sign In Now
          </Button>
        </Link>
      </motion.div>
    );
  }

  if (error) {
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
        <h1 className="font-display text-2xl font-bold text-sage-900">Verification Failed</h1>
        <p className="text-sage-600 mt-1">{error}</p>
        <div className="mt-6 flex flex-col sm:flex-row gap-3 justify-center">
          <Link to="/register">
            <Button variant="primary" className="w-full sm:w-auto">
              <Mail className="w-5 h-5 mr-2" />
              Resend Verification
            </Button>
          </Link>
          <Link to="/login">
            <Button variant="secondary" className="w-full sm:w-auto">
              Sign In
            </Button>
          </Link>
        </div>
      </motion.div>
    );
  }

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
      <div className="w-16 h-16 rounded-full bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center mx-auto mb-4">
        <Leaf className="w-8 h-8 text-ayurveda-600 dark:text-ayurveda-400" />
      </div>
      <h1 className="font-display text-2xl font-bold text-sage-900">Verifying Your Email</h1>
      <p className="text-sage-600 mt-1">Please wait while we verify your email address</p>

      <div className="mt-8 space-y-4">
        <div className="flex items-center justify-center gap-3">
          <Loader2 className="w-8 h-8 animate-spin text-ayurveda-500" />
          <span className="text-sage-600">Verifying...</span>
        </div>
        <p className="text-sm text-sage-500">
          <Clock className="w-4 h-4 inline mr-1" />
          This may take a few seconds
        </p>
      </div>
    </motion.div>
  );
}
