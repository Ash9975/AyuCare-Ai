'use client';

import { ReactNode, useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { Menu, X, Home, Stethoscope, Brain, Leaf, User, Settings, LogOut, ChevronDown, Moon, Sun, BarChart2, HeartPulse, Sparkles, History } from 'lucide-react';
import { clsx } from 'clsx';
import { useTheme } from 'next-themes';
import { useAuth } from '../../app/providers';
import { Avatar } from '../ui/Avatar';
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator } from '../ui/DropdownMenu';

/**
 * Shared Sun/Moon button. next-themes persists the choice and falls back to
 * the OS preference while the theme is still "system".
 */
function ThemeToggle({ className }: { className?: string }) {
  const { resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  const isDark = mounted && resolvedTheme === 'dark';

  return (
    <button
      type="button"
      className={clsx(
        'p-2 text-sage-500 hover:text-sage-700 rounded-lg hover:bg-sage-100 focus-visible:ring-2 focus-visible:ring-ayurveda-500 focus-visible:ring-offset-2 focus-visible:ring-offset-card',
        className,
      )}
      onClick={() => setTheme(isDark ? 'light' : 'dark')}
      aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
      title={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
    >
      {isDark ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
    </button>
  );
}

// Symptom recognition is the product's core flow, so it leads the nav.
// Prakriti/Vikriti stays available but sits further down as a secondary
// wellness feature.
const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: Home },
  { name: 'Check Symptoms', href: '/symptoms', icon: Stethoscope },
  { name: 'Previous Assessments', href: '/symptoms/history', icon: History },
  { name: 'AI Assistant', href: '/chat', icon: Sparkles },
  { name: 'Daily Planner', href: '/daily-planner', icon: HeartPulse },
  { name: 'Progress', href: '/progress', icon: BarChart2 },
  { name: 'Prakriti & Vikriti', href: '/assessment', icon: Brain },
  { name: 'Recommendations', href: '/recommendations', icon: Leaf },
];

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="min-h-screen bg-sage-50">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed lg:left-0 top-0 z-50 h-full w-64 bg-sidebar border-r border-sage-200 transform transition-transform duration-300 ease-out',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
        aria-label="Main navigation"
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center justify-between h-16 px-4 border-b border-sage-100 dark:border-sage-200">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center">
                <Leaf className="w-5 h-5 text-white" />
              </div>
              <span className="font-display font-bold text-xl text-sage-900">AyuCare</span>
            </div>
            <button
              className="lg:hidden p-2 text-sage-500 hover:text-sage-700"
              onClick={() => setSidebarOpen(false)}
              aria-label="Close sidebar"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Main">
            {navigation.map((item) => {
              // '/symptoms' should not stay lit on '/symptoms/history' (or a
              // result page), otherwise two items look selected at once.
              const isActive = item.href === '/symptoms'
                ? location.pathname === '/symptoms'
                : location.pathname === item.href ||
                  (item.href !== '/dashboard' && location.pathname.startsWith(item.href));
              return (
                <NavLink
                  key={item.name}
                  to={item.href}
                  className={clsx(
                    'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200',
                    isActive
                      ? 'bg-ayurveda-50 dark:bg-ayurveda-950 text-ayurveda-700 dark:text-ayurveda-300'
                      : 'text-sage-600 hover:bg-sage-50 hover:text-sage-900'
                  )}
                  aria-current={isActive ? 'page' : undefined}
                >
                  <item.icon className={clsx('w-5 h-5 flex-shrink-0', isActive ? 'text-ayurveda-600 dark:text-ayurveda-400' : 'text-sage-400')} />
                  {item.name}
                </NavLink>
              );
            })}
          </nav>

          {/* Footer */}
          <div className="p-3 border-t border-sage-100 dark:border-sage-200">
            <NavLink
              to="/settings"
              className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-sage-600 hover:bg-sage-50 hover:text-sage-900 transition-all"
            >
              <Settings className="w-5 h-5 text-sage-400" />
              Settings
            </NavLink>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:ml-64 min-h-screen">
        {/* Top header */}
        <header className="sticky top-0 z-30 bg-card/80 backdrop-blur-sm border-b border-sage-100 dark:border-sage-200">
          <div className="flex items-center justify-between h-16 px-4 lg:px-6">
            {/* Mobile menu button */}
            <button
              className="lg:hidden p-2 text-sage-500 hover:text-sage-700 rounded-lg hover:bg-sage-100"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-6 h-6" />
            </button>

            {/* Page title */}
            <div className="flex-1 lg:hidden">
              <h1 className="font-display font-semibold text-sage-900">
                {getPageTitle(location.pathname)}
              </h1>
            </div>

            {/* Right side actions */}
            <div className="flex items-center gap-3">
              {/* Theme toggle — persisted by next-themes across reloads */}
              <ThemeToggle />

              {/* User menu */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button className="flex items-center gap-2 p-1 rounded-lg hover:bg-sage-100" aria-label="User menu">
                    <Avatar
                      src={user?.avatar}
                      alt={user?.name}
                      size="sm"
                      fallback={`${user?.name?.charAt(0).toUpperCase()}`}
                    />
                    <span className="hidden sm:block font-medium text-sage-700">{user?.name}</span>
                    <ChevronDown className="w-4 h-4 text-sage-400" />
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-48">
                  <div className="px-4 py-2 border-b border-sage-100 dark:border-sage-200">
                    <p className="font-medium text-sage-900">{user?.name}</p>
                    <p className="text-xs text-sage-500">{user?.email}</p>
                  </div>
                  <DropdownMenuItem asChild>
                    <NavLink to="/profile" className="flex items-center gap-2 w-full">
                      <User className="w-4 h-4" />
                      Profile
                    </NavLink>
                  </DropdownMenuItem>
                  <DropdownMenuItem asChild>
                    <NavLink to="/settings" className="flex items-center gap-2 w-full">
                      <Settings className="w-4 h-4" />
                      Settings
                    </NavLink>
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={() => logout()} className="text-red-600 dark:text-red-400 focus:text-red-600 dark:focus:text-red-400">
                    <LogOut className="w-4 h-4 mr-2" />
                    Sign out
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </header>

        {/* Main content area */}
        <main className="p-4 lg:p-6" id="main-content">
          <div className="max-w-7xl mx-auto">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}

function getPageTitle(pathname: string): string {
  const titles: Record<string, string> = {
    '/dashboard': 'Dashboard',
    '/symptoms': 'Check Symptoms',
    '/symptoms/history': 'Previous Assessments',
    '/chat': 'AI Assistant',
    '/assessment': 'Prakriti & Vikriti',
    '/results': 'My Results',
    '/recommendations': 'Recommendations',
    '/daily-planner': 'Daily Planner',
    '/progress': 'Progress',
    '/profile': 'Profile',
    '/settings': 'Settings',
  };

  for (const [path, title] of Object.entries(titles)) {
    if (pathname === path || (path !== '/dashboard' && pathname.startsWith(path))) {
      return title;
    }
  }
  return 'AyuCare';
}
