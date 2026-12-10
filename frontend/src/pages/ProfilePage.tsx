'use client';

import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { User, Heart, Leaf, Shield, Settings, Camera, Edit, X, AlertCircle, Weight, Ruler, Droplet, Brain, Flame, Zap, Moon, Target, Utensils, Dumbbell, Plus } from 'lucide-react';
import { clsx } from 'clsx';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Badge } from '../components/ui/Badge';
import { Avatar } from '../components/ui/Avatar';
import { Modal } from '../components/ui/Modal';
import { toast } from 'react-hot-toast';
import { tileBg, tileInk } from '../lib/palette';

/**
 * Reads a response body as JSON without ever throwing: empty or non-JSON
 * bodies resolve to null so callers can surface a status-based error.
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

/** Prefers the backend's own message when building an error string. */
function apiErrorMessage(response: Response, data: any, fallback: string): string {
  if (data && typeof data.message === 'string' && data.message) return data.message;
  if (data && typeof data.error === 'string' && data.error) return data.error;
  if (!data) return `${fallback}: the server returned an empty or invalid response (HTTP ${response.status})`;
  return `${fallback} (HTTP ${response.status})`;
}

interface HealthProfile {
  date_of_birth: string | null;
  gender: string | null;
  height_cm: number | null;
  weight_kg: number | null;
  blood_type: string | null;
  prakriti_vata: number;
  prakriti_pitta: number;
  prakriti_kapha: number;
  prakriti_type: string;
  vikriti_vata: number;
  vikriti_pitta: number;
  vikriti_kapha: number;
  vikriti_type: string;
  agni_type: string;
  koshtha_type: string;
  sleep_hours: number | null;
  sleep_quality: string | null;
  exercise_frequency: string | null;
  exercise_types: string[] | null;
  stress_level: string | null;
  diet_type: string | null;
  meal_timing: string | null;
  digestion_quality: string | null;
  bowel_movements_per_day: number | null;
  urine_color: string | null;
  tongue_coating: string | null;
}

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [activeTab, setActiveTab] = useState<'profile' | 'health' | 'conditions' | 'preferences' | 'security'>('profile');
  const [isEditing, setIsEditing] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [healthProfile, setHealthProfile] = useState<HealthProfile | null>(null);
  const [profileImage, setProfileImage] = useState<string | null>(null);
  const [accountInfo, setAccountInfo] = useState<{ created_at: string | null; last_login: string | null } | null>(null);

  const tabs = [
    { id: 'profile', label: 'Profile', icon: User },
    { id: 'health', label: 'Health Profile', icon: Heart },
    { id: 'conditions', label: 'Conditions', icon: AlertCircle },
    { id: 'preferences', label: 'Preferences', icon: Settings },
    { id: 'security', label: 'Security', icon: Shield },
  ] as const;

  useEffect(() => {
    fetchHealthProfile();
    fetchAccountInfo();
  }, []);

  const fetchHealthProfile = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me/health-profile', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('Failed to load health profile');
      const data = await res.json();
      const p = data.health_profile;
      if (!p) {
        setHealthProfile(null);
        return;
      }
      // The API nests dosha/lifestyle fields; flatten to the shape this page uses.
      setHealthProfile({
        date_of_birth: p.date_of_birth ? p.date_of_birth.slice(0, 10) : null,
        gender: p.gender,
        height_cm: p.height_cm,
        weight_kg: p.weight_kg,
        blood_type: p.blood_type,
        prakriti_vata: p.prakriti?.vata ?? 0,
        prakriti_pitta: p.prakriti?.pitta ?? 0,
        prakriti_kapha: p.prakriti?.kapha ?? 0,
        prakriti_type: p.prakriti?.type ?? '',
        vikriti_vata: p.vikriti?.vata ?? 0,
        vikriti_pitta: p.vikriti?.pitta ?? 0,
        vikriti_kapha: p.vikriti?.kapha ?? 0,
        vikriti_type: p.vikriti?.primary_imbalance ?? '',
        agni_type: p.agni_type ?? '',
        koshtha_type: p.koshtha_type ?? '',
        sleep_hours: p.lifestyle?.sleep_hours ?? null,
        sleep_quality: p.lifestyle?.sleep_quality ?? null,
        exercise_frequency: p.lifestyle?.exercise_frequency ?? null,
        exercise_types: p.lifestyle?.exercise_types ?? null,
        stress_level: p.lifestyle?.stress_level ?? null,
        diet_type: p.lifestyle?.diet_type ?? null,
        meal_timing: p.lifestyle?.meal_timing ?? null,
        digestion_quality: p.lifestyle?.digestion_quality ?? null,
        bowel_movements_per_day: p.lifestyle?.bowel_movements_per_day ?? null,
        urine_color: p.lifestyle?.urine_color ?? null,
        tongue_coating: p.lifestyle?.tongue_coating ?? null,
      });
    } catch (error) {
      console.error('Failed to fetch health profile:', error);
      setHealthProfile(null);
    }
  };

  const fetchAccountInfo = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me', {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await readJson(res);
      if (res.ok && data && data.user) {
        setAccountInfo({
          created_at: data.user.created_at ?? null,
          last_login: data.user.last_login ?? null,
        });
      }
    } catch (error) {
      console.error('Failed to fetch account info:', error);
    }
  };

  const handleSaveProfile = async (data: { name: string }) => {
    const name = data.name.trim();
    if (!name) {
      toast.error('Name cannot be empty');
      return;
    }
    setIsLoading(true);
    try {
      // UserUpdate accepts `name` — persist it for real.
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ name }),
      });
      const body = await readJson(res);
      if (!res.ok) throw new Error(apiErrorMessage(res, body, 'Failed to update profile'));
      toast.success('Profile updated successfully!');
      setIsEditing(false);
      await refreshUser();
    } catch (error) {
      // Keep the form open so the user's edits are not lost.
      toast.error(error instanceof Error ? error.message : 'Failed to update profile');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveHealth = async (data: Record<string, string | number | null>) => {
    setIsLoading(true);
    try {
      // Only send fields HealthProfileUpdate accepts, skipping blanks so an
      // empty input cannot fail server-side validation.
      const payload: Record<string, unknown> = {};
      const numericFields = new Set(['sleep_hours', 'bowel_movements_per_day']);
      for (const [key, value] of Object.entries(data)) {
        if (value === '' || value === null || value === undefined) continue;
        if (typeof value === 'number') {
          payload[key] = value;
        } else if (numericFields.has(key)) {
          const parsed = Number(value);
          if (!Number.isFinite(parsed)) continue;
          payload[key] = key === 'bowel_movements_per_day' ? Math.round(parsed) : parsed;
        } else {
          payload[key] = value;
        }
      }
      if (Object.keys(payload).length === 0) {
        toast('No changes to save');
        return;
      }
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me/health-profile', {
        method: healthProfile ? 'PATCH' : 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });
      const body = await readJson(res);
      if (!res.ok) throw new Error(apiErrorMessage(res, body, 'Failed to update health profile'));
      toast.success('Health profile updated!');
      setIsEditing(false);
      await fetchHealthProfile();
    } catch (error) {
      // Keep the edit form open so nothing the user typed is lost.
      toast.error(error instanceof Error ? error.message : 'Failed to update health profile');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-sage-50">
      <div className="container-main max-w-5xl mx-auto px-4 py-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-sage-900">My Profile</h1>
              <p className="text-sage-600 mt-1">Manage your personal information and wellness profile</p>
            </div>
          </div>
        </motion.div>

        {/* Tabs */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-6"
        >
          <div className="flex flex-wrap gap-2 border-b border-sage-200 pb-2">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={clsx(
                  'flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium transition-all',
                  activeTab === tab.id
                    ? 'bg-ayurveda-500 text-white'
                    : 'text-sage-600 hover:bg-sage-50 hover:text-sage-900'
                )}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
              </button>
            ))}
          </div>
        </motion.div>

        {/* Tab Content */}
        <AnimatePresence mode="wait">
          {activeTab === 'profile' && (
            <motion.div key="profile" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}>
              <ProfileTab user={user} isEditing={isEditing} onEdit={() => setIsEditing(true)} onSave={handleSaveProfile} onCancel={() => setIsEditing(false)} profileImage={profileImage} onImageChange={setProfileImage} accountInfo={accountInfo} isLoading={isLoading} />
            </motion.div>
          )}
          {activeTab === 'health' && (
            <motion.div key="health" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}>
              <HealthTab key={healthProfile ? 'health-loaded' : 'health-loading'} healthProfile={healthProfile} isEditing={isEditing} onEdit={() => setIsEditing(true)} onSave={handleSaveHealth} onCancel={() => setIsEditing(false)} isLoading={isLoading} />
            </motion.div>
          )}
          {activeTab === 'conditions' && (
            <motion.div key="conditions" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}>
              <ConditionsTab />
            </motion.div>
          )}
          {activeTab === 'preferences' && (
            <motion.div key="preferences" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}>
              <PreferencesTab />
            </motion.div>
          )}
          {activeTab === 'security' && (
            <motion.div key="security" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}>
              <SecurityTab />
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

// Profile Tab Component
function ProfileTab({ user, isEditing, onEdit, onSave, onCancel, profileImage, onImageChange, accountInfo, isLoading }: any) {
  // Only name/email are editable: UserUpdate (PATCH /api/users/me) has no
  // phone/location/bio fields, so those controls were removed rather than
  // left to silently discard edits.
  const [formData, setFormData] = useState({
    name: user?.name || '',
    email: user?.email || '',
  });

  return (
    <div className="space-y-6">
      {/* Profile Header */}
      <Card variant="elevated" padding="lg">
        <div className="flex flex-col lg:flex-row lg:items-center gap-8">
          <div className="flex items-center gap-6">
            <div className="relative">
              <Avatar
                size="xl"
                src={profileImage}
                alt={user?.name}
                fallback={user?.name?.charAt(0).toUpperCase() || 'U'}
              />
              {isEditing && (
                <label className="absolute bottom-0 right-0 cursor-pointer">
                  <input type="file" accept="image/*" className="sr-only" onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) {
                      const reader = new FileReader();
                      reader.onload = () => onImageChange(reader.result as string);
                      reader.readAsDataURL(file);
                    }
                  }} />
                  <div className="w-8 h-8 rounded-full bg-ayurveda-500 flex items-center justify-center text-white">
                    <Camera className="w-4 h-4" />
                  </div>
                </label>
              )}
            </div>
            <div className="flex-1">
              {isEditing ? (
                <div className="space-y-4">
                  <Input
                    label="Full Name"
                    value={formData.name}
                    onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                  />
                  <Input
                    label="Email"
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData(prev => ({ ...prev, email: e.target.value }))}
                    disabled
                  />
                </div>
              ) : (
                <div className="space-y-3">
                  <h2 className="text-2xl font-bold text-sage-900">{user?.name}</h2>
                  <p className="text-sage-600">{user?.email}</p>
                </div>
              )}
            </div>
          </div>
          <div className="flex gap-3 pt-4 lg:pt-0 lg:self-start">
            {isEditing ? (
              <>
                <Button variant="secondary" onClick={onCancel}>Cancel</Button>
                <Button onClick={() => onSave(formData)} loading={isLoading}>Save Changes</Button>
              </>
            ) : (
              <Button variant="primary" onClick={onEdit}>
                <Edit className="w-4 h-4 mr-2" />
                Edit Profile
              </Button>
            )}
          </div>
        </div>
      </Card>

      {/* Account Info */}
      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-4 flex items-center gap-2">
          <Shield className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Account Information
        </h3>
        <div className="grid sm:grid-cols-2 gap-4">
          <div className="space-y-1">
            <p className="text-xs text-sage-500">Member Since</p>
            <p className="font-medium text-sage-900">
              {accountInfo?.created_at
                ? new Date(accountInfo.created_at).toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
                : '—'}
            </p>
          </div>
          <div className="space-y-1">
            <p className="text-xs text-sage-500">Role</p>
            <Badge variant="secondary">{user?.role || 'patient'}</Badge>
          </div>
          <div className="space-y-1">
            <p className="text-xs text-sage-500">Email Verified</p>
            <Badge variant={user?.email_verified ? 'success' : 'warning'}>
              {user?.email_verified ? 'Verified' : 'Pending'}
            </Badge>
          </div>
          <div className="space-y-1">
            <p className="text-xs text-sage-500">Last Login</p>
            <p className="font-medium text-sage-900">
              {!accountInfo
                ? '—'
                : accountInfo.last_login
                  ? new Date(accountInfo.last_login).toLocaleString('en-US', {
                      month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit',
                    })
                  : 'Never'}
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}

// Health Tab Component
function HealthTab({ healthProfile, isEditing, onEdit, onSave, onCancel, isLoading }: any) {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    date_of_birth: healthProfile?.date_of_birth || '',
    gender: healthProfile?.gender || '',
    height_cm: healthProfile?.height_cm || '',
    weight_kg: healthProfile?.weight_kg || '',
    blood_type: healthProfile?.blood_type || '',
    sleep_hours: healthProfile?.sleep_hours || '',
    sleep_quality: healthProfile?.sleep_quality || '',
    exercise_frequency: healthProfile?.exercise_frequency || '',
    stress_level: healthProfile?.stress_level || '',
    diet_type: healthProfile?.diet_type || '',
    digestion_quality: healthProfile?.digestion_quality || '',
    bowel_movements_per_day: healthProfile?.bowel_movements_per_day || '',
    urine_color: healthProfile?.urine_color || '',
    tongue_coating: healthProfile?.tongue_coating || '',
  });

  if (!healthProfile) {
    return (
      <Card variant="elevated" padding="lg" className="text-center">
        <div className="w-16 h-16 rounded-full bg-sage-100 flex items-center justify-center mx-auto mb-4">
          <Heart className="w-8 h-8 text-sage-400" />
        </div>
        <h3 className="text-xl font-semibold text-sage-900 mb-2">Health Profile Not Found</h3>
        <p className="text-sage-600 mb-4">Complete your onboarding to set up your health profile.</p>
        <Button onClick={() => navigate('/onboarding')}>Complete Onboarding</Button>
      </Card>
    );
  }

  const bmi = healthProfile.height_cm && healthProfile.weight_kg
    ? (healthProfile.weight_kg / ((healthProfile.height_cm / 100) ** 2)).toFixed(1)
    : null;

  return (
    <div className="space-y-6">
      {/* Dosha Overview */}
      <Card variant="elevated" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <Brain className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Ayurvedic Constitution
        </h3>

        <div className="grid grid-cols-2 gap-6 mb-8">
          {/* Prakriti */}
          <div>
            <h4 className="font-medium text-sage-900 mb-4 flex items-center gap-2">
              <Brain className="w-5 h-5 text-dosha-vata" />
              Prakriti (Constitution)
            </h4>
            <div className="grid grid-cols-3 gap-4">
              {[
                { key: 'vata', label: 'Vata', color: 'dosha-vata', icon: Zap, percent: healthProfile.prakriti_vata },
                { key: 'pitta', label: 'Pitta', color: 'dosha-pitta', icon: Flame, percent: healthProfile.prakriti_pitta },
                { key: 'kapha', label: 'Kapha', color: 'dosha-kapha', icon: Droplet, percent: healthProfile.prakriti_kapha },
              ].map(({ key, label, color, icon: Icon, percent }) => (
                <div key={key} className={`p-4 rounded-xl text-center ${healthProfile.prakriti_type === key ? `bg-${color}/10 border-2 border-${color}` : 'bg-card border border-sage-200'}`}>
                  <div className="w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-2" style={{ backgroundColor: `var(--${color})` }}>
                    <Icon className="w-6 h-6 text-on" />
                  </div>
                  <div className="text-2xl font-bold text-sage-900">{percent}%</div>
                  <div className="text-sm font-medium text-sage-700">{label}</div>
                  {healthProfile.prakriti_type === key && <Badge variant={key as any} className="mt-2">Dominant</Badge>}
                </div>
              ))}
            </div>
          </div>

          {/* Vikriti */}
          <div>
            <h4 className="font-medium text-sage-900 mb-4 flex items-center gap-2">
              <Target className="w-5 h-5 text-dosha-pitta" />
              Vikriti (Current Imbalance)
            </h4>
            <div className="grid grid-cols-3 gap-4">
              {[
                { key: 'vata', label: 'Vata', color: 'dosha-vata', icon: Zap, percent: healthProfile.vikriti_vata },
                { key: 'pitta', label: 'Pitta', color: 'dosha-pitta', icon: Flame, percent: healthProfile.vikriti_pitta },
                { key: 'kapha', label: 'Kapha', color: 'dosha-kapha', icon: Droplet, percent: healthProfile.vikriti_kapha },
              ].map(({ key, label, color, icon: Icon, percent }) => (
                <div key={key} className={`p-4 rounded-xl text-center ${healthProfile.vikriti_type === key ? `bg-${color}/10 border-2 border-${color}` : 'bg-card border border-sage-200'}`}>
                  <div className="w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-2" style={{ backgroundColor: `var(--${color})` }}>
                    <Icon className="w-6 h-6 text-on" />
                  </div>
                  <div className="text-2xl font-bold text-sage-900">{percent}%</div>
                  <div className="text-sm font-medium text-sage-700">{label}</div>
                  {healthProfile.vikriti_type === key && <Badge variant="error" className="mt-2">Primary Imbalance</Badge>}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Digestive Profile */}
        <div className="grid grid-cols-2 gap-4 mb-6">
          <div className="p-4 bg-sage-50 rounded-xl">
            <h5 className="font-medium text-sage-900 mb-2">Agni (Digestive Fire)</h5>
            <p className="text-sage-700 capitalize">{healthProfile.agni_type}</p>
          </div>
          <div className="p-4 bg-sage-50 rounded-xl">
            <h5 className="font-medium text-sage-900 mb-2">Koshtha (Bowel Nature)</h5>
            <p className="text-sage-700 capitalize">{healthProfile.koshtha_type}</p>
          </div>
        </div>
      </Card>

      {/* Physical Stats */}
      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
          <Ruler className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
          Physical Statistics
        </h3>
        <div className="grid sm:grid-cols-4 gap-4">
          <StatCard label="Height" value={`${healthProfile.height_cm} cm`} icon={Ruler} color="vata" />
          <StatCard label="Weight" value={`${healthProfile.weight_kg} kg`} icon={Weight} color="kapha" />
          <StatCard label="BMI" value={bmi ? `${bmi}` : '--'} icon={Weight} color="ayurveda" />
          <StatCard label="Blood Type" value={healthProfile.blood_type || '--'} icon={Droplet} color="pitta" />
        </div>
      </Card>

      {/* Lifestyle Form */}
      {isEditing ? (
        <form onSubmit={(e) => { e.preventDefault(); onSave(formData); }} className="space-y-6">
          <Card variant="outlined" padding="lg">
            <div className="flex items-center justify-between mb-6">
              <h3 className="font-semibold text-sage-900 flex items-center gap-2">
                <Utensils className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
                Lifestyle & Habits
              </h3>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              <Input label="Sleep Hours" type="number" step="0.5" min="0" max="24"
                value={formData.sleep_hours} onChange={(e) => setFormData(prev => ({ ...prev, sleep_hours: e.target.value }))} />
              <Select label="Sleep Quality"
                value={formData.sleep_quality}
                onChange={(e) => setFormData(prev => ({ ...prev, sleep_quality: e.target.value }))}>
                <option value="poor">Poor</option>
                <option value="fair">Fair</option>
                <option value="good">Good</option>
                <option value="excellent">Excellent</option>
              </Select>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              <Select label="Exercise Frequency"
                value={formData.exercise_frequency}
                onChange={(e) => setFormData(prev => ({ ...prev, exercise_frequency: e.target.value }))}>
                <option value="none">None</option>
                <option value="occasional">Occasional (1-2/week)</option>
                <option value="regular">Regular (3-4/week)</option>
                <option value="intense">Intense (5+/week)</option>
              </Select>
              <Select label="Stress Level"
                value={formData.stress_level}
                onChange={(e) => setFormData(prev => ({ ...prev, stress_level: e.target.value }))}>
                <option value="low">Low</option>
                <option value="moderate">Moderate</option>
                <option value="high">High</option>
                <option value="very-high">Very High</option>
              </Select>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              <Select label="Diet Type"
                value={formData.diet_type}
                onChange={(e) => setFormData(prev => ({ ...prev, diet_type: e.target.value }))}>
                <option value="vegetarian">Vegetarian</option>
                <option value="vegan">Vegan</option>
                <option value="omnivore">Omnivore</option>
                <option value="ayurvedic">Ayurvedic (Personalized)</option>
                <option value="other">Other</option>
              </Select>
              <Select label="Digestion Quality"
                value={formData.digestion_quality}
                onChange={(e) => setFormData(prev => ({ ...prev, digestion_quality: e.target.value }))}>
                <option value="poor">Poor</option>
                <option value="fair">Fair</option>
                <option value="good">Good</option>
                <option value="excellent">Excellent</option>
              </Select>
            </div>

            <div className="grid sm:grid-cols-4 gap-4">
              <Input label="Bowel Movements/Day" type="number" min="0" max="10"
                value={formData.bowel_movements_per_day}
                onChange={(e) => setFormData(prev => ({ ...prev, bowel_movements_per_day: e.target.value }))} />
              <Select label="Urine Color"
                value={formData.urine_color}
                onChange={(e) => setFormData(prev => ({ ...prev, urine_color: e.target.value }))}>
                <option value="clear">Clear</option>
                <option value="pale-yellow">Pale Yellow</option>
                <option value="dark-yellow">Dark Yellow</option>
                <option value="amber">Amber</option>
                <option value="brown">Brown</option>
              </Select>
              <Select label="Tongue Coating"
                value={formData.tongue_coating}
                onChange={(e) => setFormData(prev => ({ ...prev, tongue_coating: e.target.value }))}>
                <option value="none">None</option>
                <option value="thin-white">Thin White</option>
                <option value="thick-white">Thick White</option>
                <option value="yellow">Yellow</option>
                <option value="brown">Brown</option>
                <option value="black">Black</option>
              </Select>
            </div>

            <div className="flex gap-3 pt-4">
              <Button variant="secondary" onClick={onCancel} disabled={isLoading}>Cancel</Button>
              <Button type="submit" loading={isLoading}>Save Changes</Button>
            </div>
          </Card>
        </form>
      ) : (
        <div className="space-y-6">
          {/* Lifestyle Display */}
          <Card variant="outlined" padding="lg">
            <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
              <Utensils className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" />
              Lifestyle & Habits
            </h3>
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <InfoCard label="Sleep" value={`${healthProfile.sleep_hours}h`} quality={healthProfile.sleep_quality} icon={Moon} color="vata" />
              <InfoCard label="Exercise" value={healthProfile.exercise_frequency} icon={Dumbbell} color="vata" />
              <InfoCard label="Stress" value={healthProfile.stress_level} icon={Brain} color="pitta" />
              <InfoCard label="Diet" value={healthProfile.diet_type} icon={Utensils} color="kapha" />
              <InfoCard label="Digestion" value={healthProfile.digestion_quality} icon={Leaf} color="kapha" />
              <InfoCard label="Bowel Movements" value={`${healthProfile.bowel_movements_per_day}/day`} icon={Droplet} color="pitta" />
              <InfoCard label="Urine" value={healthProfile.urine_color} icon={Droplet} color="pitta" />
              <InfoCard label="Tongue" value={healthProfile.tongue_coating} icon={Brain} color="vata" />
            </div>
          </Card>

          <Button variant="primary" onClick={onEdit}>
            <Edit className="w-4 h-4 mr-2" />
            Edit Lifestyle
          </Button>
        </div>
      )}
    </div>
  );
}

// Conditions Tab
interface ConditionItem {
  id: number;
  name: string;
  severity: string;
  status: string;
  diagnosed_date: string | null;
  notes: string | null;
}

const CONDITION_SEVERITY_BADGE: Record<string, 'secondary' | 'warning' | 'error'> = {
  mild: 'secondary',
  moderate: 'warning',
  severe: 'error',
  critical: 'error',
};

function ConditionsTab() {
  const [conditions, setConditions] = useState<ConditionItem[]>([]);
  const [isLoadingList, setIsLoadingList] = useState(true);
  const [listError, setListError] = useState<string | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [form, setForm] = useState({ name: '', severity: 'mild', diagnosed_date: '', notes: '' });

  const fetchConditions = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me/conditions', {
        headers: { Authorization: `Bearer ${token}` },
      });
      const body = await readJson(res);
      if (!res.ok) throw new Error(apiErrorMessage(res, body, 'Failed to load conditions'));
      setConditions(Array.isArray(body?.conditions) ? body.conditions : []);
      setListError(null);
    } catch (error) {
      setListError(error instanceof Error ? error.message : 'Failed to load conditions');
    } finally {
      setIsLoadingList(false);
    }
  };

  useEffect(() => {
    fetchConditions();
  }, []);

  const openModal = () => {
    setForm({ name: '', severity: 'mild', diagnosed_date: '', notes: '' });
    setFormError(null);
    setIsModalOpen(true);
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    const name = form.name.trim();
    if (!name) {
      setFormError('Condition name is required');
      return;
    }
    setIsSaving(true);
    setFormError(null);
    try {
      const payload: Record<string, unknown> = { name, severity: form.severity };
      if (form.diagnosed_date) payload.diagnosed_date = form.diagnosed_date;
      if (form.notes.trim()) payload.notes = form.notes.trim();
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me/conditions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });
      const body = await readJson(res);
      if (!res.ok) throw new Error(apiErrorMessage(res, body, 'Failed to add condition'));
      toast.success('Condition added');
      setIsModalOpen(false);
      fetchConditions();
    } catch (error) {
      setFormError(error instanceof Error ? error.message : 'Failed to add condition');
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (condition: ConditionItem) => {
    if (!window.confirm(`Remove "${condition.name}" from your health conditions?`)) return;
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch(`/api/users/me/conditions/${condition.id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      const body = await readJson(res);
      if (!res.ok) throw new Error(apiErrorMessage(res, body, 'Failed to remove condition'));
      toast.success('Condition removed');
      fetchConditions();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to remove condition');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-sage-900">Health Conditions</h2>
        <Button variant="primary" onClick={openModal}>
          <Plus className="w-4 h-4 mr-2" /> Add Condition
        </Button>
      </div>

      {listError && (
        <div className="p-4 rounded-xl border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950 text-sm text-red-700 dark:text-red-300" role="alert">
          {listError}
        </div>
      )}

      {isLoadingList ? (
        <Card variant="outlined" padding="lg">
          <p className="text-center text-sage-600 py-8">Loading your conditions…</p>
        </Card>
      ) : conditions.length === 0 && !listError ? (
        <Card variant="outlined" padding="lg">
          <p className="text-center text-sage-600 py-8">No conditions recorded yet.</p>
          <Button variant="primary" className="mx-auto block w-fit mt-4" onClick={openModal}>
            Add Your First Condition
          </Button>
        </Card>
      ) : (
        <div className="space-y-3">
          {conditions.map((condition) => (
            <Card key={condition.id} variant="outlined" padding="md">
              <div className="flex items-center justify-between gap-4">
                <div className="min-w-0">
                  <p className="font-medium text-sage-900 truncate">{condition.name}</p>
                  <p className="text-sm text-sage-500 capitalize">
                    {[
                      condition.severity,
                      condition.status,
                      condition.diagnosed_date
                        ? `diagnosed ${new Date(condition.diagnosed_date).toLocaleDateString()}`
                        : null,
                    ]
                      .filter(Boolean)
                      .join(' · ')}
                  </p>
                  {condition.notes && <p className="text-sm text-sage-600 mt-1">{condition.notes}</p>}
                </div>
                <div className="flex items-center gap-3 flex-shrink-0">
                  <Badge variant={CONDITION_SEVERITY_BADGE[condition.severity] ?? 'secondary'} size="sm">
                    {condition.severity}
                  </Badge>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(condition)}
                    aria-label={`Remove ${condition.name}`}
                  >
                    <X className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Add Condition"
        description="Record a diagnosed or ongoing health condition."
      >
        <form onSubmit={handleAdd} className="space-y-4">
          <Input
            label="Condition name"
            value={form.name}
            onChange={(e) => setForm(prev => ({ ...prev, name: e.target.value }))}
            placeholder="e.g., Hypertension"
          />
          <Select
            label="Severity"
            value={form.severity}
            onChange={(e) => setForm(prev => ({ ...prev, severity: e.target.value }))}
          >
            <option value="mild">Mild</option>
            <option value="moderate">Moderate</option>
            <option value="severe">Severe</option>
            <option value="critical">Critical</option>
          </Select>
          <Input
            label="Diagnosed date"
            type="date"
            value={form.diagnosed_date}
            onChange={(e) => setForm(prev => ({ ...prev, diagnosed_date: e.target.value }))}
            max={new Date().toISOString().split('T')[0]}
          />
          <div className="space-y-2">
            <label className="label" htmlFor="condition-notes">Notes</label>
            <textarea
              id="condition-notes"
              value={form.notes}
              onChange={(e) => setForm(prev => ({ ...prev, notes: e.target.value }))}
              className="input min-h-[80px] resize-y"
              placeholder="Optional notes (practitioner, medications, …)"
            />
          </div>
          {formError && (
            <p className="text-sm text-red-600 dark:text-red-400" role="alert">{formError}</p>
          )}
          <div className="flex gap-3 justify-end pt-2">
            <Button type="button" variant="secondary" onClick={() => setIsModalOpen(false)} disabled={isSaving}>
              Cancel
            </Button>
            <Button type="submit" loading={isSaving}>
              Save Condition
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

// Preferences Tab
type PreferencesState = {
  notify_assessment_reminders: boolean;
  notify_daily_log_reminders: boolean;
  notify_medication_reminders: boolean;
  notify_progress_reports: boolean;
  language: string;
  theme: string;
};

const DEFAULT_PREFERENCES: PreferencesState = {
  notify_assessment_reminders: true,
  notify_daily_log_reminders: true,
  notify_medication_reminders: true,
  notify_progress_reports: true,
  language: 'en',
  theme: 'system',
};

// The GET response nests the notification toggles under notifications.types;
// flatten just the keys this tab uses.
function flattenPreferences(preferences: any): Partial<PreferencesState> {
  if (!preferences) return {};
  const types = preferences.notifications?.types ?? {};
  return {
    notify_assessment_reminders: types.assessment_reminders,
    notify_daily_log_reminders: types.daily_log_reminders,
    notify_medication_reminders: types.medication_reminders,
    notify_progress_reports: types.progress_reports,
    language: preferences.language,
    theme: preferences.theme,
  };
}

function PreferencesTab() {
  const [prefs, setPrefs] = useState<PreferencesState>(DEFAULT_PREFERENCES);
  const touchedRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const token = localStorage.getItem('access_token');
        const res = await fetch('/api/users/me/preferences', {
          headers: { Authorization: `Bearer ${token}` },
        });
        const body = await readJson(res);
        if (!res.ok) throw new Error(apiErrorMessage(res, body, 'Failed to load preferences'));
        const flat = flattenPreferences(body?.preferences);
        if (alive) {
          setPrefs(prev => {
            const next: PreferencesState = { ...prev };
            for (const [key, value] of Object.entries(flat)) {
              if (value !== undefined && !touchedRef.current.has(key)) {
                (next as Record<string, boolean | string>)[key] = value;
              }
            }
            return next;
          });
        }
      } catch (error) {
        if (alive) toast.error(error instanceof Error ? error.message : 'Failed to load preferences');
      }
    })();
    return () => {
      alive = false;
    };
  }, []);

  const updatePref = async (key: keyof PreferencesState, value: boolean | string) => {
    touchedRef.current.add(key);
    const previous = prefs;
    setPrefs(prev => {
      const next: PreferencesState = { ...prev };
      (next as Record<string, boolean | string>)[key] = value;
      return next;
    });
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/users/me/preferences', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ [key]: value }),
      });
      const body = await readJson(res);
      if (!res.ok) throw new Error(apiErrorMessage(res, body, 'Failed to save preference'));
      toast.success('Preference saved', { id: 'prefs-saved' });
    } catch (error) {
      setPrefs(previous); // revert so the control matches the server again
      toast.error(error instanceof Error ? error.message : 'Failed to save preference');
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-sage-900">Preferences</h2>

      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6">Notification Preferences</h3>
        <div className="space-y-4">
          <PreferenceToggle
            label="Assessment Reminders"
            description="Reminders to complete health assessments"
            checked={prefs.notify_assessment_reminders}
            onChange={(checked: boolean) => updatePref('notify_assessment_reminders', checked)}
          />
          <PreferenceToggle
            label="Daily Log Reminders"
            description="Reminders to log daily wellness data"
            checked={prefs.notify_daily_log_reminders}
            onChange={(checked: boolean) => updatePref('notify_daily_log_reminders', checked)}
          />
          <PreferenceToggle
            label="Medication Reminders"
            description="Reminders for medications and supplements"
            checked={prefs.notify_medication_reminders}
            onChange={(checked: boolean) => updatePref('notify_medication_reminders', checked)}
          />
          <PreferenceToggle
            label="Progress Reports"
            description="Weekly and monthly progress summaries"
            checked={prefs.notify_progress_reports}
            onChange={(checked: boolean) => updatePref('notify_progress_reports', checked)}
          />
        </div>
      </Card>

      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6">Display & Language</h3>
        <div className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <Select
              label="Language"
              value={prefs.language}
              onChange={(e) => updatePref('language', e.target.value)}
            >
              <option value="en">English</option>
              <option value="hi">Hindi (हिन्दी)</option>
              <option value="mr">Marathi (मराठी)</option>
            </Select>
            <Select
              label="Theme"
              value={prefs.theme}
              onChange={(e) => updatePref('theme', e.target.value)}
            >
              <option value="light">Light</option>
              <option value="dark">Dark</option>
              <option value="system">System</option>
            </Select>
          </div>
        </div>
      </Card>
    </div>
  );
}

// Security Tab
function SecurityTab() {
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  // Same request shape as SettingsPage's working password change:
  // UserUpdate accepts current_password / new_password / new_password_confirm.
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
      const body = await readJson(res);
      if (!res.ok) throw new Error(apiErrorMessage(res, body, 'Failed to update password'));
      toast.success('Password updated successfully');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to update password');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-sage-900">Security</h2>

      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6">Change Password</h3>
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
            placeholder="Enter new password (min 8 chars)"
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
          <Button type="submit" variant="primary" loading={isSaving}>
            Update Password
          </Button>
        </form>
      </Card>

      {/* No sessions API exists, so the previously fabricated session rows and
          the dead "Revoke All Other Sessions" button were removed. */}
      <Card variant="outlined" padding="lg" className="border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950">
        <h3 className="font-semibold text-red-800 dark:text-red-200 mb-4 flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          Danger Zone
        </h3>
        <p className="text-red-700 dark:text-red-300">
          Account deletion is not available in this version — there is no self-service way to delete your account yet.
        </p>
      </Card>
    </div>
  );
}

// Helper Components
function StatCard({ label, value, icon: Icon, color, quality }: any) {
  return (
    <div className="p-4 bg-card rounded-xl border border-sage-200 text-center">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center mx-auto mb-2 ${tileBg(color)}`}>
        <Icon className={`w-5 h-5 ${tileInk(color)}`} />
      </div>
      <p className="text-xl font-bold text-sage-900">{value}</p>
      <p className="text-sm text-sage-500 mt-1">{label}</p>
      {quality && <Badge variant="secondary" size="sm" className="mt-2">{quality}</Badge>}
    </div>
  );
}

function InfoCard({ label, value, quality, icon: Icon, color }: any) {
  return (
    <div className="p-4 bg-card rounded-xl border border-sage-200 text-center">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center mx-auto mb-2 ${tileBg(color)}`}>
        <Icon className={`w-5 h-5 ${tileInk(color)}`} />
      </div>
      <p className="text-lg font-bold text-sage-900">{value}</p>
      <p className="text-sm text-sage-500 mt-1">{label}</p>
      {quality && <Badge variant="secondary" size="sm" className="mt-2">{quality}</Badge>}
    </div>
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
