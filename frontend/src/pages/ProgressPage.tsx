'use client';

import { useState, useEffect, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  TrendingUp, TrendingDown, Minus, Moon, Droplet, Dumbbell,
  Sparkles, Heart, Brain, Leaf, Calendar, Download, Filter,
  ChevronLeft, ChevronRight, BarChart2, LineChart, PieChart,
  AlertCircle, CheckCircle, Clock, Target
} from 'lucide-react';
import { clsx } from 'clsx';
import { format } from 'date-fns';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Progress } from '../components/ui/Progress';
import { Select } from '../components/ui/Select';

interface DailyLog {
  log_date: string;
  sleep_hours: number | null;
  sleep_quality: string | null;
  exercise_minutes: number | null;
  exercise_type: string | null;
  mood: string | null;
  energy_level: string | null;
  hydration_ml: number | null;
  weight_kg: number | null;
  bp_systolic: number | null;
  bp_diastolic: number | null;
  pulse_rate: number | null;
  overall_rating: number | null;
}

interface SymptomLog {
  id: number;
  symptom_name: string;
  severity: string;
  occurred_at: string;
  duration_minutes: number | null;
}

interface AdherenceLog {
  id: number;
  item_type: string;
  item_name: string;
  scheduled_date: string;
  status: string;
  taken_at: string | null;
}

interface Recommendation {
  id: number;
  title: string;
  type: string;
  priority: string;
  status: string;
  created_at: string;
}

function calculateStreak(logs: DailyLog[]): number {
  if (logs.length === 0) return 0;

  const loggedDays = new Set(logs.map(log => log.log_date.slice(0, 10)));
  const cursor = new Date();

  // The streak may end today (already logged) or yesterday (today not logged yet)
  if (!loggedDays.has(format(cursor, 'yyyy-MM-dd'))) {
    cursor.setDate(cursor.getDate() - 1);
  }

  let streak = 0;
  while (loggedDays.has(format(cursor, 'yyyy-MM-dd'))) {
    streak += 1;
    cursor.setDate(cursor.getDate() - 1);
  }
  return streak;
}

export function ProgressPage() {
  const { user } = useAuth();
  const [timeRange, setTimeRange] = useState<'week' | 'month' | 'quarter' | 'year'>('month');
  const [selectedMetric, setSelectedMetric] = useState<'overview' | 'sleep' | 'hydration' | 'exercise' | 'mood' | 'symptoms' | 'adherence' | 'vitals'>('overview');
  const [isLoading, setIsLoading] = useState(false);

  const [dailyLogs, setDailyLogs] = useState<DailyLog[]>([]);
  const [symptomLogs, setSymptomLogs] = useState<SymptomLog[]>([]);
  const [adherenceLogs, setAdherenceLogs] = useState<AdherenceLog[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);

  useEffect(() => {
    fetchData();
  }, [timeRange]);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const token = localStorage.getItem('access_token');
      const headers = { Authorization: `Bearer ${token}` };
      const days = timeRange === 'week' ? 7 : timeRange === 'month' ? 30 : timeRange === 'quarter' ? 90 : 365;
      const startDate = new Date();
      startDate.setDate(startDate.getDate() - days);
      const start_date = startDate.toISOString().slice(0, 10);

      const [logsRes, symRes, adhRes, recRes] = await Promise.all([
        fetch(`/api/tracking/daily-log?start_date=${start_date}&limit=${days}`, { headers }),
        fetch('/api/tracking/symptoms?limit=200', { headers }),
        fetch('/api/tracking/adherence?limit=200', { headers }),
        fetch('/api/recommendations?limit=50', { headers }),
      ]);

      if (logsRes.ok) {
        const data = await logsRes.json();
        setDailyLogs(data.daily_logs || []);
      }
      if (symRes.ok) {
        const data = await symRes.json();
        setSymptomLogs(data.symptom_logs || []);
      }
      if (adhRes.ok) {
        const data = await adhRes.json();
        setAdherenceLogs(data.adherence_logs || []);
      }
      if (recRes.ok) {
        const data = await recRes.json();
        setRecommendations(data.recommendations || []);
      }
    } catch (error) {
      console.error('Failed to fetch progress data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  // Computed statistics
  const stats = useMemo(() => {
    if (dailyLogs.length === 0) return null;

    const recentLogs = dailyLogs.slice(-7);
    const olderLogs = dailyLogs.slice(-14, -7);

    const avgSleep = dailyLogs.reduce((sum, l) => sum + (l.sleep_hours || 0), 0) / dailyLogs.filter(l => l.sleep_hours).length;
    const avgHydration = dailyLogs.reduce((sum, l) => sum + (l.hydration_ml || 0), 0) / dailyLogs.filter(l => l.hydration_ml).length;
    const avgExercise = dailyLogs.reduce((sum, l) => sum + (l.exercise_minutes || 0), 0) / dailyLogs.filter(l => l.exercise_minutes).length;
    const avgMood = dailyLogs.filter(l => l.mood).length;
    const avgRating = dailyLogs.reduce((sum, l) => sum + (l.overall_rating || 0), 0) / dailyLogs.filter(l => l.overall_rating).length;

    // Trends
    const prevAvgSleep = olderLogs.reduce((sum, l) => sum + (l.sleep_hours || 0), 0) / olderLogs.filter(l => l.sleep_hours).length;
    const prevAvgHydration = olderLogs.reduce((sum, l) => sum + (l.hydration_ml || 0), 0) / olderLogs.filter(l => l.hydration_ml).length;
    const prevAvgExercise = olderLogs.reduce((sum, l) => sum + (l.exercise_minutes || 0), 0) / olderLogs.filter(l => l.exercise_minutes).length;

    return {
      avgSleep: Math.round(avgSleep * 10) / 10,
      avgHydration: Math.round(avgHydration / 1000 * 10) / 10,
      avgExercise: Math.round(avgExercise),
      avgRating: Math.round(avgRating * 10) / 10,
      sleepTrend: prevAvgSleep ? ((avgSleep - prevAvgSleep) / prevAvgSleep * 100) : 0,
      hydrationTrend: prevAvgHydration ? ((avgHydration - prevAvgHydration) / prevAvgHydration * 100) : 0,
      exerciseTrend: prevAvgExercise ? ((avgExercise - prevAvgExercise) / prevAvgExercise * 100) : 0,
      totalLogs: dailyLogs.length,
      streak: calculateStreak(dailyLogs),
    };
  }, [dailyLogs]);

  const symptomStats = useMemo(() => {
    if (symptomLogs.length === 0) return null;
    const bySeverity = symptomLogs.reduce((acc, s) => {
      acc[s.severity] = (acc[s.severity] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);
    const bySymptom = symptomLogs.reduce((acc, s) => {
      acc[s.symptom_name] = (acc[s.symptom_name] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);
    return { bySeverity, bySymptom, total: symptomLogs.length };
  }, [symptomLogs]);

  const adherenceStats = useMemo(() => {
    if (adherenceLogs.length === 0) return null;
    const taken = adherenceLogs.filter(a => a.status === 'taken').length;
    const missed = adherenceLogs.filter(a => a.status === 'missed').length;
    const partial = adherenceLogs.filter(a => a.status === 'partial').length;
    const total = adherenceLogs.length;
    return { taken, missed, partial, total, rate: Math.round((taken / total) * 100) };
  }, [adherenceLogs]);

  const formatTrend = (value: number) => {
    if (value > 1) return { icon: TrendingUp, color: 'text-green-600', label: `+${value.toFixed(1)}%` };
    if (value < -1) return { icon: TrendingDown, color: 'text-red-600', label: `${value.toFixed(1)}%` };
    return { icon: Minus, color: 'text-sage-500', label: '→' };
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-sage-50 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-ayurveda-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-sage-600">Loading your progress dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-sage-50">
      {/* Header */}
      <header className="bg-white border-b border-sage-100 sticky top-0 z-30">
        <div className="container-main px-4 py-4">
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-sage-900">Progress Dashboard</h1>
              <p className="text-sage-600 mt-1">Track your wellness journey with detailed analytics</p>
            </div>
            <div className="flex items-center gap-3 flex-wrap">
              <div className="relative">
                <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-sage-400" />
                <select
                  value={timeRange}
                  onChange={(e) => setTimeRange(e.target.value as any)}
                  className="input pl-10 pr-8 w-36"
                >
                  <option value="week">Last 7 Days</option>
                  <option value="month">Last 30 Days</option>
                  <option value="quarter">Last 90 Days</option>
                  <option value="year">Last Year</option>
                </select>
              </div>
              <Button variant="secondary" size="sm">
                <Download className="w-4 h-4 mr-1" />
                Export Report
              </Button>
            </div>
          </div>
        </div>
      </header>

      <main className="container-main px-4 py-6">
        {stats && (
          <>
            {/* Key Metrics */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6"
            >
              <MetricCard
                label="Avg Sleep"
                value={`${stats.avgSleep}h`}
                icon={Moon}
                color="vata"
                trend={stats.sleepTrend}
              />
              <MetricCard
                label="Avg Hydration"
                value={`${stats.avgHydration}L`}
                icon={Droplet}
                color="kapha"
                trend={stats.hydrationTrend}
              />
              <MetricCard
                label="Avg Exercise"
                value={`${stats.avgExercise}min`}
                icon={Dumbbell}
                color="vata"
                trend={stats.exerciseTrend}
              />
              <MetricCard
                label="Current Streak"
                value={`${stats.streak} days`}
                icon={Target}
                color="ayurveda"
                trend={0}
              />
            </motion.div>

            {/* Secondary Metrics */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6"
            >
              <MetricCard
                label="Avg Rating"
                value={`${stats.avgRating}/10`}
                icon={Star}
                color="ayurveda"
                trend={0}
              />
              <MetricCard
                label="Total Entries"
                value={stats.totalLogs.toString()}
                icon={Calendar}
                color="sage"
                trend={0}
              />
              <MetricCard
                label="Symptoms Logged"
                value={symptomStats?.total.toString() || '0'}
                icon={AlertCircle}
                color="pitta"
                trend={0}
              />
              <MetricCard
                label="Adherence Rate"
                value={`${adherenceStats?.rate || 0}%`}
                icon={CheckCircle}
                color="green"
                trend={0}
              />
            </motion.div>

            {/* Charts Section */}
            <div className="grid lg:grid-cols-2 gap-6 mb-6">
              {/* Sleep Trend */}
              <ChartCard
                title="Sleep Hours Trend"
                subtitle={`Last ${timeRange === 'week' ? 7 : timeRange === 'month' ? 30 : timeRange === 'quarter' ? 90 : 365} days`}
                icon={Moon}
                color="vata"
              >
                <SleepChart data={dailyLogs} />
              </ChartCard>

              {/* Hydration Trend */}
              <ChartCard
                title="Hydration Trend"
                subtitle="Daily water intake (L)"
                icon={Droplet}
                color="kapha"
              >
                <HydrationChart data={dailyLogs} />
              </ChartCard>

              {/* Exercise Trend */}
              <ChartCard
                title="Exercise Minutes"
                subtitle="Daily activity tracking"
                icon={Dumbbell}
                color="vata"
              >
                <ExerciseChart data={dailyLogs} />
              </ChartCard>

              {/* Mood & Energy */}
              <ChartCard
                title="Mood & Energy"
                subtitle="Daily wellness scores"
                icon={Sparkles}
                color="pitta"
              >
                <MoodChart data={dailyLogs} />
              </ChartCard>
            </div>

            {/* Detailed Analysis Tabs */}
          </>
        )}

        {!stats && (
          <Card variant="elevated" padding="lg" className="text-center mb-6">
            <Calendar className="w-8 h-8 text-sage-400 mx-auto mb-3" />
            <h3 className="font-semibold text-sage-900 mb-1">No daily logs yet</h3>
            <p className="text-sage-600">Log your sleep, hydration, exercise, and mood to unlock trend charts.</p>
          </Card>
        )}

        <AnalysisTabs
          dailyLogs={dailyLogs}
          symptomLogs={symptomLogs}
          adherenceLogs={adherenceLogs}
          recommendations={recommendations}
          symptomStats={symptomStats}
          adherenceStats={adherenceStats}
        />
      </main>
    </div>
  );
}

// Helper Components
function MetricCard({ label, value, icon: Icon, color, trend }: any) {
  const trendData = typeof trend === 'number' ? formatTrend(trend) : { icon: Minus, color: 'text-sage-500', label: trend };
  return (
    <Card variant="elevated" padding="md" className="text-center">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center mx-auto mb-2`} style={{ backgroundColor: `var(--${color}-100)` }}>
        <Icon className="w-5 h-5" style={{ color: `var(--${color}-600)` }} />
      </div>
      <p className="text-2xl font-bold text-sage-900">{value}</p>
      <p className="text-sm text-sage-500 mt-1">{label}</p>
      <div className="flex items-center justify-center gap-1 mt-2">
        <trendData.icon className={`w-4 h-4 ${trendData.color}`} />
        <span className={`text-sm font-medium ${trendData.color}`}>{trendData.label}</span>
      </div>
    </Card>
  );
}

function ChartCard({ title, subtitle, icon: Icon, color, children }: any) {
  return (
    <Card variant="elevated" padding="lg">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center`} style={{ backgroundColor: `var(--${color}-100)` }}>
            <Icon className="w-5 h-5" style={{ color: `var(--${color}-600)` }} />
          </div>
          <div>
            <h3 className="font-semibold text-sage-900">{title}</h3>
            <p className="text-sm text-sage-500">{subtitle}</p>
          </div>
        </div>
      </div>
      <div className="h-64">{children}</div>
    </Card>
  );
}

// Simple SVG-based charts
function SleepChart({ data }: { data: DailyLog[] }) {
  const points = data.map((d, i) => `${i * (600 / data.length)},${200 - (d.sleep_hours || 7) * 20}`).join(' ');
  const avg = data.reduce((s, d) => s + (d.sleep_hours || 7), 0) / data.length;
  return (
    <svg viewBox="0 0 600 220" className="w-full h-full" preserveAspectRatio="none">
      <defs>
        <linearGradient id="sleepGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="var(--dosha-vata)" stopOpacity="0.3" />
          <stop offset="100%" stopColor="var(--dosha-vata)" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={`M${points}`} fill="url(#sleepGradient)" stroke="var(--dosha-vata)" strokeWidth="2" />
      <line x1="0" y1={200 - avg * 20} x2="600" y2={200 - avg * 20} stroke="var(--dosha-vata)" strokeWidth="1" strokeDasharray="5,5" opacity="0.5" />
      {data.map((d, i) => (
        <circle key={i} cx={i * (600 / data.length)} cy={200 - (d.sleep_hours || 7) * 20} r="3" fill="var(--dosha-vata)" />
      ))}
    </svg>
  );
}

function HydrationChart({ data }: { data: DailyLog[] }) {
  const points = data.map((d, i) => `${i * (600 / data.length)},${200 - ((d.hydration_ml || 2000) / 1000) * 40}`).join(' ');
  return (
    <svg viewBox="0 0 600 220" className="w-full h-full" preserveAspectRatio="none">
      <defs>
        <linearGradient id="hydroGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="var(--dosha-kapha)" stopOpacity="0.3" />
          <stop offset="100%" stopColor="var(--dosha-kapha)" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={`M${points}`} fill="url(#hydroGradient)" stroke="var(--dosha-kapha)" strokeWidth="2" />
      {data.map((d, i) => (
        <circle key={i} cx={i * (600 / data.length)} cy={200 - ((d.hydration_ml || 2000) / 1000) * 40} r="3" fill="var(--dosha-kapha)" />
      ))}
    </svg>
  );
}

function ExerciseChart({ data }: { data: DailyLog[] }) {
  const points = data.map((d, i) => `${i * (600 / data.length)},${200 - Math.min((d.exercise_minutes || 0), 100) * 2}`).join(' ');
  return (
    <svg viewBox="0 0 600 220" className="w-full h-full" preserveAspectRatio="none">
      <defs>
        <linearGradient id="exGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="var(--dosha-vata)" stopOpacity="0.3" />
          <stop offset="100%" stopColor="var(--dosha-vata)" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={`M${points}`} fill="url(#exGradient)" stroke="var(--dosha-vata)" strokeWidth="2" />
      {data.map((d, i) => (
        <circle key={i} cx={i * (600 / data.length)} cy={200 - Math.min((d.exercise_minutes || 0), 100) * 2} r="3" fill="var(--dosha-vata)" />
      ))}
    </svg>
  );
}

function MoodChart({ data }: { data: DailyLog[] }) {
  const moodValues = { very_low: 1, low: 2, neutral: 3, good: 4, very_good: 5 };
  const energyValues = { very_low: 1, low: 2, moderate: 3, high: 4, very_high: 5 };
  return (
    <svg viewBox="0 0 600 220" className="w-full h-full" preserveAspectRatio="none">
      <defs>
        <linearGradient id="moodGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="var(--dosha-pitta)" stopOpacity="0.3" />
          <stop offset="100%" stopColor="var(--dosha-pitta)" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={`M${data.map((d, i) => `${i * (600 / data.length)},${200 - (moodValues[d.mood as keyof typeof moodValues] || 3) * 40}`).join(' ')}`} fill="none" stroke="var(--dosha-pitta)" strokeWidth="2" />
      <path d={`M${data.map((d, i) => `${i * (600 / data.length)},${200 - (energyValues[d.energy_level as keyof typeof energyValues] || 3) * 40}`).join(' ')}`} fill="none" stroke="var(--dosha-kapha)" strokeWidth="2" strokeDasharray="5,5" />
      {data.map((d, i) => (
        <g key={i}>
          <circle cx={i * (600 / data.length)} cy={200 - (moodValues[d.mood as keyof typeof moodValues] || 3) * 40} r="3" fill="var(--dosha-pitta)" />
          <circle cx={i * (600 / data.length)} cy={200 - (energyValues[d.energy_level as keyof typeof energyValues] || 3) * 40} r="3" fill="var(--dosha-kapha)" />
        </g>
      ))}
    </svg>
  );
}

function AnalysisTabs({ dailyLogs, symptomLogs, adherenceLogs, recommendations, symptomStats, adherenceStats }: any) {
  const [activeTab, setActiveTab] = useState<'symptoms' | 'adherence' | 'recommendations' | 'vitals' | 'correlations'>('symptoms');

  const tabs = [
    { id: 'symptoms', label: 'Symptoms', icon: AlertCircle, count: symptomLogs.length },
    { id: 'adherence', label: 'Adherence', icon: CheckCircle, count: adherenceLogs.length },
    { id: 'recommendations', label: 'Recommendations', icon: Target, count: recommendations.length },
    { id: 'vitals', label: 'Vitals', icon: Heart, count: 0 },
    { id: 'correlations', label: 'Correlations', icon: Brain, count: 0 },
  ];

  return (
    <Card variant="elevated" padding="lg">
      <div className="flex flex-wrap gap-2 border-b border-sage-200 pb-4 mb-6">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as any)}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium transition-all ${
              activeTab === tab.id
                ? 'bg-ayurveda-500 text-white'
                : 'text-sage-600 hover:bg-sage-50 hover:text-sage-900'
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
            <Badge variant={activeTab === tab.id ? 'secondary' : 'outline'} size="sm">
              {tab.count}
            </Badge>
          </button>
        ))}
      </div>

      <AnimatePresence mode="wait">
        {activeTab === 'symptoms' && (
          <motion.div key="symptoms" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <SymptomsAnalysis symptoms={symptomLogs} stats={symptomStats} />
          </motion.div>
        )}
        {activeTab === 'adherence' && (
          <motion.div key="adherence" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <AdherenceAnalysis logs={adherenceLogs} stats={adherenceStats} />
          </motion.div>
        )}
        {activeTab === 'recommendations' && (
          <motion.div key="recommendations" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <RecommendationsAnalysis recommendations={recommendations} />
          </motion.div>
        )}
        {activeTab === 'vitals' && (
          <motion.div key="vitals" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <VitalsAnalysis logs={dailyLogs} />
          </motion.div>
        )}
        {activeTab === 'correlations' && (
          <motion.div key="correlations" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <CorrelationsAnalysis logs={dailyLogs} />
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
}

function SymptomsAnalysis({ symptoms, stats }: any) {
  if (!symptoms.length) {
    return <div className="text-center py-8 text-sage-500">No symptoms logged in this period</div>;
  }
  const bySymptom: Record<string, number> = stats?.bySymptom || {};
  const topSymptoms = Object.entries(bySymptom).sort((a, b) => b[1] - a[1]).slice(0, 10);
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {['mild', 'moderate', 'severe', 'very_severe'].map((sev) => (
          <div key={sev} className="p-4 bg-sage-50 rounded-xl text-center">
            <p className="text-2xl font-bold text-sage-900">{stats?.bySeverity?.[sev] || 0}</p>
            <p className="text-sm text-sage-500 capitalize">{sev}</p>
          </div>
        ))}
      </div>
      <div>
        <h4 className="font-semibold text-sage-900 mb-3">Top Symptoms</h4>
        <div className="space-y-2">
          {topSymptoms.map(([name, count]) => (
            <div key={name} className="flex items-center justify-between p-3 bg-sage-50 rounded-xl">
              <span className="font-medium text-sage-900">{name}</span>
              <Badge variant="secondary">{count} occurrences</Badge>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function AdherenceAnalysis({ logs, stats }: any) {
  if (!logs.length) {
    return <div className="text-center py-8 text-sage-500">No adherence data in this period</div>;
  }
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-3 gap-4">
        <div className="p-4 bg-green-50 rounded-xl text-center">
          <p className="text-2xl font-bold text-green-700">{stats?.taken || 0}</p>
          <p className="text-sm text-sage-500">Taken</p>
        </div>
        <div className="p-4 bg-red-50 rounded-xl text-center">
          <p className="text-2xl font-bold text-red-700">{stats?.missed || 0}</p>
          <p className="text-sm text-sage-500">Missed</p>
        </div>
        <div className="p-4 bg-amber-50 rounded-xl text-center">
          <p className="text-2xl font-bold text-amber-700">{stats?.rate || 0}%</p>
          <p className="text-sm text-sage-500">Adherence Rate</p>
        </div>
      </div>
      <div className="h-32 bg-sage-50 rounded-xl flex items-center justify-center">
        <p className="text-sage-500">Adherence chart would go here</p>
      </div>
    </div>
  );
}

function RecommendationsAnalysis({ recommendations }: any) {
  if (!recommendations.length) {
    return <div className="text-center py-8 text-sage-500">No active recommendations</div>;
  }
  return (
    <div className="space-y-3">
      {recommendations.map((rec: any) => (
        <div key={rec.id} className="p-4 bg-sage-50 rounded-xl border border-sage-200">
          <div className="flex items-start justify-between">
            <div>
              <h4 className="font-medium text-sage-900">{rec.title}</h4>
              <p className="text-sm text-sage-600">{rec.type} • {rec.priority} priority</p>
            </div>
            <Badge variant={rec.status === 'active' ? 'success' : 'secondary'}>
              {rec.status}
            </Badge>
          </div>
        </div>
      ))}
    </div>
  );
}

function VitalsAnalysis({ logs }: any) {
  if (!logs.length) return <div className="text-center py-8 text-sage-500">No vitals data</div>;
  const latest = logs[logs.length - 1];
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {[
        { label: 'Weight', value: latest.weight_kg ? `${latest.weight_kg} kg` : '--', icon: Weight, color: 'vata' },
        { label: 'BP', value: latest.bp_systolic && latest.bp_diastolic ? `${latest.bp_systolic}/${latest.bp_diastolic}` : '--', icon: Heart, color: 'pitta' },
        { label: 'Pulse', value: latest.pulse_rate ? `${latest.pulse_rate} bpm` : '--', icon: Clock, color: 'pitta' },
        { label: 'Rating', value: latest.overall_rating ? `${latest.overall_rating}/10` : '--', icon: Star, color: 'ayurveda' },
      ].map((v) => (
        <div key={v.label} className="p-4 bg-sage-50 rounded-xl text-center">
          <v.icon className="w-6 h-6 mx-auto mb-2" style={{ color: `var(--${v.color}-600)` }} />
          <p className="text-xl font-bold text-sage-900">{v.value}</p>
          <p className="text-sm text-sage-500">{v.label}</p>
        </div>
      ))}
    </div>
  );
}

function CorrelationsAnalysis({ logs }: any) {
  const moodValues: Record<string, number> = { very_low: 1, low: 2, neutral: 3, good: 4, very_good: 5 };
  const energyValues: Record<string, number> = { very_low: 1, low: 2, moderate: 3, high: 4, very_high: 5 };

  const pearson = (xs: number[], ys: number[]): number | null => {
    const n = xs.length;
    if (n < 3) return null;
    const mx = xs.reduce((s, v) => s + v, 0) / n;
    const my = ys.reduce((s, v) => s + v, 0) / n;
    let num = 0;
    let dx = 0;
    let dy = 0;
    for (let i = 0; i < n; i++) {
      const a = xs[i] - mx;
      const b = ys[i] - my;
      num += a * b;
      dx += a * a;
      dy += b * b;
    }
    const denom = Math.sqrt(dx * dy);
    return denom === 0 ? null : num / denom;
  };

  const pairs = [
    { x: 'Sleep', y: 'Mood', get: (l: any): [number | undefined, number | undefined] => [l.sleep_hours, l.mood != null ? moodValues[l.mood] : undefined] },
    { x: 'Exercise', y: 'Energy', get: (l: any): [number | undefined, number | undefined] => [l.exercise_minutes, l.energy_level != null ? energyValues[l.energy_level] : undefined] },
    { x: 'Hydration', y: 'Energy', get: (l: any): [number | undefined, number | undefined] => [l.hydration_ml, l.energy_level != null ? energyValues[l.energy_level] : undefined] },
    { x: 'Sleep', y: 'Energy', get: (l: any): [number | undefined, number | undefined] => [l.sleep_hours, l.energy_level != null ? energyValues[l.energy_level] : undefined] },
  ];

  if (!logs.length) {
    return <div className="text-center py-8 text-sage-500">No data to correlate yet</div>;
  }

  const results = pairs.map((p) => {
    const xs: number[] = [];
    const ys: number[] = [];
    for (const l of logs) {
      const [x, y] = p.get(l);
      if (typeof x === 'number' && typeof y === 'number') {
        xs.push(x);
        ys.push(y);
      }
    }
    return { label: `${p.x} ↔ ${p.y}`, r: pearson(xs, ys), n: xs.length };
  });

  return (
    <div className="space-y-4">
      <p className="text-sage-600">
        Correlations computed from your own logs (Pearson r; at least 3 days with both values required).
      </p>
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
        {results.map((c, i) => (
          <div key={i} className="p-4 bg-sage-50 rounded-xl">
            <div className="flex items-center justify-between mb-2">
              <span className="font-medium text-sage-900">{c.label}</span>
              {c.r === null ? (
                <Badge variant="outline">n={c.n}</Badge>
              ) : (
                <Badge variant={c.r > 0.5 ? 'success' : c.r > 0 ? 'warning' : 'error'}>
                  {c.r > 0 ? '+' : ''}{Math.round(c.r * 100)}%
                </Badge>
              )}
            </div>
            <div className="h-2 bg-sage-200 rounded-full overflow-hidden">
              {c.r !== null && (
                <div className="h-full bg-gradient-to-r from-ayurveda-500 to-dosha-kapha rounded-full" style={{ width: `${Math.abs(c.r) * 100}%` }} />
              )}
            </div>
            <p className="text-xs text-sage-500 mt-1">
              {c.r === null
                ? 'Not enough paired data yet'
                : `${c.r > 0 ? 'Positive' : 'Negative'} correlation over ${c.n} days`}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

import { Star, Weight } from 'lucide-react';

function formatTrend(value: number) {
  if (value > 1) return { icon: TrendingUp, color: 'text-green-600', label: `+${value.toFixed(1)}%` };
  if (value < -1) return { icon: TrendingDown, color: 'text-red-600', label: `${value.toFixed(1)}%` };
  return { icon: Minus, color: 'text-sage-500', label: '→' };
}