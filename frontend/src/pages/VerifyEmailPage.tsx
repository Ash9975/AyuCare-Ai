'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Link, useSearchParams } from 'react-router-dom';
import { Mail, Loader2, ArrowLeft, Leaf, CheckCircle, AlertCircle, Clock } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const [isLoading, setIsLoading] = useState(false);
  const [isVerified, setIsVerified] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (token) {
      verifyEmail(token);
    }
  }, [token]);

  const verifyEmail = async (verificationToken: string) => {
    setIsLoading(true);
    try {
      // In production, call API with token
      await new Promise(resolve => setTimeout(resolve, 1500));
      setIsVerified(true);
    } catch (error) {
      setError('Invalid or expired verification link');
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
        <div className="w-16 h-16 rounded-full bg-red-100 flex items-center justify-center mx-auto mb-4">
          <AlertCircle className="w-8 h-8 text-red-600" />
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
        <div className="w-20 h-20 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-4">
          <CheckCircle className="w-10 h-10 text-green-600" />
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
        <div className="w-16 h-16 rounded-full bg-red-100 flex items-center justify-center mx-auto mb-4">
          <AlertCircle className="w-8 h-8 text-red-600" />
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
      <div className="w-16 h-16 rounded-full bg-ayurveda-100 flex items-center justify-center mx-auto mb-4">
        <Leaf className="w-8 h-8 text-ayurveda-600" />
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