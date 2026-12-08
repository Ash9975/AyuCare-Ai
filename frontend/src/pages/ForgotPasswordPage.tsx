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

export function ForgotPasswordPage() {
  const [isLoading, setIsLoading] = useState(false);
  const [isSent, setIsSent] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotPasswordFormData>();

  const onSubmit = async (data: ForgotPasswordFormData) => {
    setIsLoading(true);
    try {
      // In production, call API
      await new Promise(resolve => setTimeout(resolve, 1500));
      setIsSent(true);
      toast.success('If the email exists, reset instructions have been sent');
    } catch (error) {
      toast.error('Failed to send reset email');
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
          <div className="w-20 h-20 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-4">
            <CheckCircle className="w-10 h-10 text-green-600" />
          </div>
          <h1 className="font-display text-2xl font-bold text-sage-900">Check Your Email</h1>
          <p className="text-sage-600 mt-1">We've sent password reset instructions to your email address</p>
        </div>

        <Card variant="outlined" padding="lg" className="bg-green-50 border-green-200">
          <div className="text-center">
            <Mail className="w-8 h-8 mx-auto mb-3 text-green-600" />
            <h3 className="font-semibold text-sage-900 mb-2">Instructions Sent</h3>
            <p className="text-sage-600 mb-4">
              If an account exists with that email, you'll receive a password reset link shortly.
              The link will expire in 1 hour for security.
            </p>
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
        <div className="w-16 h-16 rounded-full bg-ayurveda-100 flex items-center justify-center mx-auto mb-4">
          <Leaf className="w-8 h-8 text-ayurveda-600" />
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
          <Link to="/login" className="font-medium text-ayurveda-600 hover:text-ayurveda-700">
            Sign in
          </Link>
        </p>
      </div>
    </motion.div>
  );
}