'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  Bell, Moon, Sun, Globe, Shield, Lock, Palette, BarChart2,
  AlertCircle, Mail, Bell as BellIcon, User, CreditCard, Monitor
} from 'lucide-react';
import { clsx } from 'clsx';
import { useTheme } from 'next-themes';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Badge } from '../components/ui/Badge';
import { toast } from 'react-hot-toast';
import { applyDisplayPrefs } from '../lib/displayPrefs';


// ---- Shared preferences store (GET/PATCH /api/users/me/preferences) ----
type ServerPreferences = Record<string, any>;

let prefsCache: ServerPreferences | null = null;
let prefsRequest: Promise<void> | null = null;
let prefsLoaded = false;
const pendingTouched = new Set<string>();

// The API nests preference fields (notifications.email, privacy.*, ...);
// flatten to the flat keys the controls below use.
function flattenPreferences(p: any): ServerPreferences {
  if (!p) return {};
  const n = p.notifications || {};
  const t = n.types || {};
  const q = n.quiet_hours || {};
  const priv = p.privacy || {};
  const ai = p.ai || {};
  return {
    language: p.language,
    timezone: p.timezone,
    date_format: p.date_format,
    time_format: p.time_format,
    theme: p.theme,
    compact_mode: p.compact_mode,
    animations_enabled: p.animations_enabled,
    reduced_motion: p.reduced_motion,
    email_notifications: n.email,
    push_notifications: n.push,
    sms_notifications: n.sms,
    notification_frequency: n.frequency,
    notify_assessment_reminders: t.assessment_reminders,
    notify_daily_log_reminders: t.daily_log_reminders,
    notify_medication_reminders: t.medication_reminders,
    notify_appointment_reminders: t.appointment_reminders,
    notify_progress_reports: t.progress_reports,
    notify_new_recommendations: t.new_recommendations,
    notify_safety_alerts: t.safety_alerts,
    notify_community_updates: t.community_updates,
    quiet_hours_start: q.start,
    quiet_hours_end: q.end,
    data_sharing_consent: priv.data_sharing,
    analytics_consent: priv.analytics,
    marketing_consent: priv.marketing,
    profile_visibility: priv.profile_visibility,
    ai_personality: ai.personality,
    ai_detail_level: ai.detail_level,
    ai_language_style: ai.language_style,
    // wellness.goals / wellness.focus_areas and `custom` are the shapes the
    // API actually returns (verified against GET /api/users/me/preferences).
    wellness_goals: p.wellness?.goals ?? p.wellness_goals ?? null,
    focus_areas: p.wellness?.focus_areas ?? p.focus_areas ?? null,
    custom_settings: p.custom ?? p.custom_settings ?? null,
  };
}

function fetchPreferences(): Promise<void> {
  if (prefsLoaded) return Promise.resolve();
  if (!prefsRequest) {
    prefsRequest = (async () => {
      try {
        const token = localStorage.getItem('access_token');
        const res = await fetch('/api/users/me/preferences', {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) {
          const data = await res.json();
          prefsCache = data.preferences ? flattenPreferences(data.preferences) : null;
          prefsLoaded = true;
          if (prefsCache) applyDisplayPrefs(prefsCache);
        }
      } catch (error) {
        console.error('Failed to load preferences:', error);
        prefsRequest = null; // allow a retry on the next mount
      }
    })();
  }
  return prefsRequest;
}

function savePreferences(patch: ServerPreferences): Promise<void> {
  return (async () => {
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me/preferences', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(patch),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        console.error('Failed to save preferences:', data.message || res.status);
        return;
      }
      const data = await res.json().catch(() => null);
      if (data?.preferences) prefsCache = { ...prefsCache, ...flattenPreferences(data.preferences) };
      // Reflect display flags on <html> straight away - they must not wait
      // for the next full preferences fetch.
      applyDisplayPrefs(patch);
      toast.success('Preference saved', { id: 'prefs-saved' });
    } catch (error) {
      console.error('Failed to save preferences:', error);
    }
  })();
}

// Hydrates one preference from the server on mount and PATCHes it on change.
function usePref<T>(key: string, initial: T): [T, (value: T) => void] {
  const [value, setValue] = useState<T>(initial);

  useEffect(() => {
    let alive = true;
    fetchPreferences().then(() => {
      const serverValue = prefsCache ? prefsCache[key] : undefined;
      if (alive && serverValue != null && !pendingTouched.has(key)) {
        setValue(serverValue as T);
      }
    });
    return () => {
      alive = false;
    };
  }, [key]);

  const update = (next: T) => {
    pendingTouched.add(key);
    if (prefsCache) prefsCache = { ...prefsCache, [key]: next };
    setValue(next);
    // Quiet-hour time inputs can transiently hold a partial value like "22:" —
    // the server would reject it, so only persist complete HH:MM values.
    if (key.startsWith('quiet_hours') && !/^([01]?\d|2[0-3]):[0-5]\d$/.test(String(next))) {
      return;
    }
    savePreferences({ [key]: next }).then(() => pendingTouched.delete(key));
  };

  return [value, update];
}

// Every GET endpoint that returns data owned by the signed-in account. The
// export below pulls them all in one pass so "Download My Data" is a real
// feature rather than a toast telling you it isn't one.
const EXPORT_SOURCES: Array<[key: string, url: string]> = [
  ['profile', '/api/users/me'],
  ['health_profile', '/api/users/me/health-profile'],
  ['conditions', '/api/users/me/conditions'],
  ['allergies', '/api/users/me/allergies'],
  ['medications', '/api/users/me/medications'],
  ['preferences', '/api/users/me/preferences'],
  ['consents', '/api/users/me/consents'],
  ['assessments', '/api/assessment/history'],
  ['symptom_assessments', '/api/symptom-assessments'],
  ['recommendations', '/api/recommendations'],
  ['conversations', '/api/ai/conversations'],
  ['daily_logs', '/api/tracking/daily-log'],
  ['tracked_symptoms', '/api/tracking/symptoms'],
  ['adherence', '/api/tracking/adherence'],
];

/** Fetch every user-scoped resource and save it as one pretty-printed JSON file. */
async function exportUserData(): Promise<void> {
  const token = localStorage.getItem('access_token');
  const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};

  const payload: Record<string, unknown> = {
    product: 'AyuCare AI',
    exported_at: new Date().toISOString(),
    note: 'All data this account can read through the AyuCare API. Fields that failed to load are marked with an "error" key.',
  };

  await Promise.all(
    EXPORT_SOURCES.map(async ([key, url]) => {
      try {
        const res = await fetch(url, { headers });
        payload[key] = res.ok
          ? await res.json()
          : { error: `HTTP ${res.status}` };
      } catch {
        payload[key] = { error: 'request failed' };
      }
    }),
  );

  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: 'application/json',
  });
  const href = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = href;
  anchor.download = `ayucare-data-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(href);
}

export function SettingsPage() {
  const [activeSection, setActiveSection] = useState<'notifications' | 'appearance' | 'privacy' | 'account'>('notifications');

  // Only sections backed by real API routes are listed. There is no billing
  // or sessions API in this build, so those screens (which were pure
  // placeholders) are not offered as navigation targets.
  const sections = [
    { id: 'notifications', label: 'Notifications', icon: Bell, description: 'Manage how and when you receive notifications' },
    { id: 'appearance', label: 'Appearance', icon: Palette, description: 'Customize theme, language, and display settings' },
    { id: 'privacy', label: 'Privacy & Data', icon: Shield, description: 'Control your data sharing and privacy preferences' },
    { id: 'account', label: 'Account', icon: User, description: 'Manage your account settings and profile' },
  ] as const;

  return (
    <div className="min-h-screen bg-sage-50">
      <div className="container-main max-w-5xl mx-auto px-4 py-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-3xl font-bold text-sage-900">Settings</h1>
          <p className="text-sage-600 mt-1">Manage your account preferences and preferences</p>
        </motion.div>

        <div className="grid lg:grid-cols-4 gap-6">
          {/* Sidebar Navigation */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            className="lg:col-span-1"
          >
            <Card variant="elevated" padding="md" className="sticky top-24">
              <nav className="space-y-1" aria-label="Settings navigation">
                {sections.map((section) => (
                  <button
                    key={section.id}
                    onClick={() => setActiveSection(section.id)}
                    className={clsx(
                      'w-full text-left p-3 rounded-xl transition-all text-sm font-medium',
                      activeSection === section.id
                        ? 'bg-ayurveda-500 text-white shadow-sm'
                        : 'text-sage-600 hover:bg-sage-50 hover:text-sage-900'
                    )}
                  >
                    <section.icon className="w-5 h-5 mr-3" />
                    {section.label}
                  </button>
                ))}
              </nav>
            </Card>
          </motion.div>

          {/* Content Area */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="lg:col-span-3 space-y-6"
          >
            {activeSection === 'notifications' && (
              <NotificationsSettings />
            )}
            {activeSection === 'appearance' && (
              <AppearanceSettings />
            )}
            {activeSection === 'privacy' && (
              <PrivacySettings />
            )}
            {activeSection === 'account' && (
              <AccountSettings />
            )}
          </motion.div>
        </div>
      </div>
    </div>
  );
}

// Notifications Settings
function NotificationsSettings() {
  const [emailNotifications, setEmailNotifications] = usePref('email_notifications', true);
  const [pushNotifications, setPushNotifications] = usePref('push_notifications', true);
  const [smsNotifications, setSmsNotifications] = usePref('sms_notifications', false);
  const [frequency, setFrequency] = usePref('notification_frequency', 'daily');
  const [assessmentReminders, setAssessmentReminders] = usePref('notify_assessment_reminders', true);
  const [dailyLogReminders, setDailyLogReminders] = usePref('notify_daily_log_reminders', true);
  const [medicationReminders, setMedicationReminders] = usePref('notify_medication_reminders', true);
  const [progressReports, setProgressReports] = usePref('notify_progress_reports', true);
  const [newRecommendations, setNewRecommendations] = usePref('notify_new_recommendations', true);
  const [safetyAlerts] = usePref('notify_safety_alerts', true);
  const [quietHoursStart, setQuietHoursStart] = usePref('quiet_hours_start', '22:00');
  const [quietHoursEnd, setQuietHoursEnd] = usePref('quiet_hours_end', '07:00');

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-sage-900">Notifications</h2>
        <p className="text-sage-600 mt-1">Manage how you receive updates and reminders</p>
      </div>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <Mail className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Delivery Methods
        </h3>
        <div className="space-y-4">
          <NotificationToggle
            label="Email Notifications"
            description="Receive notifications via email"
            checked={emailNotifications}
            onChange={setEmailNotifications}
          />
          <NotificationToggle
            label="Push Notifications"
            description="Receive push notifications on your devices"
            checked={pushNotifications}
            onChange={setPushNotifications}
          />
          <NotificationToggle
            label="SMS Notifications"
            description="Receive important alerts via SMS"
            checked={smsNotifications}
            onChange={setSmsNotifications}
          />
        </div>
      </Card>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <BellIcon className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Notification Types
        </h3>
        <div className="space-y-4">
          <NotificationToggle
            label="Assessment Reminders"
            description="Reminders to complete health assessments"
            checked={assessmentReminders}
            onChange={setAssessmentReminders}
          />
          <NotificationToggle
            label="Daily Log Reminders"
            description="Reminders to log your daily wellness data"
            checked={dailyLogReminders}
            onChange={setDailyLogReminders}
          />
          <NotificationToggle
            label="Medication Reminders"
            description="Reminders for medications and supplements"
            checked={medicationReminders}
            onChange={setMedicationReminders}
          />
          <NotificationToggle
            label="Progress Reports"
            description="Weekly and monthly wellness summaries"
            checked={progressReports}
            onChange={setProgressReports}
          />
          <NotificationToggle
            label="New Recommendations"
            description="Alerts when new personalized recommendations are available"
            checked={newRecommendations}
            onChange={setNewRecommendations}
          />
          <NotificationToggle
            label="Safety Alerts"
            description="Emergency red-flag and safety notifications. Always delivered — this one stays on."
            checked={safetyAlerts}
            onChange={() => {}}
            disabled
          />
        </div>
      </Card>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <Bell className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Frequency & Timing
        </h3>
        <div className="space-y-4">
          <div>
            <label className="label">Notification Frequency</label>
            <Select value={frequency} onChange={(e) => setFrequency(e.target.value)}>
              <option value="real_time">Real-time</option>
              <option value="hourly">Hourly digest</option>
              <option value="daily">Daily digest</option>
              <option value="weekly">Weekly digest</option>
            </Select>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="label">Quiet Hours Start</label>
              <Input type="time" value={quietHoursStart} onChange={(e) => setQuietHoursStart(e.target.value)} />
            </div>
            <div className="space-y-2">
              <label className="label">Quiet Hours End</label>
              <Input type="time" value={quietHoursEnd} onChange={(e) => setQuietHoursEnd(e.target.value)} />
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}

// Appearance Settings
function AppearanceSettings() {
  // next-themes owns the live theme (it toggles the `dark` class on <html>,
  // persists it in localStorage and honours the OS preference for "system").
  // The same choice is also PATCHed to the account so it follows the user to
  // another device — but the server copy is never what drives the UI, which
  // is why these buttons used to look inert.
  const [savedTheme, setSavedTheme] = usePref('theme', 'system');
  const { theme: activeTheme, setTheme: applyTheme } = useTheme();
  const [themeMounted, setThemeMounted] = useState(false);
  useEffect(() => setThemeMounted(true), []);
  const theme = themeMounted ? activeTheme ?? 'system' : savedTheme;

  const chooseTheme = (next: string) => {
    applyTheme(next);
    setSavedTheme(next);
  };

  const [language, setLanguage] = usePref('language', 'en');
  const [timezone, setTimezone] = usePref('timezone', 'UTC');
  const [compactMode, setCompactMode] = usePref('compact_mode', false);
  const [animationsEnabled, setAnimationsEnabled] = usePref('animations_enabled', true);
  const [reducedMotion, setReducedMotion] = usePref('reduced_motion', false);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-sage-900">Appearance</h2>
        <p className="text-sage-600 mt-1">Customize how AyuCare looks and feels</p>
      </div>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <Palette className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Theme
        </h3>
        <div className="space-y-4">
          <div>
            <label className="label">Color Theme</label>
            <div className="grid grid-cols-3 gap-3 mt-2">
              {['light', 'dark', 'system'].map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => chooseTheme(t)}
                  aria-pressed={theme === t}
                  className={`p-4 rounded-xl border-2 text-center transition-all ${
                    theme === t
                      ? 'bg-ayurveda-50 dark:bg-ayurveda-950 border-ayurveda-500'
                      : 'border-sage-200 hover:border-ayurveda-300 dark:hover:border-ayurveda-700'
                  }`}
                >
                  <div className={`w-12 h-12 rounded-xl mx-auto mb-2 flex items-center justify-center ${
                    t === 'light' ? 'bg-sage-100 dark:bg-sage-900' :
                    t === 'dark' ? 'bg-sage-800 dark:bg-sage-50' :
                    'bg-gradient-to-br from-sage-100 to-sage-800 dark:from-sage-900 dark:to-sage-50'
                  }`}>
                    {t === 'light' && <Sun className="w-6 h-6 text-amber-600 dark:text-amber-900" />}
                    {t === 'dark' && <Moon className="w-6 h-6 text-sage-300 dark:text-sage-400" />}
                    {t === 'system' && <Monitor className="w-6 h-6 text-ayurveda-600 dark:text-ayurveda-400" />}
                  </div>
                  <p className="font-medium capitalize">{t}</p>
                </button>
              ))}
            </div>
            <p className="text-sm text-sage-500 mt-3">
              Your choice is saved on this device and to your account. “System”
              follows your operating system’s light/dark setting.
            </p>
          </div>
        </div>
      </Card>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <Globe className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Language & Region
        </h3>
        <div className="grid sm:grid-cols-2 gap-4">
          <Select
            label="Language"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}>
            <option value="en">English</option>
            <option value="hi">Hindi (हिन्दी)</option>
            <option value="mr">Marathi (मराठी)</option>
          </Select>
          <Select
            label="Timezone"
            value={timezone}
            onChange={(e) => setTimezone(e.target.value)}>
            <option value="UTC">UTC (GMT+0)</option>
            <option value="America/New_York">Eastern Time (ET)</option>
            <option value="America/Chicago">Central Time (CT)</option>
            <option value="America/Los_Angeles">Pacific Time (PT)</option>
            <option value="Europe/London">London (GMT/BST)</option>
            <option value="Asia/Kolkata">Mumbai (IST)</option>
            <option value="Asia/Tokyo">Tokyo (JST)</option>
          </Select>
        </div>
      </Card>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <BarChart2 className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Display Options
        </h3>
        <div className="space-y-4">
          <PreferenceToggle
            label="Compact Mode"
            description="Use more compact spacing throughout the app"
            checked={compactMode}
            onChange={setCompactMode}
          />
          <PreferenceToggle
            label="Animations"
            description="Enable smooth transitions and micro-animations"
            checked={animationsEnabled}
            onChange={setAnimationsEnabled}
          />
          <PreferenceToggle
            label="Reduced Motion"
            description="Minimize animations for accessibility (respects system preference)"
            checked={reducedMotion}
            onChange={setReducedMotion}
          />
        </div>
      </Card>
    </div>
  );
}

// Privacy Settings
function PrivacySettings() {
  const [isExporting, setIsExporting] = useState(false);
  const [dataSharing, setDataSharing] = usePref('data_sharing_consent', false);
  const [analytics, setAnalytics] = usePref('analytics_consent', true);
  const [marketing, setMarketing] = usePref('marketing_consent', false);
  const [profileVisibility, setProfileVisibility] = usePref('profile_visibility', 'private');
  const [aiTraining, setAiTraining] = useState(false);

  // ai_training lives inside custom_settings (a JSON dict on the server).
  useEffect(() => {
    let alive = true;
    fetchPreferences().then(() => {
      const v = prefsCache?.custom_settings?.ai_training;
      if (alive && typeof v === 'boolean') setAiTraining(v);
    });
    return () => {
      alive = false;
    };
  }, []);

  const updateAiTraining = (next: boolean) => {
    setAiTraining(next);
    const custom = { ...(prefsCache?.custom_settings || {}), ai_training: next };
    if (prefsCache) prefsCache = { ...prefsCache, custom_settings: custom };
    savePreferences({ custom_settings: custom });
  };

  const handleExport = async () => {
    setIsExporting(true);
    try {
      await exportUserData();
      toast.success('Your data file has been downloaded');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Export failed');
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-sage-900">Privacy & Data</h2>
        <p className="text-sage-600 mt-1">Control how your data is used and shared</p>
      </div>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <Shield className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Data Sharing
        </h3>
        <div className="space-y-4">
          <PreferenceToggle
            label="Anonymous Analytics"
            description="Help us improve AyuCare with anonymous usage data"
            checked={analytics}
            onChange={setAnalytics}
          />
          <PreferenceToggle
            label="Product Improvement"
            description="Allow your anonymized data to improve recommendations for everyone"
            checked={dataSharing}
            onChange={setDataSharing}
          />
          <PreferenceToggle
            label="AI Training Data"
            description="Allow your anonymized conversations to improve our AI models"
            checked={aiTraining}
            onChange={updateAiTraining}
          />
          <PreferenceToggle
            label="Marketing Communications"
            description="Receive emails about new features, tips, and offers"
            checked={marketing}
            onChange={setMarketing}
          />
        </div>
      </Card>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <User className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Profile Visibility
        </h3>
        <div className="space-y-3">
          <label className="label">Who can see your profile?</label>
          <div className="space-y-2">
            {['private', 'practitioners', 'public'].map((option) => (
              <label key={option} className="flex items-center gap-3 p-3 rounded-xl border border-sage-200 cursor-pointer hover:bg-sage-50">
                <input
                  type="radio"
                  name="profileVisibility"
                  value={option}
                  checked={profileVisibility === option}
                  onChange={(e) => setProfileVisibility(e.target.value)}
                  className="w-4 h-4 text-ayurveda-600 dark:text-ayurveda-400"
                />
                <div>
                  <p className="font-medium text-sage-900 capitalize">{option}</p>
                  <p className="text-sm text-sage-500">
                    {option === 'private' && 'Only you can see your profile'}
                    {option === 'practitioners' && 'Visible to verified practitioners you consult'}
                    {option === 'public' && 'Visible to anyone on AyuCare'}
                  </p>
                </div>
              </label>
            ))}
          </div>
        </div>
      </Card>

      <Card variant="elevated" padding="lg" className="border-amber-200 bg-amber-50 dark:bg-amber-950 dark:border-amber-900">
        <h3 className="font-semibold text-amber-800 dark:text-amber-200 mb-4 flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          Data Management
        </h3>
        <div className="space-y-3">
          <p className="text-amber-700 dark:text-amber-200">
            Download a copy of everything this account stores, or ask us to
            delete it.
          </p>
          <div className="flex flex-wrap gap-3">
            <Button
              variant="secondary"
              disabled={isExporting}
              onClick={handleExport}
            >
              {isExporting ? 'Preparing export…' : 'Download My Data'}
            </Button>
            <a
              href="mailto:ash.pimpalshende@gmail.com?subject=AyuCare%20data%20deletion%20request&body=Please%20delete%20my%20AyuCare%20account%20and%20all%20associated%20data.%0A%0AAccount%20email%3A%20"
              className="inline-flex items-center justify-center px-4 py-2 rounded-xl font-medium border border-sage-300 dark:border-sage-600 text-sage-700 dark:text-sage-300 hover:bg-sage-100 dark:hover:bg-sage-800 focus-visible:ring-2 focus-visible:ring-ayurveda-500 focus-visible:ring-offset-2 focus-visible:ring-offset-card transition-colors"
            >
              Request Data Deletion
            </a>
          </div>
        </div>
      </Card>
    </div>
  );
}

// Account Settings
function AccountSettings() {
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword.length < 8) {
      toast.error('New password must be at least 8 characters');
      return;
    }
    if (newPassword !== confirmPassword) {
      toast.error('New passwords do not match');
      return;
    }
    setIsSaving(true);
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
          new_password_confirm: confirmPassword,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        toast.error(data.message || 'Failed to update password');
        return;
      }
      toast.success('Password updated successfully');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (error) {
      console.error('Failed to update password:', error);
      toast.error('Failed to update password');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-sage-900">Account Settings</h2>
        <p className="text-sage-600 mt-1">Manage your account and security settings</p>
      </div>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <Lock className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Change Password
        </h3>
        <form onSubmit={handleChangePassword} className="space-y-4 max-w-md">
          <Input
            label="Current Password"
            type="password"
            placeholder="Enter current password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
          />
          <Input
            label="New Password"
            type="password"
            placeholder="New password (min 8 characters)"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
          />
          <Input
            label="Confirm New Password"
            type="password"
            placeholder="Confirm new password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
          />
          <Button type="submit" variant="primary" disabled={isSaving}>
            {isSaving ? 'Updating…' : 'Update Password'}
          </Button>
        </form>
      </Card>

      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <CreditCard className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Plan
        </h3>
        <div className="p-4 bg-ayurveda-50 dark:bg-ayurveda-950 rounded-xl border border-ayurveda-200 dark:border-ayurveda-900">
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="font-medium text-sage-900">AyuCare is free</p>
              <p className="text-sm text-sage-500">
                There are no paid plans, payments or invoices in this version of
                the product, so no billing screen is shown.
              </p>
            </div>
            <Badge variant="success">Free</Badge>
          </div>
        </div>
      </Card>

      <Card variant="outlined" padding="lg" className="border-red-200 bg-red-50 dark:bg-red-950 dark:border-red-900">
        <h3 className="font-semibold text-red-800 dark:text-red-200 mb-4 flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          Danger Zone
        </h3>
        <p className="text-red-700 dark:text-red-200 mb-4">
          There is no self-serve account deletion endpoint in this version, so
          there is no button here pretending otherwise. Email us and we will
          delete the account and every record attached to it.
        </p>
        <a
          href="mailto:ash.pimpalshende@gmail.com?subject=AyuCare%20account%20deletion%20request&body=Please%20delete%20my%20AyuCare%20account%20and%20all%20associated%20data.%0A%0AAccount%20email%3A%20"
          className="inline-flex items-center justify-center px-4 py-2 rounded-xl font-medium bg-red-600 text-white hover:bg-red-700 focus-visible:ring-2 focus-visible:ring-red-500 focus-visible:ring-offset-2 focus-visible:ring-offset-card transition-colors"
        >
          Request deletion by email
        </a>
      </Card>
    </div>
  );
}

// Helper Components
function NotificationToggle({ label, description, checked, onChange, disabled }: any) {
  return (
    <label className="flex items-start gap-4 p-4 bg-sage-50 rounded-xl cursor-pointer">
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        disabled={disabled}
        className="w-5 h-5 mt-0.5 rounded border-sage-300 text-ayurveda-600 dark:text-ayurveda-400 focus:ring-ayurveda-500"
      />
      <div className="flex-1">
        <p className="font-medium text-sage-900">{label}</p>
        <p className="text-sm text-sage-500 mt-0.5">{description}</p>
      </div>
    </label>
  );
}

function PreferenceToggle({ label, description, checked, onChange }: any) {
  return (
    <label className="flex items-center justify-between p-4 bg-sage-50 rounded-xl cursor-pointer">
      <div className="flex-1">
        <p className="font-medium text-sage-900">{label}</p>
        <p className="text-sm text-sage-500">{description}</p>
      </div>
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="w-5 h-5 rounded border-sage-300 text-ayurveda-600 dark:text-ayurveda-400 focus:ring-ayurveda-500"
      />
    </label>
  );
}
