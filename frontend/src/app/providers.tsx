'use client';

import { ReactNode, useState, useEffect, createContext, useContext } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import { Toaster } from 'react-hot-toast';
import { ThemeProvider } from 'next-themes';
import { loadDisplayPreferences } from '../lib/displayPrefs';

export interface AuthUser {
  id: number;
  email: string;
  name: string;
  role: string;
  email_verified: boolean;
  avatar?: string;
}

interface AuthContextType {
  user: AuthUser | null;
  isLoading: boolean;
  login: (email: string, password: string, rememberMe?: boolean) => Promise<void>;
  register: (data: RegisterData) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

interface RegisterData {
  email: string;
  password: string;
  password_confirm: string;
  name: string;
  consent_terms: boolean;
  consent_privacy: boolean;
  consent_medical: boolean;
  consent_data_processing: boolean;
  language: string;
}

const AuthContext = createContext<AuthContextType | null>(null);

/**
 * Reads a response body as JSON without ever throwing.
 * Empty bodies (e.g. a 404 from a missing proxy) and non-JSON bodies
 * resolve to null so callers can surface a readable, status-based error
 * instead of "Failed to execute 'json' on 'Response'".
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

/** Builds a human-readable error from an API response, preferring the backend's own message. */
function apiErrorMessage(response: Response, data: any, fallback: string): string {
  if (data && typeof data.message === 'string' && data.message) return data.message;
  if (data && typeof data.error === 'string' && data.error) return data.error;
  if (response.status === 404) {
    return `${fallback}: API endpoint not found (HTTP 404) — is the backend running on port 5000?`;
  }
  if (!data) {
    return `${fallback}: the server returned an empty or invalid response (HTTP ${response.status})`;
  }
  return `${fallback} (HTTP ${response.status})`;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        setIsLoading(false);
        return;
      }

      const response = await fetch('/api/users/me', {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (response.ok) {
        const data = await readJson(response);
        if (data && data.user) {
          setUser(data.user);
        } else {
          // 2xx but no usable payload — never treat this as a valid session.
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
        }
      } else {
        await readJson(response);
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
      }
    } catch {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
    } finally {
      setIsLoading(false);
    }
  };

  const login = async (email: string, password: string, rememberMe = false) => {
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, remember_me: rememberMe }),
    });

    const data = await readJson(response);
    if (!response.ok) {
      throw new Error(apiErrorMessage(response, data, 'Login failed'));
    }
    if (!data || !data.tokens || !data.tokens.access_token) {
      throw new Error(`Login failed: the server returned an unexpected response (HTTP ${response.status})`);
    }

    localStorage.setItem('access_token', data.tokens.access_token);
    localStorage.setItem('refresh_token', data.tokens.refresh_token);
    setUser(data.user);
  };

  const register = async (data: RegisterData) => {
    const response = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });

    // readJson never throws: an empty/non-JSON body yields null instead of
    // "Failed to execute 'json' on 'Response': Unexpected end of JSON input".
    const result = await readJson(response);
    if (!response.ok) {
      // Surface the backend's actual message (e.g. "Email already registered").
      throw new Error(apiErrorMessage(response, result, 'Registration failed'));
    }
    if (!result || !result.tokens || !result.tokens.access_token) {
      // 2xx but not the JSON we expect — never treat a parse failure as success.
      throw new Error(
        `Registration failed: the server returned an unexpected response (HTTP ${response.status}). Please try again.`
      );
    }

    localStorage.setItem('access_token', result.tokens.access_token);
    localStorage.setItem('refresh_token', result.tokens.refresh_token);
    setUser(result.user);
  };

  const logout = async () => {
    const token = localStorage.getItem('access_token');
    const refreshToken = localStorage.getItem('refresh_token');

    try {
      const res = await fetch('/api/auth/logout', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      // Consume the body so the request is fully drained (no ERR_ABORTED).
      await res.json().catch(() => null);
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setUser(null);
    }
  };

  const refreshUser = async () => {
    await checkAuth();
  };

  return (
    <AuthContext.Provider value={{ user, isLoading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}

// Query Client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

/**
 * Applies the saved display preferences (compact layout, motion on/off) to
 * <html> as soon as the app boots, and refreshes them from the account.
 * Kept out of AuthProvider so an anonymous visitor still gets the cached copy.
 */
function DisplayPrefsLoader() {
  useEffect(() => {
    void loadDisplayPreferences();
  }, []);
  return null;
}

export function Providers({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem>
          <DisplayPrefsLoader />
          {children}
          <Toaster
            position="top-right"
            toastOptions={{
              duration: 4000,
              style: {
                // Theme tokens so the toaster follows light/dark like every
                // other surface instead of staying charcoal in both themes.
                background: 'rgb(var(--c-card))',
                color: 'rgb(var(--c-sage-900))',
                border: '1px solid rgb(var(--c-sage-200))',
                boxShadow: '0 10px 20px -8px rgb(20 21 15 / 0.25)',
                borderRadius: '0.75rem',
                padding: '1rem',
              },
              success: {
                iconTheme: {
                  primary: '#16a34a',
                  secondary: '#fefcf8',
                },
              },
              error: {
                iconTheme: {
                  primary: '#dc2626',
                  secondary: '#fefcf8',
                },
              },
            }}
          />
        </ThemeProvider>
      </AuthProvider>
      <ReactQueryDevtools initialIsOpen={false} />
    </QueryClientProvider>
  );
}