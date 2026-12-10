'use client';

import { ReactNode, useEffect, useState } from 'react';
import { useTheme } from 'next-themes';
import { Moon, Sun } from 'lucide-react';
import { useAuth } from '../../app/providers';
import { Avatar } from '../ui/Avatar';

// Evaluated once so the footer year is stable for the whole session.
const CURRENT_YEAR = new Date().getFullYear();

/**
 * Theme switch for the signed-out screens. next-themes owns the `dark` class
 * on <html> and persists the choice; `resolvedTheme` is only read after mount
 * so the icon can never disagree with the class during the first paint.
 */
function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  const isDark = mounted && resolvedTheme === 'dark';

  return (
    <button
      type="button"
      className="fixed top-4 right-4 p-2 rounded-lg text-sage-500 hover:text-sage-700 hover:bg-sage-100 focus-visible:ring-2 focus-visible:ring-ayurveda-500 focus-visible:ring-offset-2 focus-visible:ring-offset-card"
      onClick={() => setTheme(isDark ? 'light' : 'dark')}
      aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
      title={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
    >
      {isDark ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
    </button>
  );
}

export function AuthLayout({ children }: { children: ReactNode }) {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-sage-50 flex flex-col items-center justify-center p-4">
      <ThemeToggle />
      <div className="w-full max-w-md bg-card rounded-2xl shadow-lg p-8 flex flex-col items-center">
        <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center mb-6">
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

      <p className="mt-6 text-center text-xs text-sage-500 px-4">
        © {CURRENT_YEAR} AyuCare. Not a substitute for professional medical advice.
      </p>
    </div>
  );
}
