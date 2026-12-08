'use client';

import { createBrowserRouter, RouterProvider, Navigate } from 'react-router-dom';
import { useAuth, AuthUser } from './providers';
import { ReactNode, Suspense, lazy, useRef, useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { AuthLayout } from '../components/layout/AuthLayout';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorBoundary, RouteErrorElement } from '../components/common/ErrorBoundary';

// Lazy load pages for code splitting
const LandingPage = lazy(() => import('../pages/LandingPage').then(m => ({ default: m.LandingPage })));
const LoginPage = lazy(() => import('../pages/LoginPage').then(m => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('../pages/RegisterPage').then(m => ({ default: m.RegisterPage })));
const OnboardingFlow = lazy(() => import('../pages/OnboardingFlow').then(m => ({ default: m.OnboardingFlow })));
const DashboardPage = lazy(() => import('../pages/DashboardPage').then(m => ({ default: m.DashboardPage })));
const SymptomCheckPage = lazy(() => import('../pages/SymptomCheckPage').then(m => ({ default: m.SymptomCheckPage })));
const SymptomResultPage = lazy(() => import('../pages/SymptomResultPage').then(m => ({ default: m.SymptomResultPage })));
const SymptomHistoryPage = lazy(() => import('../pages/SymptomHistoryPage').then(m => ({ default: m.SymptomHistoryPage })));
const ProfilePage = lazy(() => import('../pages/ProfilePage').then(m => ({ default: m.ProfilePage })));
const ChatPage = lazy(() => import('../pages/ChatPage').then(m => ({ default: m.ChatPage })));
const AssessmentPage = lazy(() => import('../pages/AssessmentPage').then(m => ({ default: m.AssessmentPage })));
const ResultsPage = lazy(() => import('../pages/ResultsPage').then(m => ({ default: m.ResultsPage })));
const RecommendationsPage = lazy(() => import('../pages/RecommendationsPage').then(m => ({ default: m.RecommendationsPage })));
const DailyPlannerPage = lazy(() => import('../pages/DailyPlannerPage').then(m => ({ default: m.DailyPlannerPage })));
const ProgressPage = lazy(() => import('../pages/ProgressPage').then(m => ({ default: m.ProgressPage })));
const ForgotPasswordPage = lazy(() => import('../pages/ForgotPasswordPage').then(m => ({ default: m.ForgotPasswordPage })));
const ResetPasswordPage = lazy(() => import('../pages/ResetPasswordPage').then(m => ({ default: m.ResetPasswordPage })));
const VerifyEmailPage = lazy(() => import('../pages/VerifyEmailPage').then(m => ({ default: m.VerifyEmailPage })));
const SettingsPage = lazy(() => import('../pages/SettingsPage').then(m => ({ default: m.SettingsPage })));
const NotFoundPage = lazy(() => import('../pages/NotFoundPage').then(m => ({ default: m.NotFoundPage })));

// Protected route wrapper
function ProtectedRoute({ children }: { children: ReactNode }) {
  const { user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-sage-50">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

// Auth route wrapper (redirect if logged in)
function AuthRoute({ children }: { children: ReactNode }) {
  const { user, isLoading } = useAuth();
  // Only bounce users who were ALREADY authenticated when the initial auth
  // check finished. If the user authenticates while on this page (login or
  // register), the page itself decides where to go (e.g. register -> /onboarding),
  // so we must not race it with a blanket redirect to /dashboard.
  const initialUser = useRef<AuthUser | null | undefined>(undefined);

  useEffect(() => {
    if (!isLoading && initialUser.current === undefined) {
      initialUser.current = user;
    }
  }, [isLoading, user]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-sage-50">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (initialUser.current) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
}

// Public route wrapper
function PublicRoute({ children }: { children: ReactNode }) {
  return <>{children}</>;
}

export const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <PublicRoute>
        <Suspense fallback={<LoadingSpinner size="lg" />}>
          <LandingPage />
        </Suspense>
      </PublicRoute>
    ),
  },
  {
    path: '/login',
    element: (
      <AuthLayout>
        <AuthRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <LoginPage />
          </Suspense>
        </AuthRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/register',
    element: (
      <AuthLayout>
        <AuthRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <RegisterPage />
          </Suspense>
        </AuthRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/forgot-password',
    element: (
      <AuthLayout>
        <AuthRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <ForgotPasswordPage />
          </Suspense>
        </AuthRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/reset-password',
    element: (
      <AuthLayout>
        <AuthRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <ResetPasswordPage />
          </Suspense>
        </AuthRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/verify-email',
    element: (
      <AuthLayout>
        <AuthRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <VerifyEmailPage />
          </Suspense>
        </AuthRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/onboarding',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <OnboardingFlow />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '/dashboard',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <DashboardPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    // Core product flow: enter symptoms -> questions -> possible conditions
    path: '/symptoms',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <SymptomCheckPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    // Previous assessments + progress over time
    path: '/symptoms/history',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <SymptomHistoryPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    // One assessment's results: conditions, care guidance, AI explanation
    path: '/symptoms/:id',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <SymptomResultPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '/profile',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <ProfilePage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '/chat',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            {/* Page-level boundary: a chat crash shows a friendly recovery
                panel (and remounts a clean ChatPage on retry) instead of
                React's raw stack trace. */}
            <ErrorBoundary>
              <ChatPage />
            </ErrorBoundary>
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
    // Route-level backstop for errors that escape the page boundary
    // (layout, lazy loading, router-level failures).
    errorElement: <RouteErrorElement />,
  },
  {
    path: '/assessment',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <AssessmentPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '/results',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <ResultsPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    // View a specific past assessment from the history list
    path: '/results/:id',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <ResultsPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '/recommendations',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <RecommendationsPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '/daily-planner',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <DailyPlannerPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '/progress',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <ProgressPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '/settings',
    element: (
      <Layout>
        <ProtectedRoute>
          <Suspense fallback={<LoadingSpinner size="lg" />}>
            <SettingsPage />
          </Suspense>
        </ProtectedRoute>
      </Layout>
    ),
  },
  {
    path: '*',
    element: (
      <Suspense fallback={<LoadingSpinner size="lg" />}>
        <NotFoundPage />
      </Suspense>
    ),
  },
]);

export function AppRouter() {
  return <RouterProvider router={router} />;
}