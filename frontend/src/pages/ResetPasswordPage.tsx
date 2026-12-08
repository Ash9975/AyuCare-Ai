'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Link, useSearchParams } from 'react-router-dom';
import { Lock, Loader2, ArrowLeft, Leaf, CheckCircle, AlertCircle } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Card } from '../components/ui/Card';
import { toast } from 'react-hot-toast';

interface ResetPasswordFormData {
  password: string;
  password_confirm: string;
}

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const [isLoading, setIsLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<ResetPasswordFormData>({
    defaultValues: {
      password: '',
      password_confirm: '',
    },
  });

  const password = watch('password');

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
        <h1 className="font-display text-2xl font-bold text-sage-900">Invalid Reset Link</h1>
        <p className="text-sage-600 mt-1">This password reset link is invalid or has expired.</p>
        <Link to="/forgot-password">
          <Button variant="primary" className="mt-4 w-full">
            Request New Reset Link
          </Button>
        </Link>
      </motion.div>
    );
  }

  const onSubmit = async (data: ResetPasswordFormData) => {
    setIsLoading(true);
    try {
      // In production, call API with token and new password
      await new Promise(resolve => setTimeout(resolve, 1500));
      setIsSuccess(true);
      toast.success('Password has been reset successfully');
    } catch (error) {
      toast.error('Failed to reset password');
    } finally {
      setIsLoading(false);
    }
  };

  if (isSuccess) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full text-center"
      >
        <div className="w-20 h-20 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-4">
          <CheckCircle className="w-10 h-10 text-green-600" />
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
        <div className="w-16 h-16 rounded-full bg-ayurveda-100 flex items-center justify-center mx-auto mb-4">
          <Leaf className="w-8 h-8 text-ayurveda-600" />
        </div>
        <h1 className="font-display text-2xl font-bold text-sage-900">Reset Password</h1>
        <p className="text-sage-600 mt-1">Enter your new password below</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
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
            <div className={`flex items-center gap-1.5 ${password.length >= 8 ? 'text-green-600' : 'text-sage-400'}`}>
              <CheckCircle className="w-3 h-3" /> At least 8 characters
            </div>
            <div className={`flex items-center gap-1.5 ${/[A-Z]/.test(password) ? 'text-green-600' : 'text-sage-400'}`}>
              <CheckCircle className="w-3 h-3" /> One uppercase letter
            </div>
            <div className={`flex items-center gap-1.5 ${/[a-z]/.test(password) ? 'text-green-600' : 'text-sage-400'}`}>
              <CheckCircle className="w-3 h-3" /> One lowercase letter
            </div>
            <div className={`flex items-center gap-1.5 ${/[0-9]/.test(password) ? 'text-green-600' : 'text-sage-400'}`}>
              <CheckCircle className="w-3 h-3" /> One number
            </div>
          </div>
        </div>

        <div className="space-y-2">
          <label htmlFor="password_confirm" className="label">Confirm New Password</label>
          <Input
            {...register('password_confirm', {
              required: 'Please confirm your password',
            })}
            id="password_confirm"
            type="password"
            placeholder="••••••••"
            autoComplete="new-password"
            error={errors.password_confirm?.message}
          />
        </div>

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
          <Link to="/login" className="font-medium text-ayurveda-600 hover:text-ayurveda-700">
            Sign in
          </Link>
        </p>
      </div>
    </motion.div>
  );
}