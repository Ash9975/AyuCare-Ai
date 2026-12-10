"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { Link, useNavigate } from "react-router-dom";
import {
  Sparkles,
  Brain,
  Leaf,
  HeartPulse,
  Moon,
  Droplet,
  Dumbbell,
  Utensils,
  Sun,
  AlertCircle,
  CheckCircle,
  TrendingUp,
  ArrowRight,
  MoreHorizontal,
  Stethoscope,
  Search,
  BookOpen,
  ChevronRight,
  History,
  ShieldAlert,
} from "lucide-react";
import { useAuth } from "../app/providers";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { Avatar } from "../components/ui/Avatar";
import { DEFAULT_ROUTINE, PLANNER_STORAGE_KEY } from "./DailyPlannerPage";
import { AssessmentSummary } from "../lib/symptomApi";
import { tileBg, tileInk } from "../lib/palette";

interface PlannerItem {
  id: string;
  time: string;
  activity: string;
  category: string;
  completed: boolean;
}

const CATEGORY_ICONS: Record<string, typeof Sun> = {
  dinacharya: Sun,
  vyayama: Dumbbell,
  ahara: Utensils,
  nidra: Moon,
  manas: Sparkles,
  aushadhi: Leaf,
};

function todayKey(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

// The dashboard and the Daily Planner share one routine stored in localStorage
// (the planner has no backend API yet), so completion state stays consistent.
function loadTodaysRoutine(): PlannerItem[] {
  const key = todayKey();
  try {
    const raw = localStorage.getItem(PLANNER_STORAGE_KEY);
    const all = raw ? JSON.parse(raw) : {};
    if (Array.isArray(all[key]) && all[key].length) return all[key];
    const seeded = DEFAULT_ROUTINE.map((item) => ({
      ...item,
      id: `${key}-${item.id}`,
    }));
    all[key] = seeded;
    localStorage.setItem(PLANNER_STORAGE_KEY, JSON.stringify(all));
    return seeded;
  } catch {
    return DEFAULT_ROUTINE.map((item) => ({
      ...item,
      id: `${key}-${item.id}`,
    }));
  }
}

function persistTodaysRoutine(items: PlannerItem[]): void {
  try {
    const raw = localStorage.getItem(PLANNER_STORAGE_KEY);
    const all = raw ? JSON.parse(raw) : {};
    all[todayKey()] = items;
    localStorage.setItem(PLANNER_STORAGE_KEY, JSON.stringify(all));
  } catch (error) {
    console.error("Failed to persist routine:", error);
  }
}

interface DailyLog {
  id: number;
  log_date: string;
  sleep_hours: number | null;
  sleep_quality: string | null;
  exercise_minutes: number | null;
  mood: string | null;
  energy_level: string | null;
  hydration_ml: number | null;
  overall_rating: number | null;
}

interface Recommendation {
  id: number;
  title: string;
  type: string;
  priority: string;
  status: string;
  created_at: string;
}

interface SymptomLog {
  id: number;
  symptom_name: string;
  severity: string;
  occurred_at: string;
}

// The five things the product is for, stated plainly and each linking
// straight into the flow that delivers it.
const coreActions = [
  {
    title: "Check Your Symptoms",
    description: "Pick symptoms or describe them in your own words",
    href: "/symptoms",
    icon: Stethoscope,
    primary: true,
  },
  {
    title: "Understand Possible Conditions",
    description: "See what the model considered and why, in plain English",
    href: "/symptoms",
    icon: Search,
  },
  {
    title: "Get Care Guidance",
    description: "Lifestyle, diet, monitoring and when to see someone",
    href: "/symptoms",
    icon: BookOpen,
  },
  {
    title: "View Previous Assessments",
    description: "Reopen any past check with its full result",
    href: "/symptoms/history",
    icon: History,
  },
  {
    title: "Track Health Progress",
    description: "Compare symptoms across visits and record outcomes",
    href: "/symptoms/history",
    icon: TrendingUp,
  },
];

export function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [dailyLogs, setDailyLogs] = useState<DailyLog[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [recentSymptoms, setRecentSymptoms] = useState<SymptomLog[]>([]);
  const [assessments, setAssessments] = useState<AssessmentSummary[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Quick stats — derived from real API data (falls back to '—' when no data yet)
  const sleepValues = dailyLogs
    .map((l) => l.sleep_hours)
    .filter((v): v is number => typeof v === "number");
  const sleepAvg = sleepValues.length
    ? `${(sleepValues.reduce((s, v) => s + v, 0) / sleepValues.length).toFixed(1)} hrs`
    : "—";
  const hydrationValues = dailyLogs
    .map((l) => l.hydration_ml)
    .filter((v): v is number => typeof v === "number");
  const waterAvg = hydrationValues.length
    ? `${(hydrationValues.reduce((s, v) => s + v, 0) / hydrationValues.length / 1000).toFixed(1)} L`
    : "—";
  const stats = [
    {
      label: "Assessments",
      value: assessments.length || "—",
      icon: Stethoscope,
      color: "ayurveda",
      trend: assessments.length ? "symptom checks" : "start one",
    },
    {
      label: "Days Tracked",
      value: dailyLogs.length ? `${dailyLogs.length}` : "—",
      icon: HeartPulse,
      color: "pitta",
      trend: dailyLogs.length ? "logged" : "no data",
    },
    {
      label: "Sleep Average",
      value: sleepAvg,
      icon: Moon,
      color: "vata",
      trend: sleepValues.length ? "last 7 logs" : "no data",
    },
    {
      label: "Water Intake",
      value: waterAvg,
      icon: Droplet,
      color: "kapha",
      trend: hydrationValues.length ? "daily avg" : "no data",
    },
  ];

  // Today's routine — shared with the Daily Planner page (localStorage)
  const [todaysRoutine, setTodaysRoutine] =
    useState<PlannerItem[]>(loadTodaysRoutine);

  const toggleRoutineItem = (id: string) => {
    const next = todaysRoutine.map((item) =>
      item.id === id ? { ...item, completed: !item.completed } : item,
    );
    setTodaysRoutine(next);
    persistTodaysRoutine(next);
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setIsLoading(true);
    try {
      const token = localStorage.getItem("access_token");
      const headers = { Authorization: `Bearer ${token}` };

      // Real API calls; a failure in one panel must not blank the dashboard.
      const [logsRes, recsRes, symRes, assessRes] = await Promise.all([
        fetch("/api/tracking/daily-log?limit=7", { headers }),
        fetch("/api/recommendations?limit=10", { headers }),
        fetch("/api/tracking/symptoms?limit=10", { headers }),
        fetch("/api/symptom-assessments?limit=5", { headers }),
      ]);

      if (logsRes.ok) {
        const data = await logsRes.json();
        setDailyLogs(data.daily_logs || []);
      }
      if (recsRes.ok) {
        const data = await recsRes.json();
        setRecommendations(data.recommendations || []);
      }
      if (symRes.ok) {
        const data = await symRes.json();
        setRecentSymptoms(data.symptom_logs || []);
      }
      if (assessRes.ok) {
        const data = await assessRes.json();
        setAssessments(data.assessments || []);
      }
    } catch (error) {
      console.error("Failed to fetch dashboard data:", error);
    } finally {
      setIsLoading(false);
    }
  };

  const getCurrentTimeGreeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return "Good Morning";
    if (hour < 17) return "Good Afternoon";
    return "Good Evening";
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString("en-US", {
      weekday: "short",
      month: "short",
      day: "numeric",
    });
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-sage-50 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-ayurveda-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-sage-600">Loading your dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-sage-50">
      {/* Header */}
      <header className="bg-card border-b border-sage-100 sticky top-0 z-30">
        <div className="container-main px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="font-display text-xl font-bold text-sage-900">
                {getCurrentTimeGreeting()},{" "}
                {user?.name?.split(" ")[0] || "Friend"} 👋
              </h1>
              <p className="text-sm text-sage-500">How can we help today?</p>
            </div>
            <div className="flex items-center gap-3">
              <Link
                to="/settings"
                className="p-2 text-sage-500 hover:text-sage-700 rounded-lg hover:bg-sage-100"
                aria-label="Settings"
              >
                <MoreHorizontal className="w-5 h-5" />
              </Link>
              <Avatar
                src={user?.avatar}
                alt={user?.name}
                fallback={user?.name?.charAt(0).toUpperCase() || "U"}
                size="sm"
              />
            </div>
          </div>
        </div>
      </header>

      <main className="container-main px-4 py-6">
        {/* ============================================ symptom-first hero */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-2xl bg-gradient-to-br from-ayurveda-600 to-ayurveda-800 dark:from-ayurveda-900 dark:to-ayurveda-950 p-6 md:p-8 mb-6 text-white dark:text-sage-900 relative overflow-hidden"
        >
          <div className="relative z-10 max-w-2xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/15 text-sm mb-4">
              <Stethoscope className="w-4 h-4" />
              Symptom recognition &amp; possible conditions
            </div>
            <h2 className="font-display text-2xl md:text-3xl font-bold mb-2">
              Not feeling well? Start here.
            </h2>
            <p className="text-white dark:text-sage-700 mb-5 leading-relaxed">
              Tell us your symptoms, answer a few quick questions, and get
              possible conditions with a plain-English explanation and
              personalised care guidance — with safety screening before anything
              else.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link to="/symptoms">
                <Button
                  size="lg"
                  className="bg-white !text-[#8B4513] hover:bg-[#FFF4E8] 
             dark:bg-[#8B4513] dark:!text-white dark:hover:bg-[#6F3518]"
                >
                  <Stethoscope className="w-5 h-5 mr-2" />
                  Check Your Symptoms
                </Button>
              </Link>
              <Link to="/symptoms/history">
                <Button
                  size="lg"
                  variant="secondary"
                  className="bg-white/10 text-white border-white/25 hover:bg-white/20"
                >
                  <History className="w-5 h-5 mr-2" />
                  Previous Assessments
                </Button>
              </Link>
            </div>
          </div>
          {/* decorative */}
          <div className="absolute -right-10 -bottom-10 w-56 h-56 rounded-full bg-white/5" />
          <div className="absolute right-24 -top-14 w-36 h-36 rounded-full bg-white/5" />
        </motion.div>

        {/* ============================================ the five core steps */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.05 }}
          className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 mb-6"
        >
          {coreActions.map((action, i) => (
            <motion.button
              key={action.title}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05 + i * 0.05 }}
              onClick={() => navigate(action.href)}
              className={`p-4 rounded-2xl border text-left transition-all group ${
                action.primary
                  ? "bg-ayurveda-50 dark:bg-ayurveda-950 border-ayurveda-200 dark:border-ayurveda-900 hover:border-ayurveda-400 sm:col-span-2 lg:col-span-1"
                  : "bg-card border-sage-200 hover:border-ayurveda-300 dark:hover:border-ayurveda-700 hover:shadow-sm"
              }`}
            >
              <div className="flex items-start justify-between mb-2">
                <div
                  className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                    action.primary ? "bg-ayurveda-600" : "bg-sage-100"
                  }`}
                >
                  <action.icon
                    className={`w-5 h-5 ${action.primary ? "text-white" : "text-ayurveda-600 dark:text-ayurveda-400"}`}
                  />
                </div>
                <ArrowRight className="w-4 h-4 text-sage-300 group-hover:text-ayurveda-500 group-hover:translate-x-0.5 transition-all" />
              </div>
              <p
                className={`font-semibold mb-0.5 ${action.primary ? "text-ayurveda-800 dark:text-ayurveda-300" : "text-sage-900"}`}
              >
                {action.title}
              </p>
              <p className="text-sm text-sage-500">{action.description}</p>
            </motion.button>
          ))}
        </motion.div>

        {/* Stats Grid */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6"
        >
          {stats.map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
              className="bg-card rounded-2xl border border-sage-200 p-5 hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-sm text-sage-500">{stat.label}</p>
                  <p className="text-2xl font-bold text-sage-900 mt-1">
                    {stat.value}
                  </p>
                </div>
                <div
                  className={`w-10 h-10 rounded-xl flex items-center justify-center ${tileBg(stat.color)}`}
                >
                  <stat.icon className={`w-5 h-5 ${tileInk(stat.color)}`} />
                </div>
              </div>
              <div className="mt-3 flex items-center gap-1 text-xs">
                <TrendingUp
                  className={`w-3 h-3 ${stat.trend === "no data" || stat.trend === "start one" ? "text-sage-400" : "text-green-600 dark:text-green-400"}`}
                />
                <span
                  className={`${stat.trend === "no data" || stat.trend === "start one" ? "text-sage-400" : "text-green-600 dark:text-green-400 font-medium"}`}
                >
                  {stat.trend}
                </span>
              </div>
            </motion.div>
          ))}
        </motion.div>

        {/* Main Content Grid */}
        <div className="grid lg:grid-cols-3 gap-6">
          {/* Left Column */}
          <div className="lg:col-span-2 space-y-6">
            {/* Recent symptom assessments — the core flow's history */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-card rounded-2xl border border-sage-200 overflow-hidden"
            >
              <div className="p-5 border-b border-sage-100 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center">
                    <Stethoscope className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
                  </div>
                  <div>
                    <h2 className="font-semibold text-sage-900">
                      Recent Assessments
                    </h2>
                    <p className="text-sm text-sage-500">
                      Your latest symptom checks
                    </p>
                  </div>
                </div>
                <Link
                  to="/symptoms/history"
                  className="text-sm text-ayurveda-600 dark:text-ayurveda-400 hover:text-ayurveda-700 dark:hover:text-ayurveda-300 font-medium"
                >
                  View All <ArrowRight className="w-4 h-4 ml-1 inline" />
                </Link>
              </div>

              <div className="divide-y divide-sage-100">
                {assessments.length === 0 ? (
                  <div className="p-8 text-center">
                    <div className="w-16 h-16 rounded-full bg-ayurveda-50 dark:bg-ayurveda-950 flex items-center justify-center mx-auto mb-3">
                      <Stethoscope className="w-8 h-8 text-ayurveda-500" />
                    </div>
                    <p className="text-sage-600 font-medium">
                      No symptom checks yet
                    </p>
                    <p className="text-sm text-sage-400 mt-1 mb-4">
                      Describe what you feel and get possible conditions with
                      care guidance
                    </p>
                    <Link to="/symptoms">
                      <Button size="sm">
                        <Stethoscope className="w-4 h-4 mr-2" /> Check Your
                        Symptoms
                      </Button>
                    </Link>
                  </div>
                ) : (
                  assessments.slice(0, 4).map((row, i) => (
                    <motion.div
                      key={row.id}
                      initial={{ opacity: 0, x: -12 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.05 }}
                    >
                      <Link
                        to={`/symptoms/${row.id}`}
                        className="p-4 flex items-center justify-between gap-3 hover:bg-sage-50 transition-colors"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-2 mb-1">
                            <span className="text-sm font-medium text-sage-900">
                              {row.created_at
                                ? formatDate(row.created_at)
                                : "—"}
                            </span>
                            {row.status === "escalated" ? (
                              <Badge variant="error" size="sm">
                                Safety escalation
                              </Badge>
                            ) : row.status === "insufficient_information" ? (
                              <Badge variant="warning" size="sm">
                                Not enough to rank
                              </Badge>
                            ) : (
                              <Badge variant="success" size="sm">
                                Completed
                              </Badge>
                            )}
                          </div>
                          <p className="text-sm text-sage-600 truncate">
                            {row.reported_labels.slice(0, 4).join(", ")}
                            {row.reported_labels.length > 4 ? "…" : ""}
                          </p>
                          {row.top_condition && (
                            <p className="text-xs text-sage-500 mt-0.5">
                              Top suggestion:{" "}
                              <span className="font-medium">
                                {row.top_condition}
                              </span>
                            </p>
                          )}
                        </div>
                        <ChevronRight className="w-4 h-4 text-sage-300 flex-shrink-0" />
                      </Link>
                    </motion.div>
                  ))
                )}
              </div>
            </motion.div>

            {/* Today's Routine */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.15 }}
              className="bg-card rounded-2xl border border-sage-200 overflow-hidden"
            >
              <div className="p-5 border-b border-sage-100 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center">
                    <Sun className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
                  </div>
                  <div>
                    <h2 className="font-semibold text-sage-900">
                      Today's Dinacharya
                    </h2>
                    <p className="text-sm text-sage-500">
                      Personalized daily routine
                    </p>
                  </div>
                </div>
                <Link
                  to="/daily-planner"
                  className="text-sm text-ayurveda-600 dark:text-ayurveda-400 hover:text-ayurveda-700 dark:hover:text-ayurveda-300 font-medium"
                >
                  View All <ArrowRight className="w-4 h-4 ml-1 inline" />
                </Link>
              </div>

              <div className="divide-y divide-sage-100">
                {todaysRoutine.slice(0, 5).map((item, i) => {
                  const Icon = CATEGORY_ICONS[item.category] || Sun;
                  const colorKey =
                    item.category === "dinacharya"
                      ? "ayurveda"
                      : item.category === "vyayama"
                        ? "vata"
                        : item.category === "ahara"
                          ? "kapha"
                          : item.category === "nidra"
                            ? "vata"
                            : item.category === "manas"
                              ? "pitta"
                              : item.category === "aushadhi"
                                ? "kapha"
                                : "vata";
                  return (
                    <motion.div
                      key={item.id}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.05 }}
                      className="p-4 flex items-start gap-4 hover:bg-sage-50 transition-colors"
                    >
                      <div className="flex-shrink-0 w-20 text-center">
                        <p className="text-sm font-mono font-medium text-sage-900">
                          {item.time}
                        </p>
                        <p className="text-xs text-sage-400">
                          {item.completed ? "Done" : "Pending"}
                        </p>
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-3">
                          <div
                            className={`relative w-8 h-8 rounded-lg flex items-center justify-center`}
                          >
                            <div
                              className={`absolute inset-0 ${tileBg(colorKey)}`}
                            />
                            <Icon className={`w-4 h-4 ${tileInk(colorKey)}`} />
                          </div>
                          <div>
                            <p className="font-medium text-sage-900">
                              {item.activity}
                            </p>
                            <p className="text-xs text-sage-500 capitalize">
                              {item.category}
                            </p>
                          </div>
                        </div>
                        <Button
                          variant={item.completed ? "secondary" : "ghost"}
                          size="sm"
                          className={`w-20 ${item.completed ? "bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300" : ""}`}
                          onClick={() => toggleRoutineItem(item.id)}
                        >
                          {item.completed ? (
                            <CheckCircle className="w-4 h-4 text-green-600 dark:text-green-400" />
                          ) : (
                            "Mark Done"
                          )}
                        </Button>
                      </div>
                    </motion.div>
                  );
                })}
                <div className="p-4 text-center">
                  <Link
                    to="/daily-planner"
                    className="text-ayurveda-600 dark:text-ayurveda-400 hover:text-ayurveda-700 dark:hover:text-ayurveda-300 font-medium flex items-center justify-center gap-1"
                  >
                    View Full Routine
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>
              </div>
            </motion.div>

            {/* Quick Actions */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="grid grid-cols-2 md:grid-cols-4 gap-3"
            >
              {[
                {
                  label: "Check Symptoms",
                  icon: Stethoscope,
                  href: "/symptoms",
                  color: "ayurveda",
                },
                {
                  label: "View History",
                  icon: History,
                  href: "/symptoms/history",
                  color: "vata",
                },
                {
                  label: "Log Sleep",
                  icon: Moon,
                  href: "/daily-planner",
                  color: "vata",
                },
                {
                  label: "AI Assistant",
                  icon: Sparkles,
                  href: "/chat",
                  color: "pitta",
                },
              ].map((action, i) => (
                <motion.button
                  key={action.label}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.2 + i * 0.05 }}
                  onClick={() => navigate(action.href)}
                  className={`p-4 rounded-xl border border-sage-200 bg-card hover:border-ayurveda-300 dark:hover:border-ayurveda-700 hover:bg-ayurveda-50 dark:hover:bg-ayurveda-950 transition-all text-left`}
                >
                  <div
                    className={`w-10 h-10 rounded-lg flex items-center justify-center mb-2 ${tileBg(action.color)}`}
                  >
                    <action.icon
                      className={`w-5 h-5 ${tileInk(action.color)}`}
                    />
                  </div>
                  <p className="text-sm font-medium text-sage-900">
                    {action.label}
                  </p>
                </motion.button>
              ))}
            </motion.div>
          </div>

          {/* Right Column - wellness features (secondary) */}
          <div className="space-y-6">
            {/* Safety reminder — always present, never buried */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05 }}
              className="rounded-2xl border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950 p-5"
            >
              <div className="flex items-start gap-3">
                <ShieldAlert className="w-5 h-5 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
                <div>
                  <h3 className="font-semibold text-red-800 dark:text-red-200 mb-1">
                    If it's an emergency
                  </h3>
                  <p className="text-sm text-red-700 dark:text-red-300 mb-3">
                    Severe chest pain, difficulty breathing, confusion, or
                    symptoms that are getting worse fast — seek emergency care
                    now rather than waiting for an assessment.
                  </p>
                  <Link
                    to="/symptoms"
                    className="text-sm font-medium text-red-700 dark:text-red-300 underline hover:no-underline"
                  >
                    Check symptoms anyway →
                  </Link>
                </div>
              </div>
            </motion.div>

            {/* Active Recommendations */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-card rounded-2xl border border-sage-200"
            >
              <div className="p-5 border-b border-sage-100 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-dosha-kapha/10 flex items-center justify-center">
                    <Leaf className="w-5 h-5 text-dosha-kapha" />
                  </div>
                  <div>
                    <h2 className="font-semibold text-sage-900">
                      Recommendations
                    </h2>
                    <p className="text-sm text-sage-500">
                      {
                        recommendations.filter((r) => r.status === "active")
                          .length
                      }{" "}
                      active
                    </p>
                  </div>
                </div>
                <Link
                  to="/recommendations"
                  className="text-sm text-ayurveda-600 dark:text-ayurveda-400 hover:text-ayurveda-700 dark:hover:text-ayurveda-300 font-medium"
                >
                  View All
                </Link>
              </div>

              <div className="divide-y divide-sage-100">
                {recommendations.length === 0 && (
                  <div className="p-6 text-center">
                    <p className="text-sage-600">No recommendations yet</p>
                    <p className="text-sm text-sage-400 mt-1">
                      Complete an assessment or chat with AyuCare to get your
                      plan
                    </p>
                  </div>
                )}
                {recommendations.slice(0, 4).map((rec, i) => (
                  <motion.div
                    key={rec.id}
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="p-4 hover:bg-sage-50 transition-colors"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <h3 className="font-medium text-sage-900 truncate">
                            {rec.title}
                          </h3>
                          <Badge
                            variant={
                              rec.priority === "high"
                                ? "error"
                                : rec.priority === "medium"
                                  ? "warning"
                                  : "default"
                            }
                            size="sm"
                          >
                            {rec.priority}
                          </Badge>
                        </div>
                        <p className="text-sm text-sage-600">
                          {rec.type} • {rec.status}
                        </p>
                      </div>
                      <Badge
                        variant={
                          rec.status === "active" ? "success" : "secondary"
                        }
                        size="sm"
                      >
                        {rec.status}
                      </Badge>
                    </div>
                  </motion.div>
                ))}
                <div className="p-4 text-center">
                  <Link
                    to="/recommendations"
                    className="text-ayurveda-600 dark:text-ayurveda-400 hover:text-ayurveda-700 dark:hover:text-ayurveda-300 font-medium flex items-center justify-center gap-1"
                  >
                    View All Recommendations
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>
              </div>
            </motion.div>

            {/* Recent Symptoms (manual log) */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-card rounded-2xl border border-sage-200"
            >
              <div className="p-5 border-b border-sage-100 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-red-100 dark:bg-red-900 flex items-center justify-center">
                    <AlertCircle className="w-5 h-5 text-red-600 dark:text-red-400" />
                  </div>
                  <div>
                    <h2 className="font-semibold text-sage-900">Symptom Log</h2>
                    <p className="text-sm text-sage-500">
                      {recentSymptoms.length} this week
                    </p>
                  </div>
                </div>
                <Link
                  to="/symptoms"
                  className="text-sm text-ayurveda-600 dark:text-ayurveda-400 hover:text-ayurveda-700 dark:hover:text-ayurveda-300 font-medium"
                >
                  Check Now
                </Link>
              </div>

              <div className="divide-y divide-sage-100">
                {recentSymptoms.length > 0 ? (
                  recentSymptoms.map((symptom, i) => (
                    <motion.div
                      key={symptom.id}
                      initial={{ opacity: 0, x: 20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.05 }}
                      className="p-4 hover:bg-sage-50 transition-colors"
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-lg bg-red-100 dark:bg-red-900 flex items-center justify-center">
                            <AlertCircle className="w-4 h-4 text-red-600 dark:text-red-400" />
                          </div>
                          <div>
                            <p className="font-medium text-sage-900">
                              {symptom.symptom_name}
                            </p>
                            <p className="text-xs text-sage-500">
                              {formatDate(symptom.occurred_at)}
                            </p>
                          </div>
                        </div>
                        <Badge
                          variant={
                            symptom.severity === "severe"
                              ? "error"
                              : symptom.severity === "moderate"
                                ? "warning"
                                : "default"
                          }
                          size="sm"
                        >
                          {symptom.severity}
                        </Badge>
                      </div>
                    </motion.div>
                  ))
                ) : (
                  <div className="p-8 text-center">
                    <div className="w-16 h-16 rounded-full bg-sage-100 flex items-center justify-center mx-auto mb-3">
                      <CheckCircle className="w-8 h-8 text-green-500" />
                    </div>
                    <p className="text-sage-600">No symptoms logged</p>
                    <p className="text-sm text-sage-400 mt-1">
                      Nothing to report this week
                    </p>
                  </div>
                )}
              </div>
            </motion.div>

            {/* Prakriti/Vikriti — secondary wellness feature */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="bg-card rounded-2xl border border-sage-200 p-5"
            >
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-xl bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center">
                  <Brain className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
                </div>
                <div>
                  <h3 className="font-semibold text-sage-900">
                    Prakriti &amp; Vikriti
                  </h3>
                  <p className="text-sm text-sage-500">
                    Optional wellness profile
                  </p>
                </div>
              </div>
              <p className="text-sm text-sage-600 mb-3">
                Explore your Ayurvedic constitution. This is a separate wellness
                feature — it never predicts conditions or overrides urgent
                symptoms.
              </p>
              <Link to="/assessment">
                <Button variant="secondary" size="sm">
                  Open assessment <ArrowRight className="w-4 h-4 ml-1.5" />
                </Button>
              </Link>
            </motion.div>
          </div>
        </div>
      </main>
    </div>
  );
}
