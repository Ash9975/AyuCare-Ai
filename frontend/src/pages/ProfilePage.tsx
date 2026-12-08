'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  User, Heart, Leaf, Shield, Settings, Camera, Edit, Save, X,
  AlertCircle, CheckCircle, Calendar, Weight, Ruler, Droplet,
  Brain, Flame, Zap, Mail, Lock, Bell, Moon, Sun,
  Target, Utensils, Dumbbell, Plus
} from 'lucide-react';
import { clsx } from 'clsx';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Badge } from '../components/ui/Badge';
import { Avatar } from '../components/ui/Avatar';
import { Progress } from '../components/ui/Progress';
import { Modal } from '../components/ui/Modal';
import { toast } from 'react-hot-toast';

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

  const tabs = [
    { id: 'profile', label: 'Profile', icon: User },
    { id: 'health', label: 'Health Profile', icon: Heart },
    { id: 'conditions', label: 'Conditions', icon: AlertCircle },
    { id: 'preferences', label: 'Preferences', icon: Settings },
    { id: 'security', label: 'Security', icon: Shield },
  ] as const;

  useEffect(() => {
    fetchHealthProfile();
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

  const handleSaveProfile = async (data: any) => {
    setIsLoading(true);
    try {
      // In production, save to API
      await new Promise(resolve => setTimeout(resolve, 1000));
      toast.success('Profile updated successfully!');
      setIsEditing(false);
      refreshUser();
    } catch (error) {
      toast.error('Failed to update profile');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveHealth = async (data: any) => {
    setIsLoading(true);
    try {
      // In production, save to API
      await new Promise(resolve => setTimeout(resolve, 1000));
      toast.success('Health profile updated!');
      setIsEditing(false);
      fetchHealthProfile();
    } catch (error) {
      toast.error('Failed to update health profile');
    } finally {
      setIsLoading(false);
    }
  };

  const getDoshaColor = (dosha: string) => {
    switch (dosha) {
      case 'vata': return 'dosha-vata';
      case 'pitta': return 'dosha-pitta';
      case 'kapha': return 'dosha-kapha';
      default: return 'sage';
    }
  };

  const getDoshaIcon = (dosha: string) => {
    switch (dosha) {
      case 'vata': return Zap;
      case 'pitta': return Flame;
      case 'kapha': return Droplet;
      default: return Brain;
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
              <ProfileTab user={user} isEditing={isEditing} onEdit={() => setIsEditing(true)} onSave={handleSaveProfile} onCancel={() => setIsEditing(false)} profileImage={profileImage} onImageChange={setProfileImage} />
            </motion.div>
          )}
          {activeTab === 'health' && (
            <motion.div key="health" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}>
              <HealthTab healthProfile={healthProfile} isEditing={isEditing} onEdit={() => setIsEditing(true)} onSave={handleSaveHealth} onCancel={() => setIsEditing(false)} />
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
function ProfileTab({ user, isEditing, onEdit, onSave, onCancel, profileImage, onImageChange }: any) {
  const [formData, setFormData] = useState({
    name: user?.name || '',
    email: user?.email || '',
    phone: '',
    location: '',
    bio: '',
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
                  <Input
                    label="Phone"
                    value={formData.phone}
                    onChange={(e) => setFormData(prev => ({ ...prev, phone: e.target.value }))}
                    placeholder="+1 (555) 000-0000"
                  />
                  <Input
                    label="Location"
                    value={formData.location}
                    onChange={(e) => setFormData(prev => ({ ...prev, location: e.target.value }))}
                    placeholder="City, Country"
                  />
                  <textarea
                    value={formData.bio}
                    onChange={(e) => setFormData(prev => ({ ...prev, bio: e.target.value }))}
                    className="input min-h-[100px] resize-y"
                    placeholder="Tell us about yourself..."
                  />
                </div>
              ) : (
                <div className="space-y-3">
                  <h2 className="text-2xl font-bold text-sage-900">{user?.name}</h2>
                  <p className="text-sage-600">{user?.email}</p>
                  {formData.phone && <p className="text-sm text-sage-500">{formData.phone}</p>}
                  {formData.location && <p className="text-sm text-sage-500">{formData.location}</p>}
                  {formData.bio && <p className="text-sage-700 mt-2">{formData.bio}</p>}
                </div>
              )}
            </div>
          </div>
          <div className="flex gap-3 pt-4 lg:pt-0 lg:self-start">
            {isEditing ? (
              <>
                <Button variant="secondary" onClick={onCancel}>Cancel</Button>
                <Button onClick={() => onSave(formData)} loading={false}>Save Changes</Button>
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
          <Shield className="w-5 h-5 text-ayurveda-600" />
          Account Information
        </h3>
        <div className="grid sm:grid-cols-2 gap-4">
          <div className="space-y-1">
            <p className="text-xs text-sage-500">Member Since</p>
            <p className="font-medium text-sage-900">January 2024</p>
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
            <p className="font-medium text-sage-900">2 hours ago</p>
          </div>
        </div>
      </Card>
    </div>
  );
}

// Health Tab Component
function HealthTab({ healthProfile, isEditing, onEdit, onSave, onCancel }: any) {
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
        <Button onClick={onEdit}>Complete Onboarding</Button>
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
          <Brain className="w-5 h-5 text-ayurveda-600" />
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
                <div key={key} className={`p-4 rounded-xl text-center ${healthProfile.prakriti_type === key ? `bg-${color}/10 border-2 border-${color}` : 'bg-white border border-sage-200'}`}>
                  <div className="w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-2" style={{ backgroundColor: `var(--${color})` }}>
                    <Icon className="w-6 h-6 text-white" />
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
                <div key={key} className={`p-4 rounded-xl text-center ${healthProfile.vikriti_type === key ? `bg-${color}/10 border-2 border-${color}` : 'bg-white border border-sage-200'}`}>
                  <div className="w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-2" style={{ backgroundColor: `var(--${color})` }}>
                    <Icon className="w-6 h-6 text-white" />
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
          <Ruler className="w-5 h-5 text-ayurveda-600" />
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
                <Utensils className="w-5 h-5 text-ayurveda-600" />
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
              <Button variant="secondary" onClick={onCancel}>Cancel</Button>
              <Button type="submit">Save Changes</Button>
            </div>
          </Card>
        </form>
      ) : (
        <div className="space-y-6">
          {/* Lifestyle Display */}
          <Card variant="outlined" padding="lg">
            <h3 className="font-semibold text-sage-900 mb-6 flex items-center gap-2">
              <Utensils className="w-5 h-5 text-ayurveda-600" />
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
function ConditionsTab() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-sage-900">Health Conditions</h2>
        <Button variant="primary"><Plus className="w-4 h-4 mr-2" /> Add Condition</Button>
      </div>

      <Card variant="outlined" padding="lg">
        <p className="text-center text-sage-600 py-8">No conditions recorded yet.</p>
        <Button variant="primary" className="mx-auto block w-fit mt-4">Add Your First Condition</Button>
      </Card>
    </div>
  );
}

// Preferences Tab
function PreferencesTab() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-sage-900">Preferences</h2>

      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6">Notification Preferences</h3>
        <div className="space-y-4">
          <PreferenceToggle label="Assessment Reminders" description="Reminders to complete health assessments" defaultChecked />
          <PreferenceToggle label="Daily Log Reminders" description="Reminders to log daily wellness data" defaultChecked />
          <PreferenceToggle label="Medication Reminders" description="Reminders for medications and supplements" defaultChecked />
          <PreferenceToggle label="Progress Reports" description="Weekly and monthly progress summaries" defaultChecked />
        </div>
      </Card>

      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6">Display & Language</h3>
        <div className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <Select label="Language" defaultValue="en">
              <option value="en">English</option>
              <option value="hi">Hindi (हिन्दी)</option>
              <option value="mr">Marathi (मराठी)</option>
            </Select>
            <Select label="Theme" defaultValue="system">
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
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-sage-900">Security</h2>

      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6">Change Password</h3>
        <div className="space-y-4 max-w-md">
          <Input label="Current Password" type="password" placeholder="Enter current password" />
          <Input label="New Password" type="password" placeholder="Enter new password (min 8 chars)" />
          <Input label="Confirm New Password" type="password" placeholder="Confirm new password" />
        </div>
        <Button variant="primary" className="mt-4">Update Password</Button>
      </Card>

      <Card variant="outlined" padding="lg">
        <h3 className="font-semibold text-sage-900 mb-6">Active Sessions</h3>
        <div className="space-y-3">
          <SessionRow device="Chrome on Windows" location="New York, USA" current={true} lastActive="Now" />
          <SessionRow device="Safari on iPhone" location="New York, USA" current={false} lastActive="2 hours ago" />
          <SessionRow device="Chrome on Mac" location="New York, USA" current={false} lastActive="1 day ago" />
        </div>
        <Button variant="secondary" className="mt-4">Revoke All Other Sessions</Button>
      </Card>

      <Card variant="outlined" padding="lg" className="border-red-200 bg-red-50">
        <h3 className="font-semibold text-red-800 mb-4 flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          Danger Zone
        </h3>
        <p className="text-red-700 mb-4">Once you delete your account, there is no going back. Please be certain.</p>
        <Button variant="secondary" className="bg-red-500 text-white hover:bg-red-600 border-red-500">
          Delete Account
        </Button>
      </Card>
    </div>
  );
}

// Helper Components
function StatCard({ label, value, icon: Icon, color, quality }: any) {
  return (
    <div className="p-4 bg-white rounded-xl border border-sage-200 text-center">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center mx-auto mb-2`} style={{ backgroundColor: `var(--${color}-100)` }}>
        <Icon className="w-5 h-5" style={{ color: `var(--${color}-600)` }} />
      </div>
      <p className="text-xl font-bold text-sage-900">{value}</p>
      <p className="text-sm text-sage-500 mt-1">{label}</p>
      {quality && <Badge variant="secondary" size="sm" className="mt-2">{quality}</Badge>}
    </div>
  );
}

function InfoCard({ label, value, quality, icon: Icon, color }: any) {
  return (
    <div className="p-4 bg-white rounded-xl border border-sage-200 text-center">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center mx-auto mb-2`} style={{ backgroundColor: `var(--${color}-100)` }}>
        <Icon className="w-5 h-5" style={{ color: `var(--${color}-600)` }} />
      </div>
      <p className="text-lg font-bold text-sage-900">{value}</p>
      <p className="text-sm text-sage-500 mt-1">{label}</p>
      {quality && <Badge variant="secondary" size="sm" className="mt-2">{quality}</Badge>}
    </div>
  );
}

function PreferenceToggle({ label, description, defaultChecked }: any) {
  const [checked, setChecked] = useState(defaultChecked);
  return (
    <label className="flex items-center justify-between p-4 bg-sage-50 rounded-xl cursor-pointer">
      <div className="flex-1">
        <p className="font-medium text-sage-900">{label}</p>
        <p className="text-sm text-sage-500">{description}</p>
      </div>
      <input
        type="checkbox"
        checked={checked}
        onChange={() => setChecked(!checked)}
        className="w-5 h-5 rounded border-sage-300 text-ayurveda-600 focus:ring-ayurveda-500"
      />
    </label>
  );
}

function SessionRow({ device, location, current, lastActive }: any) {
  return (
    <div className="p-4 bg-sage-50 rounded-xl flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-ayurveda-100 flex items-center justify-center">
          <Mail className="w-5 h-5 text-ayurveda-600" />
        </div>
        <div>
          <p className="font-medium text-sage-900">{device}</p>
          <p className="text-sm text-sage-500">{location}</p>
        </div>
      </div>
      <div className="text-right">
        {current && <Badge variant="success" size="sm" className="mb-1">Current</Badge>}
        <p className="text-xs text-sage-500">Last active: {lastActive}</p>
      </div>
    </div>
  );
}
