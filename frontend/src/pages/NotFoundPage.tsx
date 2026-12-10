'use client';

import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Compass, ArrowLeft } from 'lucide-react';

export function NotFoundPage() {
  return (
    <div className="min-h-screen bg-sage-50 flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center max-w-md"
      >
        <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center mx-auto mb-6">
          <Compass className="w-8 h-8 text-white" />
        </div>
        <p className="text-sm font-semibold text-ayurveda-600 dark:text-ayurveda-400 tracking-wide uppercase mb-2">404</p>
        <h1 className="font-display text-3xl font-bold text-sage-900 mb-3">Page not found</h1>
        <p className="text-sage-600 mb-8">
          The page you're looking for doesn't exist or may have been moved.
        </p>
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <Link
            to="/"
            className="inline-flex items-center justify-center gap-2 px-7 py-4 rounded-xl font-semibold bg-ayurveda-600 text-white hover:bg-ayurveda-700 transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
            Back to Home
          </Link>
          <Link
            to="/dashboard"
            className="inline-flex items-center justify-center gap-2 px-7 py-4 rounded-xl font-semibold bg-card text-sage-700 border border-sage-300 hover:bg-sage-50 transition-colors"
          >
            Go to Dashboard
          </Link>
        </div>
      </motion.div>
    </div>
  );
}
