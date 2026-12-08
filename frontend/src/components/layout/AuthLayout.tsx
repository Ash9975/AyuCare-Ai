'use client';

import { ReactNode } from 'react';
import { useAuth } from '../../app/providers';
import { Avatar } from '../ui/Avatar';

export function AuthLayout({ children }: { children: ReactNode }) {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-sage-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-lg p-8 flex flex-col items-center">
        <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 flex items-center justify-center mb-6">
          <Avatar
            size="lg"
            fallback={user?.name?.charAt(0).toUpperCase() || 'U'}
            src={user?.avatar}
          />
        </div>

        <h2 className="text-2xl font-bold text-sage-900 mb-4">AyuCare AI</h2>
        <p className="text-sage-600 mb-8">Your Ayurvedic Wellness Companion</p>

        <div className="w-full">
          {children}
        </div>
      </div>
    </div>
  );
}