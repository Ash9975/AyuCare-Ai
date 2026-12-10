'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Leaf, Utensils, Dumbbell, Sun,
  Shield, Search, BookOpen,
  AlertTriangle, Brain, Target, ChevronRight
} from 'lucide-react';
import { clsx } from 'clsx';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';

interface Formulation {
  id: string;
  name: string;
  sanskrit: string;
  type: string;
  source_text: string;
  indications: string[];
  dosage: string;
  anupana: string[];
  contraindications: string[];
  evidence_grade: string;
}

interface Herb {
  id: string;
  name: string;
  sanskrit: string;
  latin: string;
  rasa: string[];
  virya: string;
  vipaka: string;
  dosha_effect: Record<string, string>;
  indications: string[];
  contraindications: string[];
  safety_class: string;
  evidence_grade: string;
}

interface DietRecommendation {
  id: string;
  title: string;
  category: 'pathya' | 'apathya';
  foods: string[];
  foods_to_avoid: string[];
  explanation: string;
  dosha: string;
}

export function RecommendationsPage() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<'formulations' | 'herbs' | 'diet' | 'lifestyle'>('formulations');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDosha, setSelectedDosha] = useState<'all' | 'vata' | 'pitta' | 'kapha'>('all');
  const [myRecommendations, setMyRecommendations] = useState<any[]>([]);
  const [planContext, setPlanContext] = useState<{
    prakriti: string | null;
    vikriti: string | null;
    completedAt: string | null;
  } | null>(null);
  const [planError, setPlanError] = useState<string | null>(null);

  // Real recommendations for the signed-in user, plus the assessment they
  // were derived from, so the page can say WHY these items are here.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const token = localStorage.getItem('access_token');
        const headers = { Authorization: `Bearer ${token}` };
        const [recRes, latestRes] = await Promise.all([
          fetch('/api/recommendations?limit=50', { headers }),
          fetch('/api/assessment/latest', { headers }),
        ]);
        if (!recRes.ok) throw new Error('Failed to load recommendations');
        const data = await recRes.json();
        if (!cancelled) setMyRecommendations(data.recommendations || []);

        if (latestRes.ok) {
          const latest = await latestRes.json();
          const result = latest?.latest?.result;
          if (!cancelled && result) {
            setPlanContext({
              prakriti: result.prakriti?.dominant ?? null,
              vikriti: result.vikriti?.primary_imbalance ?? null,
              completedAt: latest.latest?.completed_at ?? null,
            });
          }
        }
      } catch (error) {
        console.error('Failed to fetch recommendations:', error);
        if (!cancelled) setPlanError('Could not load your plan.');
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  // Mock data - in production, fetch from API
  const formulations: Formulation[] = [
    {
      id: 'avipattikar_churna',
      name: 'Avipattikar Churna',
      sanskrit: 'अविपत्तिकर चूर्ण',
      type: 'churna',
      source_text: 'Ashtanga Hridaya, Chikitsa Sthana 12/15-16',
      indications: ['Amlapitta (Hyperacidity)', 'GERD', 'Heartburn', 'Sour belching', 'Indigestion', 'Nausea', 'Constipation with acidity'],
      dosage: '3-6 g with warm water before meals',
      anupana: ['Warm water', 'Honey'],
      contraindications: ['Diarrhea', 'Ulcerative colitis (active)', 'Severe Vata', 'Hypertension (high salt)'],
      evidence_grade: 'B',
    },
    {
      id: 'triphala_churna',
      name: 'Triphala Churna',
      sanskrit: 'त्रिफला चूर्ण',
      type: 'churna',
      source_text: 'Charaka Samhita, Chikitsa Sthana 1/3-4',
      indications: ['Constipation', 'Detoxification', 'Eye disorders', 'Diabetes', 'Skin diseases', 'Rasayana', 'Digestive tonic'],
      dosage: '3-6 g at bedtime with warm water',
      anupana: ['Warm water', 'Honey', 'Ghee'],
      contraindications: ['Pregnancy (high dose)', 'Diarrhea', 'Severe Vata', 'Dehydration'],
      evidence_grade: 'A',
    },
    {
      id: 'trikatu_churna',
      name: 'Trikatu Churna',
      sanskrit: 'त्रिकटु चूर्ण',
      type: 'churna',
      source_text: 'Charaka Samhita, Chikitsa Sthana',
      indications: ['Low digestion (Mandagni)', 'Ama', 'Kapha disorders', 'Respiratory congestion', 'Obesity', 'High cholesterol'],
      dosage: '125-500 mg with honey before meals',
      anupana: ['Honey', 'Warm water'],
      contraindications: ['Pitta excess', 'Ulcers', 'Acidity', 'Bleeding disorders', 'Pregnancy'],
      evidence_grade: 'B',
    },
    {
      id: 'hingvashtak_churna',
      name: 'Hingvashtak Churna',
      sanskrit: 'हिंग्वष्टक चूर्ण',
      type: 'churna',
      source_text: 'Bhaishajya Ratnavali, Grahani Roga Chikitsa',
      indications: ['Vata disorders of digestion', 'Gas', 'Bloating', 'Abdominal pain', 'IBS', 'Constipation', 'Loss of appetite'],
      dosage: '1-3 g with warm water or ghee before meals',
      anupana: ['Warm water', 'Ghee', 'Buttermilk'],
      contraindications: ['Pitta excess', 'Ulcers', 'Bleeding disorders'],
      evidence_grade: 'B',
    },
    {
      id: 'sitopaladi_churna',
      name: 'Sitopaladi Churna',
      sanskrit: 'सीतोपलादि चूर्ण',
      type: 'churna',
      source_text: 'Charaka Samhita, Chikitsa Sthana 18/27-28',
      indications: ['Cough', 'Cold', 'Asthma', 'Bronchitis', 'Tuberculosis', 'Weakness', 'Low immunity'],
      dosage: '2-4 g with honey 2-3 times daily',
      anupana: ['Honey', 'Ghee', 'Warm water'],
      contraindications: ['Diabetes (high sugar content)', 'Kapha excess with ama'],
      evidence_grade: 'B',
    },
    {
      id: 'chandraprabha_vati',
      name: 'Chandraprabha Vati',
      sanskrit: 'चन्द्रप्रभा वटी',
      type: 'vati',
      source_text: 'Bhaishajya Ratnavali, Prameha Chikitsa',
      indications: ['Urinary disorders', 'Diabetes', 'Kidney stones', 'Prostate disorders', 'Menstrual disorders', 'General debility'],
      dosage: '1-2 tablets (250-500 mg) 2-3 times daily',
      anupana: ['Warm water', 'Milk', 'Honey'],
      contraindications: ['Pregnancy', 'Severe Pitta', 'Bleeding disorders'],
      evidence_grade: 'B',
    },
    {
      id: 'mahayogaraj_guggulu',
      name: 'Mahayogaraj Guggulu',
      sanskrit: 'महायोगराज गुग्गुलु',
      type: 'vati',
      source_text: 'Bhaishajya Ratnavali, Vataroga Chikitsa',
      indications: ['Vata disorders', 'Arthritis', 'Paralysis', 'Sciatica', 'Neurological disorders', 'Joint pain', 'Muscle wasting'],
      dosage: '1-2 tablets (250-500 mg) 2-3 times daily',
      anupana: ['Warm water', 'Dashmoola kwath', 'Ghee'],
      contraindications: ['Pitta excess', 'Pregnancy', 'Ulcers', 'Bleeding disorders'],
      evidence_grade: 'B',
    },
    {
      id: 'kaishore_guggulu',
      name: 'Kaishore Guggulu',
      sanskrit: 'कैशोर गुग्गुलु',
      type: 'vati',
      source_text: 'Bhaishajya Ratnavali, Kushta Chikitsa',
      indications: ['Skin diseases', 'Gout', 'Rheumatoid arthritis', 'Blood purification', 'Acne', 'Diabetic wounds'],
      dosage: '1-2 tablets (250-500 mg) 2-3 times daily',
      anupana: ['Warm water', 'Triphala kwath'],
      contraindications: ['Pregnancy', 'Diarrhea', 'Severe Vata'],
      evidence_grade: 'B',
    },
  ];

  const herbs: Herb[] = [
    {
      id: 'ashwagandha',
      name: 'Ashwagandha',
      sanskrit: 'अश्वगन्धा',
      latin: 'Withania somnifera',
      rasa: ['tikta', 'kashaya', 'madhura'],
      virya: 'ushna',
      vipaka: 'madhura',
      dosha_effect: { vata: 'decreases', pitta: 'increases', kapha: 'decreases' },
      indications: ['Vata disorders', 'Fatigue', 'Insomnia', 'Anxiety', 'Muscle weakness', 'Infertility', 'Old age debility', 'Stress'],
      contraindications: ['Pregnancy', 'Hyperthyroidism', 'Autoimmune conditions (relative)', 'Surgery (stop 2 weeks prior)'],
      safety_class: 'A',
      evidence_grade: 'B',
    },
    {
      id: 'triphala',
      name: 'Triphala',
      sanskrit: 'त्रिफला',
      latin: 'Terminalia chebula + Terminalia bellirica + Emblica officinalis',
      rasa: ['madhura', 'amla', 'kashaya', 'tikta', 'katu'],
      virya: 'ushna',
      vipaka: 'madhura',
      dosha_effect: { vata: 'balances', pitta: 'balances', kapha: 'balances' },
      indications: ['Constipation', 'Detoxification', 'Eye disorders', 'Diabetes', 'Skin diseases', 'Rasayana', 'General tonic', 'Digestive health'],
      contraindications: ['Pregnancy (high dose)', 'Diarrhea', 'Severe Vata'],
      safety_class: 'A',
      evidence_grade: 'A',
    },
    {
      id: 'guduchi',
      name: 'Guduchi / Giloy',
      sanskrit: 'गुडुची',
      latin: 'Tinospora cordifolia',
      rasa: ['tikta', 'kashaya'],
      virya: 'ushna',
      vipaka: 'madhura',
      dosha_effect: { vata: 'balances', pitta: 'decreases', kapha: 'decreases' },
      indications: ['Fever', 'Diabetes', 'Skin diseases', 'Jaundice', 'Gout', 'Rheumatoid arthritis', 'Immunity', 'Post-viral fatigue'],
      contraindications: ['Autoimmune conditions (relative)', 'Pregnancy (high dose)'],
      safety_class: 'A',
      evidence_grade: 'B',
    },
    {
      id: 'brahmi',
      name: 'Brahmi',
      sanskrit: 'ब्राह्मी',
      latin: 'Bacopa monnieri',
      rasa: ['tikta', 'kashaya', 'madhura'],
      virya: 'shita',
      vipaka: 'madhura',
      dosha_effect: { vata: 'decreases', pitta: 'decreases', kapha: 'increases' },
      indications: ['Memory enhancement', 'Anxiety', 'Insomnia', 'Epilepsy', 'Cognitive decline', 'Stress', 'ADHD'],
      contraindications: ['Bradycardia', 'Thyroid medication interaction', 'Sedative interaction'],
      safety_class: 'A',
      evidence_grade: 'B',
    },
    {
      id: 'shatavari',
      name: 'Shatavari',
      sanskrit: 'शतावरी',
      latin: 'Asparagus racemosus',
      rasa: ['madhura', 'tikta'],
      virya: 'shita',
      vipaka: 'madhura',
      dosha_effect: { vata: 'decreases', pitta: 'decreases', kapha: 'increases' },
      indications: ['Female reproductive disorders', 'Menopause', 'Lactation support', 'Acidity', 'Ulcers', 'Vata-Pitta disorders'],
      contraindications: ['Estrogen-sensitive conditions', 'Kapha excess', 'Ama conditions'],
      safety_class: 'A',
      evidence_grade: 'B',
    },
    {
      id: 'guggulu',
      name: 'Guggulu',
      sanskrit: 'गुग्गुलु',
      latin: 'Commiphora mukul',
      rasa: ['katu', 'tikta', 'kashaya', 'madhura'],
      virya: 'ushna',
      vipaka: 'katu',
      dosha_effect: { vata: 'balances', pitta: 'increases', kapha: 'decreases' },
      indications: ['Obesity', 'High cholesterol', 'Arthritis', 'Gout', 'Skin diseases', 'Sinusitis', 'Tumors', 'Vata-Kapha disorders'],
      contraindications: ['Pitta excess', 'Pregnancy', 'Bleeding disorders', 'Thyroid medication interaction'],
      safety_class: 'B',
      evidence_grade: 'B',
    },
  ];

  const dietRecommendations: DietRecommendation[] = [
    {
      id: 'pitta_pacifying',
      title: 'Pitta-Pacifying Diet',
      category: 'pathya',
      foods: [
        'Cooling foods: Cucumber, coconut, melons, ghee',
        'Sweet fruits: Grapes, pomegranate, sweet apples',
        'Bitter vegetables: Bitter gourd, leafy greens (cooked)',
        'Whole grains: Basmati rice, barley, oats',
        'Dairy: Milk, ghee, fresh yogurt (not sour)',
        'Coconut water: Fresh',
        'Cilantro, mint, fennel',
      ],
      foods_to_avoid: [
        'Spicy foods: Chili, black pepper, cayenne',
        'Sour foods: Citrus, tomatoes, vinegar, fermented foods',
        'Salty foods',
        'Alcohol',
        'Fried foods',
        'Hot beverages: Coffee, strong tea',
      ],
      explanation: 'Foods that pacify Pitta dosha and support healing of inflammatory conditions',
      dosha: 'pitta',
    },
    {
      id: 'vata_pacifying',
      title: 'Vata-Pacifying Diet',
      category: 'pathya',
      foods: [
        'Warm, cooked foods: Soups, stews, porridges',
        'Ghee and oils: Added to meals',
        'Sweet fruits: Ripe bananas, mangoes, dates',
        'Root vegetables: Sweet potato, carrot, beets (cooked)',
        'Nuts and seeds: Soaked almonds, sesame seeds',
        'Warm spices: Ginger, cinnamon, cumin, cardamom',
      ],
      foods_to_avoid: [
        'Raw vegetables',
        'Cold foods/drinks',
        'Dry foods: Crackers, popcorn, dry cereals',
        'Bitter/astringent foods',
        'Excessive fasting',
      ],
      explanation: 'Foods that pacify Vata dosha and support grounding and nourishment',
      dosha: 'vata',
    },
    {
      id: 'kapha_pacifying',
      title: 'Kapha-Pacifying Diet',
      category: 'pathya',
      foods: [
        'Light, warm foods: Steamed vegetables, clear soups',
        'Pungent spices: Ginger, black pepper, turmeric, cumin',
        'Bitter vegetables: Kale, spinach, bitter gourd',
        'Astringent foods: Legumes, pomegranate, cranberries',
        'Honey: Raw, unheated (not cooked)',
        'Millets: Barley, millet, quinoa',
      ],
      foods_to_avoid: [
        'Heavy foods: Cheese, cream, fried foods, red meat',
        'Sweet foods: Sugar, sweets, excessive fruits',
        'Cold foods/drinks',
        'Oily foods',
        'Dairy (excess): Milk, cheese, yogurt',
        'Wheat: Heavy, glutenous',
      ],
      explanation: 'Foods that pacify Kapha dosha and support lightness and stimulation',
      dosha: 'kapha',
    },
  ];

  const lifestyleRecommendations = [
    {
      id: 'dinacharya_vata',
      title: 'Vata-Pacifying Daily Routine',
      category: 'dinacharya',
      dosha: 'vata',
      recommendations: [
        'Wake up by 6 AM, perform gentle self-massage (Abhyanga) with warm sesame oil',
        'Eat meals at regular times, never skip meals',
        'Sleep by 10 PM, aim for 7-8 hours',
        'Gentle yoga, walking, tai chi - avoid excessive exercise',
        'Meditation, pranayama (Nadi Shodhana), reduce sensory overload',
      ],
    },
    {
      id: 'dinacharya_pitta',
      title: 'Pitta-Pacifying Daily Routine',
      category: 'dinacharya',
      dosha: 'pitta',
      recommendations: [
        'Wake up by 5:30-6 AM, perform cooling self-massage with coconut oil',
        'Eat largest meal at noon (12-1 PM) when digestive fire is strongest',
        'Sleep by 10-11 PM, avoid late-night work',
        'Moderate exercise - swimming, cycling, yoga (cooling practices)',
        'Cooling pranayama (Sheetali, Sheetkari), moonlight exposure, avoid conflicts',
      ],
    },
    {
      id: 'dinacharya_kapha',
      title: 'Kapha-Pacifying Daily Routine',
      category: 'dinacharya',
      dosha: 'kapha',
      recommendations: [
        'Wake up by 4:30-5:30 AM, dry brushing (Udvartana) before shower',
        'Light breakfast, largest meal at lunch, light early dinner',
        'Sleep by 10 PM, wake early - avoid daytime naps',
        'Vigorous exercise - running, HIIT, strong yoga, sports',
        'Stimulating pranayama (Bhastrika, Kapalabhati), new learning, social engagement',
      ],
    },
  ];

  const filteredFormulations = formulations.filter(f => {
    const matchesSearch = f.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      f.indications.some(i => i.toLowerCase().includes(searchQuery.toLowerCase()));
    const matchesDosha = selectedDosha === 'all' || f.indications.some(i => i.toLowerCase().includes(selectedDosha));
    return matchesSearch && matchesDosha;
  });

  const filteredHerbs = herbs.filter(h => {
    const matchesSearch = h.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      h.indications.some(i => i.toLowerCase().includes(searchQuery.toLowerCase()));
    const matchesDosha = selectedDosha === 'all' || Object.entries(h.dosha_effect).some(([d, e]) => d === selectedDosha && e === 'decreases');
    return matchesSearch && matchesDosha;
  });

  const filteredDiet = dietRecommendations.filter(d => {
    const matchesSearch = d.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      d.foods.some(f => f.toLowerCase().includes(searchQuery.toLowerCase()));
    const matchesDosha = selectedDosha === 'all' || d.dosha === selectedDosha;
    return matchesSearch && matchesDosha;
  });

  const filteredLifestyle = lifestyleRecommendations.filter(l => {
    const matchesDosha = selectedDosha === 'all' || l.dosha === selectedDosha;
    return matchesDosha;
  });

  const tabs = [
    { id: 'formulations', label: 'Formulations', icon: Leaf, count: filteredFormulations.length },
    { id: 'herbs', label: 'Herbs', icon: BookOpen, count: filteredHerbs.length },
    { id: 'diet', label: 'Diet Plans', icon: Utensils, count: filteredDiet.length },
    { id: 'lifestyle', label: 'Lifestyle', icon: Dumbbell, count: filteredLifestyle.length },
  ];

  const getEvidenceColor = (grade: string) => {
    switch (grade) {
      case 'A': return 'text-green-600 dark:text-green-400 bg-green-100 dark:bg-green-900';
      case 'B': return 'text-blue-600 dark:text-blue-400 bg-blue-100 dark:bg-blue-900';
      case 'C': return 'text-amber-600 dark:text-amber-400 bg-amber-100 dark:bg-amber-900';
      case 'D': return 'text-red-600 dark:text-red-400 bg-red-100 dark:bg-red-900';
      default: return 'text-sage-600 bg-sage-100';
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

  return (
    <div className="min-h-screen bg-sage-50 py-8 px-4">
      <div className="container-main max-w-7xl">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 mb-6">
            <div>
              <h1 className="text-3xl font-bold text-sage-900">Wellness Recommendations</h1>
              <p className="text-sage-600 mt-1">Your assessment-based plan first, then a general Ayurvedic reference library</p>
            </div>
            <div className="flex items-center gap-3">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-sage-400" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search formulations, herbs, diets..."
                  className="input pl-10 w-64 lg:w-80"
                />
              </div>
              <select
                value={selectedDosha}
                onChange={(e) => setSelectedDosha(e.target.value as any)}
                className="input w-40"
              >
                <option value="all">All Doshas</option>
                <option value="vata">Vata</option>
                <option value="pitta">Pitta</option>
                <option value="kapha">Kapha</option>
              </select>
            </div>
          </div>

          {/* Tabs */}
          <div className="flex flex-wrap gap-2 border-b border-sage-200 pb-2">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={clsx(
                  'flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium transition-all',
                  activeTab === tab.id
                    ? 'bg-ayurveda-500 text-white shadow-sm'
                    : 'text-sage-600 hover:bg-sage-50 hover:text-sage-900'
                )}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
                <Badge variant={activeTab === tab.id ? 'secondary' : 'outline'} size="sm">
                  {tab.count}
                </Badge>
              </button>
            ))}
          </div>
        </motion.div>

        {/* Your Plan — real recommendations from the API */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.05 }}
          className="mb-8"
        >
          <Card variant="elevated" padding="lg" data-testid="your-plan">
            <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
              <div>
                <h2 className="font-semibold text-sage-900">Your Plan</h2>
                <p className="text-sm text-sage-500">
                  {myRecommendations.length} recommendation{myRecommendations.length === 1 ? '' : 's'}{' '}
                  built from your assessment answers — each one shows why it's here.
                </p>
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                {planContext?.prakriti && (
                  <Badge variant="vata" size="sm">
                    <Brain className="w-3 h-3" /> Prakriti: {planContext.prakriti}
                  </Badge>
                )}
                {planContext?.vikriti && (
                  <Badge variant="pitta" size="sm">
                    <Target className="w-3 h-3" /> Vikriti: {planContext.vikriti}
                  </Badge>
                )}
                <Button variant="ghost" size="sm" onClick={() => navigate('/results')}>
                  See full result <ChevronRight className="w-4 h-4" />
                </Button>
              </div>
            </div>

            {planError && (
              <p className="text-sm text-red-600 dark:text-red-400 mb-3">{planError}</p>
            )}

            {myRecommendations.length === 0 ? (
              <div className="text-center py-6">
                <p className="text-sage-600 mb-4">
                  No personal recommendations yet — complete an assessment and your plan
                  appears here automatically.
                </p>
                <Button onClick={() => navigate('/assessment')}>
                  Take the assessment
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {myRecommendations.map((rec) => (
                  <div
                    key={rec.id}
                    className="p-4 rounded-xl border border-sage-200 bg-card"
                    data-testid="plan-item"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <p className="font-medium text-sage-900">{rec.title}</p>
                          <Badge variant="outline" size="sm" className="capitalize">{rec.type}</Badge>
                          <Badge
                            variant={rec.priority === 'critical' ? 'error' : rec.priority === 'high' ? 'warning' : 'secondary'}
                            size="sm"
                          >
                            {rec.priority}
                          </Badge>
                        </div>
                        {rec.description && (
                          <p className="text-sm text-sage-600 mt-1.5 leading-relaxed">{rec.description}</p>
                        )}
                        {rec.reasoning && (
                          <p className="text-xs text-ayurveda-800 dark:text-ayurveda-300 bg-ayurveda-50 dark:bg-ayurveda-950 border border-ayurveda-100 rounded-lg px-3 py-2 mt-2">
                            {rec.reasoning}
                          </p>
                        )}
                        {Array.isArray(rec.food_items) && rec.food_items.length > 0 && (
                          <p className="text-xs text-sage-600 mt-2">
                            <span className="font-medium">Include:</span> {rec.food_items.join(', ')}
                          </p>
                        )}
                        {Array.isArray(rec.foods_to_avoid) && rec.foods_to_avoid.length > 0 && (
                          <p className="text-xs text-sage-600 mt-1">
                            <span className="font-medium">Ease off:</span> {rec.foods_to_avoid.join(', ')}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}

            <p className="text-xs text-sage-500 mt-4 pt-4 border-t border-sage-100">
              These are traditional wellness suggestions from fixed rules, not prescriptions.
              Nothing here replaces a clinician, and you should never stop a prescribed
              medicine because of something on this page.
            </p>
          </Card>
        </motion.div>

        {/* Reference library — clearly not a personal recommendation */}
        <div className="mb-6 p-4 rounded-xl bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-900 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-amber-900 dark:text-amber-100">
            <p className="font-semibold mb-1">Reference library — not picked for you</p>
            <p className="leading-relaxed">
              The tabs below are a general Ayurvedic reference (textbook formulations, herbs,
              diets and routines). They are <strong>not</strong> selected based on your answers,
              and they include no interaction or contraindication checks against your medicines,
              allergies or conditions. Read them as background information only — check with a
              qualified practitioner and your doctor before using any herb or formulation.
            </p>
          </div>
        </div>

        {/* Content */}
        <AnimatePresence mode="wait">
          {activeTab === 'formulations' && (
            <motion.div
              key="formulations"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="grid md:grid-cols-2 lg:grid-cols-3 gap-5"
            >
              {filteredFormulations.map((formulation, i) => (
                <motion.div
                  key={formulation.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="bg-card rounded-2xl border border-sage-200 hover:shadow-lg transition-shadow p-5"
                >
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <h3 className="font-semibold text-sage-900">{formulation.name}</h3>
                      <p className="text-sm text-sage-500 font-devanagari">{formulation.sanskrit}</p>
                    </div>
                    <Badge variant="outline" className={getEvidenceColor(formulation.evidence_grade)}>
                      Grade {formulation.evidence_grade}
                    </Badge>
                  </div>

                  <p className="text-sm text-sage-600 mb-3"><strong>Source:</strong> {formulation.source_text}</p>

                  <div className="space-y-2 mb-3">
                    <p className="text-sm text-sage-600"><strong>Dosage:</strong> {formulation.dosage}</p>
                    <p className="text-sm text-sage-600"><strong>Anupana:</strong> {formulation.anupana.join(', ')}</p>
                  </div>

                  <div className="mb-3">
                    <p className="text-xs font-medium text-sage-700 mb-1">Indications:</p>
                    <div className="flex flex-wrap gap-1">
                      {formulation.indications.map((indication, idx) => (
                        <Badge key={idx} variant="secondary" size="sm">{indication}</Badge>
                      ))}
                    </div>
                  </div>

                  <div className="pt-3 border-t border-sage-100">
                    <p className="text-xs font-medium text-sage-700 mb-1">Contraindications:</p>
                    <div className="flex flex-wrap gap-1">
                      {formulation.contraindications.map((contra, idx) => (
                        <Badge key={idx} variant="error" size="sm">{contra}</Badge>
                      ))}
                    </div>
                  </div>
                </motion.div>
              ))}
            </motion.div>
          )}

          {activeTab === 'herbs' && (
            <motion.div
              key="herbs"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="grid md:grid-cols-2 lg:grid-cols-3 gap-5"
            >
              {filteredHerbs.map((herb, i) => (
                <motion.div
                  key={herb.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="bg-card rounded-2xl border border-sage-200 hover:shadow-lg transition-shadow p-5"
                >
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <h3 className="font-semibold text-sage-900">{herb.name}</h3>
                      <p className="text-sm text-sage-500 font-devanagari">{herb.sanskrit}</p>
                      <p className="text-xs text-sage-400 italic">{herb.latin}</p>
                    </div>
                    <Badge variant="outline" className={getEvidenceColor(herb.evidence_grade)}>
                      Grade {herb.evidence_grade}
                    </Badge>
                  </div>

                  <div className="flex gap-1 mb-3">
                    {Object.entries(herb.dosha_effect).map(([dosha, effect]) => (
                      <Badge key={dosha} variant={getDoshaColor(dosha) as any} size="sm">
                        {dosha}: {effect}
                      </Badge>
                    ))}
                  </div>

                  <p className="text-sm text-sage-600 mb-2"><strong>Rasa:</strong> {herb.rasa.join(', ')}</p>
                  <p className="text-sm text-sage-600 mb-2"><strong>Virya:</strong> {herb.virya}</p>
                  <p className="text-sm text-sage-600 mb-2"><strong>Vipaka:</strong> {herb.vipaka}</p>

                  <div className="mb-3">
                    <p className="text-xs font-medium text-sage-700 mb-1">Indications:</p>
                    <div className="flex flex-wrap gap-1">
                      {herb.indications.map((indication, idx) => (
                        <Badge key={idx} variant="secondary" size="sm">{indication}</Badge>
                      ))}
                    </div>
                  </div>

                  <div className="pt-3 border-t border-sage-100">
                    <p className="text-xs font-medium text-sage-700 mb-1">Contraindications:</p>
                    <div className="flex flex-wrap gap-1">
                      {herb.contraindications.map((contra, idx) => (
                        <Badge key={idx} variant="error" size="sm">{contra}</Badge>
                      ))}
                    </div>
                  </div>
                </motion.div>
              ))}
            </motion.div>
          )}

          {activeTab === 'diet' && (
            <motion.div
              key="diet"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="space-y-5"
            >
              {filteredDiet.map((diet, i) => (
                <motion.div
                  key={diet.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className={clsx('p-5 rounded-2xl border', diet.category === 'pathya' ? 'bg-green-50 dark:bg-green-950 border-green-200 dark:border-green-900' : 'bg-red-50 dark:bg-red-950 border-red-200 dark:border-red-900')}
                >
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <h3 className="font-semibold text-sage-900">{diet.title}</h3>
                      <p className="text-sm text-sage-500">{diet.explanation}</p>
                    </div>
                    <Badge variant={diet.category === 'pathya' ? 'success' : 'error'}>
                      {diet.category === 'pathya' ? '✓ Pathya (Favorable)' : '✗ Apathya (Avoid)'}
                    </Badge>
                  </div>

                  <div className="grid md:grid-cols-2 gap-6">
                    <div>
                      <h4 className="font-medium text-sage-900 mb-2 flex items-center gap-2">
                        <Leaf className="w-4 h-4 text-green-600 dark:text-green-400" />
                        Foods to Favor
                      </h4>
                      <ul className="space-y-2">
                        {diet.foods.map((food, idx) => (
                          <li key={idx} className="flex items-start gap-2 text-sm text-sage-700">
                            <span className="w-1.5 h-1.5 rounded-full mt-2 flex-shrink-0 bg-green-500" />
                            <span>{food}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <h4 className="font-medium text-sage-900 mb-2 flex items-center gap-2">
                        <Shield className="w-4 h-4 text-red-600 dark:text-red-400" />
                        Foods to Avoid
                      </h4>
                      <ul className="space-y-2">
                        {diet.foods_to_avoid.map((food, idx) => (
                          <li key={idx} className="flex items-start gap-2 text-sm text-sage-700">
                            <span className="w-1.5 h-1.5 rounded-full mt-2 flex-shrink-0 bg-red-500" />
                            <span>{food}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </motion.div>
              ))}
            </motion.div>
          )}

          {activeTab === 'lifestyle' && (
            <motion.div
              key="lifestyle"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="space-y-5"
            >
              {filteredLifestyle.map((routine, i) => (
                <motion.div
                  key={routine.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="bg-card rounded-2xl border border-sage-200 hover:shadow-lg transition-shadow p-5"
                >
                  <div className="flex items-start justify-between mb-4">
                    <div>
                      <h3 className="font-semibold text-sage-900">{routine.title}</h3>
                      <p className="text-sm text-sage-500 capitalize">{routine.dosha}-pacifying routine</p>
                    </div>
                    <Badge variant={getDoshaColor(routine.dosha) as any}>
                      {routine.dosha.toUpperCase()}
                    </Badge>
                  </div>

                  <div className="space-y-2">
                    {routine.recommendations.map((rec, idx) => (
                      <div key={idx} className="flex items-start gap-3 p-3 bg-sage-50 rounded-xl">
                        <div className="w-8 h-8 rounded-lg bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center flex-shrink-0">
                          <Sun className="w-4 h-4 text-ayurveda-600 dark:text-ayurveda-400" />
                        </div>
                        <p className="text-sage-700 mt-0.5">{rec}</p>
                      </div>
                    ))}
                  </div>
                </motion.div>
              ))}
            </motion.div>
          )}
        </AnimatePresence>

        {filteredFormulations.length === 0 && filteredHerbs.length === 0 && filteredDiet.length === 0 && filteredLifestyle.length === 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-center py-12"
          >
            <Search className="w-12 h-12 mx-auto mb-4 text-sage-300" />
            <h3 className="text-lg font-medium text-sage-900 mb-2">No recommendations found</h3>
            <p className="text-sage-600">Try adjusting your search or filter criteria</p>
          </motion.div>
        )}
      </div>
    </div>
  );
}
