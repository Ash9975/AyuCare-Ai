'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Sun, Moon, Droplet, Dumbbell, Utensils, Leaf, Sparkles,
  CheckCircle, Circle, Plus, Trash2, Clock, Bell, AlertCircle,
  ChevronLeft, ChevronRight, CalendarCheck, Calendar, MoreVertical
} from 'lucide-react';
import { clsx } from 'clsx';
import { format, startOfWeek, endOfWeek, addDays, isSameDay, parseISO } from 'date-fns';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Input } from '../components/ui/Input';

interface RoutineItem {
  id: string;
  time: string;
  activity: string;
  category: 'dinacharya' | 'vyayama' | 'ahara' | 'nidra' | 'manas' | 'aushadhi';
  completed: boolean;
  dosage?: string;
  anupana?: string;
  notes?: string;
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

const CATEGORIES = {
  dinacharya: { label: 'Daily Routine', icon: Sun, color: 'ayurveda' },
  vyayama: { label: 'Exercise', icon: Dumbbell, color: 'vata' },
  ahara: { label: 'Nutrition', icon: Utensils, color: 'kapha' },
  nidra: { label: 'Sleep', icon: Moon, color: 'vata' },
  manas: { label: 'Mental', icon: Sparkles, color: 'pitta' },
  aushadhi: { label: 'Herbal', icon: Leaf, color: 'kapha' },
};

export const PLANNER_STORAGE_KEY = 'ayucare_planner_routine';

export const DEFAULT_ROUTINE: RoutineItem[] = [
  { id: '1', time: '06:00', activity: 'Wake up, tongue scraping, warm water', category: 'dinacharya', completed: false },
  { id: '2', time: '06:15', activity: 'Abhyanga (self-massage) with sesame oil', category: 'dinacharya', completed: false },
  { id: '3', time: '06:45', activity: 'Yoga & Pranayama (20 min)', category: 'vyayama', completed: false },
  { id: '4', time: '07:30', activity: 'Breakfast: Warm oatmeal with ghee, dates', category: 'ahara', completed: false },
  { id: '5', time: '09:00', activity: 'Herbal tea: CCF (Cumin, Coriander, Fennel)', category: 'aushadhi', completed: false },
  { id: '6', time: '12:30', activity: 'Lunch: Kitchari with seasonal vegetables', category: 'ahara', completed: false },
  { id: '7', time: '14:00', activity: 'Short walk (10 min)', category: 'vyayama', completed: false },
  { id: '8', time: '15:30', activity: 'Herbal tea: Tulsi-Ginger', category: 'aushadhi', completed: false },
  { id: '9', time: '19:00', activity: 'Light dinner: Vegetable soup with barley', category: 'ahara', completed: false },
  { id: '10', time: '20:30', activity: 'Evening wind-down, no screens', category: 'nidra', completed: false },
  { id: '11', time: '21:30', activity: 'Evening Abhyanga (feet) with coconut oil', category: 'dinacharya', completed: false },
  { id: '12', time: '22:00', activity: 'Sleep', category: 'nidra', completed: false },
];

export function DailyPlannerPage() {
  const { user } = useAuth();
  const [currentDate, setCurrentDate] = useState(new Date());
  // The planner has no backend API yet, so persist the routine (including
  // completion state) in localStorage — previously it reset on every reload.
  const [routine, setRoutine] = useState<Record<string, RoutineItem[]>>(() => {
    try {
      const raw = localStorage.getItem(PLANNER_STORAGE_KEY);
      return raw ? (JSON.parse(raw) as Record<string, RoutineItem[]>) : {};
    } catch {
      return {};
    }
  });
  const [dailyLogs, setDailyLogs] = useState<Record<string, DailyLog>>({});
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingItem, setEditingItem] = useState<RoutineItem | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const [newItem, setNewItem] = useState<Partial<RoutineItem>>({
    time: '08:00',
    activity: '',
    category: 'dinacharya',
  });

  useEffect(() => {
    try {
      localStorage.setItem(PLANNER_STORAGE_KEY, JSON.stringify(routine));
    } catch (error) {
      console.error('Failed to persist planner routine:', error);
    }
  }, [routine]);

  useEffect(() => {
    loadData();
  }, [currentDate]);

  const loadData = async () => {
    // Seed the day's routine (client-side planner).
    const dateKey = format(currentDate, 'yyyy-MM-dd');
    if (!routine[dateKey]) {
      setRoutine(prev => ({
        ...prev,
        [dateKey]: DEFAULT_ROUTINE.map(item => ({ ...item, id: `${dateKey}-${item.id}` })),
      }));
    }

    // Real wellness stats from the tracking API.
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/tracking/daily-log?limit=90', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        const map: Record<string, DailyLog> = {};
        for (const log of data.daily_logs || []) {
          map[String(log.log_date).slice(0, 10)] = log;
        }
        setDailyLogs(map);
      }
    } catch (error) {
      console.error('Failed to fetch daily logs:', error);
    }
  };

  const dateKey = format(currentDate, 'yyyy-MM-dd');
  const todaysRoutine = routine[dateKey] || [];
  const todaysLog = dailyLogs[dateKey];

  const completedCount = todaysRoutine.filter(r => r.completed).length;
  const totalCount = todaysRoutine.length;
  const progress = totalCount > 0 ? (completedCount / totalCount) * 100 : 0;

  const toggleComplete = (itemId: string) => {
    setRoutine(prev => ({
      ...prev,
      [dateKey]: prev[dateKey]?.map(item =>
        item.id === itemId ? { ...item, completed: !item.completed } : item
      ) || [],
    }));
  };

  const handleAddItem = () => {
    const activity = newItem.activity?.trim();
    if (!activity) return;
    const item: RoutineItem = {
      id: `${dateKey}-${Date.now()}`,
      time: newItem.time || '08:00',
      activity,
      category: newItem.category as RoutineItem['category'],
      completed: false,
    };
    setRoutine(prev => ({
      ...prev,
      [dateKey]: [...(prev[dateKey] || []), item].sort((a, b) => a.time.localeCompare(b.time)),
    }));
    setNewItem({ time: '08:00', activity: '', category: 'dinacharya' });
    setShowAddModal(false);
  };

  const handleEditItem = (item: RoutineItem) => {
    setEditingItem(item);
    setNewItem({ time: item.time, activity: item.activity, category: item.category });
    setShowAddModal(true);
  };

  const handleUpdateItem = () => {
    if (!editingItem || !newItem.activity?.trim()) return;
    setRoutine(prev => ({
      ...prev,
      [dateKey]: prev[dateKey]?.map(item =>
        item.id === editingItem.id ? { ...item, ...newItem } : item
      ) || [],
    }));
    setEditingItem(null);
    setNewItem({ time: '08:00', activity: '', category: 'dinacharya' });
    setShowAddModal(false);
  };

  const handleDeleteItem = (itemId: string) => {
    setRoutine(prev => ({
      ...prev,
      [dateKey]: prev[dateKey]?.filter(item => item.id !== itemId) || [],
    }));
  };

  const prevDay = () => setCurrentDate(addDays(currentDate, -1));
  const nextDay = () => setCurrentDate(addDays(currentDate, 1));
  const goToToday = () => setCurrentDate(new Date());

  const weekStart = startOfWeek(currentDate, { weekStartsOn: 1 });
  const weekEnd = endOfWeek(currentDate, { weekStartsOn: 1 });
  const weekDays = Array.from({ length: 7 }, (_, i) => addDays(weekStart, i));

  const getCategoryColor = (category: string) => {
    return CATEGORIES[category as keyof typeof CATEGORIES]?.color || 'sage';
  };

  return (
    <div className="min-h-screen bg-sage-50">
      {/* Header */}
      <header className="bg-white border-b border-sage-100 sticky top-0 z-30">
        <div className="container-main px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <Button variant="ghost" size="sm" onClick={prevDay} aria-label="Previous day">
                  <ChevronLeft className="w-5 h-5" />
                </Button>
                <div className="text-center">
                  <p className="font-display text-xl font-bold text-sage-900">
                    {format(currentDate, 'EEEE, MMMM d')}
                  </p>
                  <p className="text-sm text-sage-500">{format(currentDate, 'yyyy')}</p>
                </div>
                <Button variant="ghost" size="sm" onClick={nextDay} aria-label="Next day">
                  <ChevronRight className="w-5 h-5" />
                </Button>
              </div>
              <div className="flex items-center gap-2">
                <Button variant="secondary" size="sm" onClick={goToToday}>
                  <CalendarCheck className="w-4 h-4 mr-1" />
                  Today
                </Button>
                <Button variant="ghost" size="sm" aria-label="Calendar">
                  <Calendar className="w-5 h-5" />
                </Button>
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className="container-main px-4 py-6">
        {/* Progress Bar */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-6"
        >
          <Card variant="elevated" padding="lg">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="font-semibold text-sage-900">Today's Progress</h2>
                <p className="text-sm text-sage-500">{completedCount} of {totalCount} activities completed</p>
              </div>
              <div className="text-3xl font-bold text-ayurveda-600">{Math.round(progress)}%</div>
            </div>
            <div className="h-3 bg-sage-200 rounded-full overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.8, ease: 'easeOut' }}
                className="h-full bg-gradient-to-r from-ayurveda-500 to-dosha-kapha rounded-full"
              />
            </div>
            <div className="flex justify-between mt-2 text-xs text-sage-500">
              <span>0%</span>
              <span>50%</span>
              <span>100%</span>
            </div>
          </Card>
        </motion.div>

        {/* Quick Stats */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6"
        >
          <StatCard
            label="Sleep"
            value={todaysLog?.sleep_hours ? `${todaysLog.sleep_hours}h` : '--'}
            icon={Moon}
            color="vata"
            quality={todaysLog?.sleep_quality}
          />
          <StatCard
            label="Water"
            value={todaysLog?.hydration_ml ? `${(todaysLog.hydration_ml / 1000).toFixed(1)}L` : '--'}
            icon={Droplet}
            color="kapha"
          />
          <StatCard
            label="Exercise"
            value={todaysLog?.exercise_minutes ? `${todaysLog.exercise_minutes}min` : '--'}
            icon={Dumbbell}
            color="vata"
          />
          <StatCard
            label="Mood"
            value={todaysLog?.mood || '--'}
            icon={Sparkles}
            color="pitta"
          />
        </motion.div>

        {/* Main Content */}
        <div className="grid lg:grid-cols-3 gap-6">
          {/* Left Column - Routine Timeline */}
          <div className="lg:col-span-2 space-y-6">
            {/* Routine Timeline */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-2xl border border-sage-200 overflow-hidden"
            >
              <div className="p-4 border-b border-sage-100 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-ayurveda-100 flex items-center justify-center">
                    <Sparkles className="w-5 h-5 text-ayurveda-600" />
                  </div>
                  <div>
                    <h2 className="font-semibold text-sage-900">Today's Dinacharya</h2>
                    <p className="text-sm text-sage-500">{completedCount}/{totalCount} completed</p>
                  </div>
                </div>
                <Button variant="primary" size="sm" onClick={() => setShowAddModal(true)}>
                  <Plus className="w-4 h-4 mr-1" />
                  Add Activity
                </Button>
              </div>

              <div className="divide-y divide-sage-100">
                {todaysRoutine.length === 0 ? (
                  <div className="p-12 text-center">
                    <Sparkles className="w-12 h-12 mx-auto mb-3 text-sage-300" />
                    <p className="text-sage-600">No activities scheduled</p>
                    <Button variant="primary" size="sm" className="mt-3" onClick={() => setShowAddModal(true)}>
                      Add Your First Activity
                    </Button>
                  </div>
                ) : (
                  todaysRoutine.map((item, index) => (
                    <RoutineItemCard
                      key={item.id}
                      item={item}
                      index={index}
                      onToggle={() => toggleComplete(item.id)}
                      onEdit={() => handleEditItem(item)}
                      onDelete={() => handleDeleteItem(item.id)}
                    />
                  ))
                )}
              </div>
            </motion.div>

            {/* Quick Log Section */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-white rounded-2xl border border-sage-200 p-5"
            >
              <h3 className="font-semibold text-sage-900 mb-4 flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-ayurveda-600" />
                Quick Log
              </h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {[
                  { label: 'Sleep', icon: Moon, color: 'vata', fields: ['hours', 'quality'] },
                  { label: 'Water', icon: Droplet, color: 'kapha', fields: ['ml'] },
                  { label: 'Exercise', icon: Dumbbell, color: 'vata', fields: ['minutes', 'type'] },
                  { label: 'Mood', icon: Sparkles, color: 'pitta', fields: ['mood', 'energy'] },
                ].map((stat) => (
                  <QuickLogCard
                    key={stat.label}
                    label={stat.label}
                    icon={stat.icon}
                    color={stat.color}
                    currentValue={todaysLog?.[stat.fields[0] as keyof DailyLog]}
                    onLog={() => { /* Open detailed log modal */ }}
                  />
                ))}
              </div>
            </motion.div>
          </div>

          {/* Right Column - Insights & Weekly View */}
          <div className="space-y-6">
            {/* Weekly Overview */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-2xl border border-sage-200"
            >
              <div className="p-4 border-b border-sage-100 flex items-center justify-between">
                <h3 className="font-semibold text-sage-900">Weekly Overview</h3>
                <Badge variant="outline" size="sm">
                  {format(weekStart, 'MMM d')} - {format(weekEnd, 'MMM d, yyyy')}
                </Badge>
              </div>
              <div className="p-4">
                <div className="grid grid-cols-7 gap-2">
                  {weekDays.map((day, i) => {
                    const isToday = isSameDay(day, new Date());
                    const isCurrentMonth = day.getMonth() === currentDate.getMonth();
                    const dayKey = format(day, 'yyyy-MM-dd');
                    const dayLog = dailyLogs[dayKey];
                    const dayRoutine = routine[dayKey] || [];
                    const dayCompleted = dayRoutine.filter(r => r.completed).length;
                    const dayTotal = dayRoutine.length;
                    const dayProgress = dayTotal > 0 ? (dayCompleted / dayTotal) * 100 : 0;

                    return (
                      <motion.div
                        key={dayKey}
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ delay: i * 0.05 }}
                        className={clsx(
                          'relative p-3 rounded-xl text-center transition-all',
                          isToday ? 'bg-ayurveda-50 ring-2 ring-ayurveda-500' : 'hover:bg-sage-50',
                          !isCurrentMonth && 'text-sage-300'
                        )}
                      >
                        <p className="text-xs font-medium text-sage-500 mb-1">
                          {format(day, 'EEE')}
                        </p>
                        <p className={clsx(
                          'text-2xl font-bold',
                          isToday ? 'text-ayurveda-600' : 'text-sage-900'
                        )}>
                          {format(day, 'd')}
                        </p>
                        {dayTotal > 0 && (
                          <div className="mt-2 h-1.5 bg-sage-200 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-gradient-to-r from-ayurveda-500 to-dosha-kapha rounded-full"
                              style={{ width: `${dayProgress}%` }}
                            />
                          </div>
                        )}
                        {dayCompleted > 0 && (
                          <p className="text-xs text-green-600 mt-1">
                            {dayCompleted}/{dayTotal} ✓
                          </p>
                        )}
                      </motion.div>
                    );
                  })}
                </div>
              </div>
            </motion.div>

            {/* Weekly Stats */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-white rounded-2xl border border-sage-200 p-5"
            >
              <h3 className="font-semibold text-sage-900 mb-4">This Week</h3>
              <div className="grid grid-cols-2 gap-4">
                <WeekStat label="Avg Sleep" value="7.2h" icon={Moon} color="vata" trend="+0.3h" />
                <WeekStat label="Total Water" value="14.2L" icon={Droplet} color="kapha" trend="+1.2L" />
                <WeekStat label="Total Exercise" value="210min" icon={Dumbbell} color="vata" trend="+30min" />
                <WeekStat label="Avg Mood" value="Good" icon={Sparkles} color="pitta" trend="↑" />
              </div>
            </motion.div>

            {/* Upcoming Reminders */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-white rounded-2xl border border-sage-200"
            >
              <div className="p-4 border-b border-sage-100 flex items-center justify-between">
                <h3 className="font-semibold text-sage-900 flex items-center gap-2">
                  <Bell className="w-5 h-5 text-ayurveda-600" />
                  Upcoming Reminders
                </h3>
                <Button variant="ghost" size="sm">View All</Button>
              </div>
              <div className="p-4 space-y-3">
                {[
                  { time: '06:00', label: 'Wake up & tongue scraping', icon: Sun },
                  { time: '06:30', label: 'Abhyanga with sesame oil', icon: Sparkles },
                  { time: '07:00', label: 'Yoga & Pranayama', icon: Dumbbell },
                  { time: '08:00', label: 'Breakfast', icon: Utensils },
                ].map((reminder, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="flex items-center gap-3 p-3 bg-sage-50 rounded-xl"
                  >
                    <div className="w-10 h-10 rounded-lg bg-ayurveda-100 flex items-center justify-center">
                      <reminder.icon className="w-5 h-5 text-ayurveda-600" />
                    </div>
                    <div className="flex-1">
                      <p className="font-medium text-sage-900">{reminder.label}</p>
                      <p className="text-sm text-sage-500">Daily at {reminder.time}</p>
                    </div>
                    <Badge variant="outline" size="sm">Daily</Badge>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          </div>
        </div>
      </main>

      {/* Add/Edit Modal */}
      <Modal isOpen={showAddModal} onClose={() => { setShowAddModal(false); setEditingItem(null); setNewItem({ time: '08:00', activity: '', category: 'dinacharya' }); }}>
        <div className="space-y-4">
          <h3 className="text-lg font-semibold text-sage-900">
            {editingItem ? 'Edit Activity' : 'Add New Activity'}
          </h3>

          <div className="space-y-2">
            <label className="label">Time</label>
            <Input
              type="time"
              value={newItem.time || ''}
              onChange={(e) => setNewItem(prev => ({ ...prev, time: e.target.value }))}
              required
            />
          </div>

          <div className="space-y-2">
            <label className="label">Activity</label>
            <Input
              type="text"
              value={newItem.activity || ''}
              onChange={(e) => setNewItem(prev => ({ ...prev, activity: e.target.value }))}
              placeholder="e.g., Morning meditation, Herbal tea"
              required
            />
          </div>

          <div className="space-y-2">
            <label className="label">Category</label>
            <select
              value={newItem.category || 'dinacharya'}
              onChange={(e) => setNewItem(prev => ({ ...prev, category: e.target.value as RoutineItem['category'] }))}
              className="input w-full"
            >
              {Object.entries(CATEGORIES).map(([key, value]) => (
                <option key={key} value={key}>{value.label}</option>
              ))}
            </select>
          </div>

          <div className="flex gap-3 pt-4">
            <Button variant="secondary" className="flex-1" onClick={() => { setShowAddModal(false); setEditingItem(null); setNewItem({ time: '08:00', activity: '', category: 'dinacharya' }); }}>
              Cancel
            </Button>
            <Button
              variant="primary"
              className="flex-1"
              onClick={editingItem ? handleUpdateItem : handleAddItem}
            >
              {editingItem ? 'Update' : 'Add Activity'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

// Helper Components
function StatCard({ label, value, icon: Icon, color, quality }: any) {
  return (
    <Card variant="elevated" padding="md" className="text-center">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center mx-auto mb-2`} style={{ backgroundColor: `var(--${color}-100)` }}>
        <Icon className="w-5 h-5" style={{ color: `var(--${color}-600)` }} />
      </div>
      <p className="text-2xl font-bold text-sage-900">{value}</p>
      <p className="text-sm text-sage-500 mt-1">{label}</p>
      {quality && <Badge variant="secondary" size="sm" className="mt-2">{quality}</Badge>}
    </Card>
  );
}

function RoutineItemCard({ item, index, onToggle, onEdit, onDelete }: any) {
  const categoryInfo = CATEGORIES[item.category as keyof typeof CATEGORIES];
  const Icon = categoryInfo.icon;
  const color = categoryInfo.color;

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.03 }}
      className="p-4 hover:bg-sage-50 transition-colors group"
    >
      <div className="flex items-start gap-4">
        <div className="flex-shrink-0 w-20 text-center">
          <p className="text-sm font-mono font-medium text-sage-900">{item.time}</p>
          <p className="text-xs text-sage-400 mt-0.5">{item.completed ? 'Completed' : 'Pending'}</p>
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3">
            <div className={`relative w-8 h-8 rounded-lg flex items-center justify-center`}>
              <Icon className="w-4 h-4" style={{ color: `var(--${color}-600)` }} />
              <div className="absolute inset-0" style={{ backgroundColor: `var(--${color}-100)` }} />
            </div>
            <div className="flex-1 min-w-0">
              <p className={clsx('font-medium text-sage-900', item.completed && 'line-through text-sage-400')}>{item.activity}</p>
              <p className="text-xs text-sage-500 capitalize">{categoryInfo.label}</p>
            </div>
            <Button
              variant={item.completed ? 'secondary' : 'ghost'}
              size="sm"
              className={clsx('w-20', item.completed ? 'bg-green-100 text-green-700' : '')}
              onClick={onToggle}
            >
              {item.completed ? <CheckCircle className="w-4 h-4 text-green-600" /> : 'Mark Done'}
            </Button>
          </div>

          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <Button variant="ghost" size="sm" className="p-1" onClick={onEdit} aria-label="Edit">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5M11 5a2 2 0 012-2h2a2 2 0 012 2v2m-2 2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2m0-6a2 2 0 012-2h2a2 2 0 012 2"/></svg>
            </Button>
            <Button variant="ghost" size="sm" className="p-1 text-red-500 hover:bg-red-50" onClick={onDelete} aria-label="Delete">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
            </Button>
          </div>
        </div>
        </div>
      </motion.div>
    );
  }

function QuickLogCard({ label, icon: Icon, color, currentValue, onLog }: any) {
  return (
    <Card variant="outlined" padding="md" className="text-center">
      <Icon className="w-6 h-6 mx-auto mb-2" style={{ color: `var(--${color}-600)` }} />
      <p className="text-2xl font-bold text-sage-900">{currentValue ?? '--'}</p>
      <p className="text-sm text-sage-500 mt-1">{label}</p>
      <Button variant="ghost" size="sm" className="w-full mt-2" onClick={onLog}>
        Log
      </Button>
    </Card>
  );
}

function WeekStat({ label, value, icon: Icon, color, trend }: any) {
  return (
    <div className="p-3 bg-sage-50 rounded-xl">
      <div className="flex items-center justify-between mb-2">
        <Icon className="w-5 h-5" style={{ color: `var(--${color}-600)` }} />
        <span className="text-xs text-sage-500">{trend}</span>
      </div>
      <p className="text-2xl font-bold text-sage-900">{value}</p>
      <p className="text-xs text-sage-500">{label}</p>
    </div>
  );
}

function Modal({ isOpen, onClose, children }: any) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50" onClick={onClose} />
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        className="bg-white rounded-2xl shadow-xl max-w-md w-full p-6"
      >
        {children}
      </motion.div>
    </div>
  );
}