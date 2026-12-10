import { Component, ReactNode, ErrorInfo } from 'react';
import { useRouteError, isRouteErrorResponse, useNavigate, Link } from 'react-router-dom';
import { AlertTriangle, RefreshCw, Home, MessageSquare } from 'lucide-react';
import { Button } from '../ui/Button';

interface ErrorBoundaryProps {
  children: ReactNode;
  /** Called when the user asks to retry; use it to reset app state if needed. */
  onReset?: () => void;
}

interface ErrorBoundaryState {
  error: Error | null;
}

/** Friendly recovery panel shared by the in-page boundary and the route error element. */
function FriendlyError({
  title,
  detail,
  onRetry,
  showHome = true,
}: {
  title: string;
  detail?: string;
  onRetry?: () => void;
  showHome?: boolean;
}) {
  const navigate = useNavigate();

  return (
    <div
      role="alert"
      className="min-h-[60vh] flex items-center justify-center bg-sage-50 p-6"
    >
      <div className="max-w-md w-full bg-card border border-sage-200 rounded-2xl p-8 text-center shadow-sm">
        <div className="w-14 h-14 mx-auto rounded-2xl bg-amber-100 dark:bg-amber-900 flex items-center justify-center mb-4">
          <AlertTriangle className="w-7 h-7 text-amber-600 dark:text-amber-400" aria-hidden="true" />
        </div>
        <h1 className="font-display text-xl font-bold text-sage-900 mb-2">{title}</h1>
        <p className="text-sm text-sage-600 mb-1">
          Something went wrong while showing this chat. Your conversations are safe on the server.
        </p>
        {detail && (
          <p className="text-xs text-sage-400 mb-6 break-words" title={detail}>
            {detail}
          </p>
        )}
        <div className="flex flex-col gap-3 mt-6">
          {onRetry && (
            <Button variant="primary" size="md" fullWidth onClick={onRetry}>
              <RefreshCw className="w-4 h-4" aria-hidden="true" /> Try again
            </Button>
          )}
          <div className="flex gap-3">
            <Button
              variant="secondary"
              size="md"
              fullWidth
              onClick={() => navigate('/chat')}
            >
              <MessageSquare className="w-4 h-4" aria-hidden="true" /> Back to chat
            </Button>
            {showHome && (
              <Button
                variant="ghost"
                size="md"
                fullWidth
                onClick={() => navigate('/dashboard')}
              >
                <Home className="w-4 h-4" aria-hidden="true" /> Dashboard
              </Button>
            )}
          </div>
        </div>
        <p className="text-xs text-sage-400 mt-6">
          If this keeps happening,{' '}
          <Link to="/dashboard" className="text-ayurveda-600 dark:text-ayurveda-400 hover:underline">
            return to your dashboard
          </Link>{' '}
          and try again later.
        </p>
      </div>
    </div>
  );
}

/**
 * Catches render-time crashes inside its subtree (e.g. ChatPage) and shows a
 * friendly recovery panel instead of React's raw stack trace. Resetting the
 * boundary unmounts and remounts the subtree, clearing the bad state.
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught a render error:', error, errorInfo);
  }

  handleRetry = () => {
    this.setState({ error: null });
    this.props.onReset?.();
  };

  render() {
    if (this.state.error) {
      return (
        <FriendlyError
          title="The chat hit an unexpected error"
          detail={this.state.error.message}
          onRetry={this.handleRetry}
        />
      );
    }
    return this.props.children;
  }
}

/**
 * Route-level `errorElement` for the /chat route: catches errors that escape
 * the page-level boundary (layout, lazy loading, router errors) and renders
 * the same friendly recovery UI instead of "Unexpected Application Error".
 */
export function RouteErrorElement() {
  const error = useRouteError();

  const detail = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`
    : error instanceof Error
      ? error.message
      : typeof error === 'string'
        ? error
        : undefined;

  return (
    <FriendlyError
      title="Sorry, the chat couldn't be loaded"
      detail={detail}
      onRetry={() => window.location.reload()}
    />
  );
}
