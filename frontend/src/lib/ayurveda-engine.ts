/**
 * Ayurvedic Engine - Core Logic for Formulations, Treatments, and Safety
 * Based on Classical Texts: Charaka Samhita, Sushruta Samhita, Ashtanga Hridaya
 */

import type {
  Herb,
  Formulation,
  PatientProfile,
  Diagnosis,
  PrescribedFormulation,
  DietRecommendation,
  DietItem,
  LifestyleRecommendation,
  DoshaType,
  AgniType,
  KoshthaType,
} from '../types/ayurveda';

// ============================================================================
// HERB DATABASE (Curated from Classical Texts)
// ============================================================================

export const HERB_DATABASE: Herb[] = [
  // VATA-PACIFYING HERBS
  {
    id: 'ashwagandha',
    name: 'Ashwagandha',
    sanskritName: 'अश्वगन्धा',
    latinName: 'Withania somnifera',
    rasa: ['tikta', 'kashaya', 'madhura'],
    virya: 'ushna',
    vipaka: 'madhura',
    prabhava: ['Balya', 'Rasayana', 'Vajikarana', 'Nidrajanana'],
    guna: ['laghu', 'snigdha'],
    doshaEffect: { vata: 'decreases', pitta: 'increases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'asthi', 'majja', 'shukra'],
    srotasTarget: ['mamsavaha', 'majjavaha', 'shukravaha'],
    indications: ['Vata disorders', 'Fatigue', 'Insomnia', 'Anxiety', 'Muscle weakness', 'Infertility', 'Old age debility', 'Stress'],
    contraindications: ['Pregnancy', 'Hyperthyroidism', 'Autoimmune conditions (relative)', 'Surgery (stop 2 weeks prior)'],
    dosage: {
      adult: '3-6 g churna daily, or 500-1000 mg extract',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Warm milk', 'Ghee', 'Honey', 'Warm water'],
    form: ['churna', 'vati', 'rasayan', 'ghrita'],
    safetyClass: 'A',
    source: 'charaka',
  },
  {
    id: 'shatavari',
    name: 'Shatavari',
    sanskritName: 'शतावरी',
    latinName: 'Asparagus racemosus',
    rasa: ['madhura', 'tikta'],
    virya: 'shita',
    vipaka: 'madhura',
    prabhava: ['Rasayana', 'Stanyajanana', 'Shukrala', 'Vrushya'],
    guna: ['guru', 'snigdha'],
    doshaEffect: { vata: 'decreases', pitta: 'decreases', kapha: 'increases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'shukra'],
    srotasTarget: ['rasavaha', 'stanyavaha', 'shukravaha'],
    indications: ['Female reproductive disorders', 'Menopause', 'Lactation support', 'Acidity', 'Ulcers', 'Vata-Pitta disorders'],
    contraindications: ['Estrogen-sensitive conditions', 'Kapha excess', 'Ama conditions'],
    dosage: {
      adult: '3-6 g churna daily, or 1-2 g extract',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Milk', 'Ghee', 'Warm water'],
    form: ['churna', 'vati', 'ghrita', 'kwath'],
    safetyClass: 'A',
    source: 'charaka',
  },
  {
    id: 'bala',
    name: 'Bala',
    sanskritName: 'बला',
    latinName: 'Sida cordifolia',
    rasa: ['madhura'],
    virya: 'shita',
    vipaka: 'madhura',
    prabhava: ['Balya', 'Brmhana', 'Vrushya', 'Grahi'],
    guna: ['laghu', 'snigdha', 'picchila'],
    doshaEffect: { vata: 'decreases', pitta: 'decreases', kapha: 'increases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'asthi', 'majja', 'shukra'],
    srotasTarget: ['mamsavaha', 'majjavaha', 'shukravaha'],
    indications: ['Vata disorders', 'Paralysis', 'Facial palsy', 'Muscle wasting', 'General debility', 'Urinary disorders'],
    contraindications: ['Kapha excess', 'Ama conditions'],
    dosage: {
      adult: '3-6 g churna daily',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Milk', 'Ghee'],
    form: ['churna', 'vati', 'taila', 'kwath'],
    safetyClass: 'A',
    source: 'charaka',
  },

  // PITTA-PACIFYING HERBS
  {
    id: 'amalaki',
    name: 'Amalaki / Amla',
    sanskritName: 'आमलकी',
    latinName: 'Emblica officinalis',
    rasa: ['amla', 'madhura', 'kashaya', 'tikta', 'katu'],
    virya: 'shita',
    vipaka: 'madhura',
    prabhava: ['Rasayana', 'Vrishya', 'Chakshushya', 'Hridya'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'decreases', pitta: 'decreases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'asthi', 'majja', 'shukra'],
    srotasTarget: ['rasavaha', 'raktavaha', 'mamsavaha', 'medovaha'],
    indications: ['Pitta disorders', 'Acidity', 'Bleeding disorders', 'Diabetes', 'Eye disorders', 'Hair loss', 'Premature aging', 'Rasayana'],
    contraindications: ['Severe Vata disorders', 'Cold conditions'],
    dosage: {
      adult: '3-6 g churna daily, or 5-10 ml fresh juice',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Water', 'Honey', 'Ghee'],
    form: ['churna', 'rasayan', 'kwath', 'asava', 'arishta'],
    safetyClass: 'A',
    source: 'charaka',
  },
  {
    id: 'guduchi',
    name: 'Guduchi / Giloy',
    sanskritName: 'गुडुची',
    latinName: 'Tinospora cordifolia',
    rasa: ['tikta', 'kashaya'],
    virya: 'ushna',
    vipaka: 'madhura',
    prabhava: ['Rasayana', 'Jvarahara', 'Dipana', 'Medhya', 'Vrishya'],
    guna: ['laghu', 'snigdha'],
    doshaEffect: { vata: 'balances', pitta: 'decreases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'asthi', 'majja', 'shukra'],
    srotasTarget: ['rasavaha', 'raktavaha', 'manovaha'],
    indications: ['Fever', 'Diabetes', 'Skin diseases', 'Jaundice', 'Gout', 'Rheumatoid arthritis', 'Immunity', 'Post-viral fatigue'],
    contraindications: ['Autoimmune conditions (relative)', 'Pregnancy (high dose)'],
    dosage: {
      adult: '2-4 g churna daily, or 15-30 ml kwath',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Water', 'Honey', 'Ghee'],
    form: ['churna', 'kwath', 'satva', 'vati', 'ghrita'],
    safetyClass: 'A',
    source: 'charaka',
  },
  {
    id: 'shatavari_ghrita',
    name: 'Shatavari Ghrita',
    sanskritName: 'शतावरी घृत',
    latinName: 'Asparagus racemosus in ghee',
    rasa: ['madhura', 'tikta'],
    virya: 'shita',
    vipaka: 'madhura',
    prabhava: ['Rasayana', 'Vrushya', 'Chakshushya', 'Medhya'],
    guna: ['guru', 'snigdha', 'mridu'],
    doshaEffect: { vata: 'decreases', pitta: 'decreases', kapha: 'increases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'majja', 'shukra'],
    srotasTarget: ['rasavaha', 'raktavaha', 'manovaha', 'shukravaha'],
    indications: ['Pitta disorders', 'Acidity', 'Ulcers', 'Eye disorders', 'Female reproductive health', 'Infertility', 'Rasayana'],
    contraindications: ['Kapha excess', 'Obesity', 'High cholesterol'],
    dosage: {
      adult: '5-10 g daily',
      child: '1-2 g daily',
      elderly: '3-5 g daily',
    },
    anupana: ['Warm milk', 'Warm water'],
    form: ['ghrita'],
    safetyClass: 'B',
    source: 'ashtanga',
  },

  // KAPHA-PACIFYING HERBS
  {
    id: 'trikatu',
    name: 'Trikatu',
    sanskritName: 'त्रिकटु',
    latinName: 'Piper nigrum + Piper longum + Zingiber officinale',
    rasa: ['katu'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Dipana', 'Pachana', 'Kaphahara', 'Vatanulomana', 'Amapachana'],
    guna: ['laghu', 'ruksha', 'tikshna'],
    doshaEffect: { vata: 'balances', pitta: 'increases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas'],
    srotasTarget: ['annavaha', 'pranavaha', 'medovaha'],
    indications: ['Kapha disorders', 'Low digestion', 'Ama', 'Respiratory congestion', 'Obesity', 'High cholesterol', 'Sinusitis'],
    contraindications: ['Pitta excess', 'Ulcers', 'Acidity', 'Bleeding disorders', 'Pregnancy'],
    dosage: {
      adult: '125-500 mg daily (as churna)',
      child: '60-125 mg daily',
      elderly: '60-125 mg daily',
    },
    anupana: ['Honey', 'Warm water'],
    form: ['churna', 'vati'],
    safetyClass: 'B',
    source: 'charaka',
  },
  {
    id: 'guggulu',
    name: 'Guggulu',
    sanskritName: 'गुग्गुलु',
    latinName: 'Commiphora mukul',
    rasa: ['katu', 'tikta', 'kashaya', 'madhura'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Lekhana', 'Medohara', 'Vatanulomana', 'Shothahara', 'Rasayana'],
    guna: ['laghu', 'ruksha', 'sukshma', 'tikshna'],
    doshaEffect: { vata: 'balances', pitta: 'increases', kapha: 'decreases' },
    dhatuTarget: ['medas', 'mamsa', 'asthi', 'majja'],
    srotasTarget: ['medovaha', 'mamsavaha', 'asthivaha', 'raktavaha'],
    indications: ['Obesity', 'High cholesterol', 'Arthritis', 'Gout', 'Skin diseases', 'Sinusitis', 'Tumors', 'Vata-Kapha disorders'],
    contraindications: ['Pitta excess', 'Pregnancy', 'Bleeding disorders', 'Thyroid medication interaction'],
    dosage: {
      adult: '500 mg - 1 g daily (purified)',
      child: '125-250 mg daily',
      elderly: '250-500 mg daily',
    },
    anupana: ['Warm water', 'Triphala kwath', 'Gomutra'],
    form: ['vati', 'churna', 'ghrita'],
    safetyClass: 'B',
    source: 'sushruta',
  },
  {
    id: 'punarnava',
    name: 'Punarnava',
    sanskritName: 'पुनर्नवा',
    latinName: 'Boerhavia diffusa',
    rasa: ['tikta', 'kashaya', 'madhura'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Shothahara', 'Mutrala', 'Hridya', 'Kaphahara', 'Vatanulomana'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'balances', pitta: 'balances', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'mutra'],
    srotasTarget: ['mutravaha', 'rasavaha', 'raktavaha', 'medovaha'],
    indications: ['Edema', 'Kidney disorders', 'Liver disorders', 'Heart failure', 'Anemia', 'Obesity', 'Urinary disorders'],
    contraindications: ['Pregnancy', 'Severe dehydration', 'Electrolyte imbalance'],
    dosage: {
      adult: '3-6 g churna daily, or 10-20 ml juice',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Water', 'Honey'],
    form: ['churna', 'kwath', 'arishta', 'vati'],
    safetyClass: 'A',
    source: 'charaka',
  },

  // TRI-DOSHIC / BALANCING HERBS
  {
    id: 'triphala',
    name: 'Triphala',
    sanskritName: 'त्रिफला',
    latinName: 'Terminalia chebula + Terminalia bellirica + Emblica officinalis',
    rasa: ['madhura', 'amla', 'kashaya', 'tikta', 'katu'],
    virya: 'ushna',
    vipaka: 'madhura',
    prabhava: ['Rasayana', 'Chakshushya', 'Dipana', 'Pachana', 'Anulomana', 'Tridoshahara'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'balances', pitta: 'balances', kapha: 'balances' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'asthi', 'majja', 'shukra'],
    srotasTarget: ['annavaha', 'purishavaha', 'rasavaha', 'raktavaha'],
    indications: ['Constipation', 'Detoxification', 'Eye disorders', 'Diabetes', 'Skin diseases', 'Rasayana', 'General tonic', 'Digestive health'],
    contraindications: ['Pregnancy (high dose)', 'Diarrhea', 'Severe Vata'],
    dosage: {
      adult: '3-6 g churna at bedtime',
      child: '1-2 g churna at bedtime',
      elderly: '2-3 g churna at bedtime',
    },
    anupana: ['Warm water', 'Honey', 'Ghee'],
    form: ['churna', 'kwath', 'vati', 'ghrita', 'taila'],
    safetyClass: 'A',
    source: 'charaka',
  },
  {
    id: 'brahmi',
    name: 'Brahmi',
    sanskritName: 'ब्राह्मी',
    latinName: 'Bacopa monnieri',
    rasa: ['tikta', 'kashaya', 'madhura'],
    virya: 'shita',
    vipaka: 'madhura',
    prabhava: ['Medhya', 'Rasayana', 'Nidrajanana', 'Vatahara', 'Pittahara'],
    guna: ['laghu', 'snigdha', 'mridu'],
    doshaEffect: { vata: 'decreases', pitta: 'decreases', kapha: 'increases' },
    dhatuTarget: ['majja', 'shukra', 'rasa', 'rakta'],
    srotasTarget: ['manovaha', 'majjavaha', 'shukravaha'],
    indications: ['Memory enhancement', 'Anxiety', 'Insomnia', 'Epilepsy', 'Cognitive decline', 'Stress', 'ADHD'],
    contraindications: ['Bradycardia', 'Thyroid medication interaction', 'Sedative interaction'],
    dosage: {
      adult: '2-4 g churna daily, or 300-450 mg extract',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Milk', 'Ghee', 'Honey', 'Water'],
    form: ['churna', 'vati', 'ghrita', 'arishta'],
    safetyClass: 'A',
    source: 'charaka',
  },
  {
    id: 'haritaki',
    name: 'Haritaki',
    sanskritName: 'हरितकी',
    latinName: 'Terminalia chebula',
    rasa: ['kashaya', 'madhura', 'amla', 'tikta', 'katu'],
    virya: 'ushna',
    vipaka: 'madhura',
    prabhava: ['Rasayana', 'Chakshushya', 'Dipana', 'Pachana', 'Anulomana', 'Vatanulomana'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'balances', pitta: 'balances', kapha: 'balances' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'medas', 'asthi', 'majja', 'shukra'],
    srotasTarget: ['annavaha', 'purishavaha', 'pranavaha', 'raktavaha'],
    indications: ['Constipation', 'Digestive disorders', 'Respiratory disorders', 'Skin diseases', 'Eye disorders', 'Rasayana', 'Wound healing'],
    contraindications: ['Pregnancy', 'Dehydration', 'Severe Vata', 'Emaciation'],
    dosage: {
      adult: '2-5 g churna daily',
      child: '500 mg - 1 g daily',
      elderly: '1-2 g churna daily',
    },
    anupana: ['Warm water', 'Honey', 'Ghee', 'Jaggery'],
    form: ['churna', 'vati', 'kwath', 'rasayan'],
    safetyClass: 'A',
    source: 'charaka',
  },

  // DIGESTIVE HERBS
  {
    id: 'hingu',
    name: 'Hingu / Asafoetida',
    sanskritName: 'हींगु',
    latinName: 'Ferula asafoetida',
    rasa: ['katu'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Dipana', 'Pachana', 'Vatanulomana', 'Krimighna', 'Shulahara'],
    guna: ['laghu', 'ruksha', 'tikshna', 'vikasi'],
    doshaEffect: { vata: 'decreases', pitta: 'increases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'mamsa'],
    srotasTarget: ['annavaha', 'purishavaha'],
    indications: ['Gas', 'Bloating', 'Abdominal pain', 'IBS', 'Intestinal worms', 'Respiratory disorders', 'Hysteria'],
    contraindications: ['Pitta excess', 'Ulcers', 'Bleeding disorders', 'Pregnancy (high dose)'],
    dosage: {
      adult: '60-125 mg daily (fried)',
      child: '30-60 mg daily',
      elderly: '30-60 mg daily',
    },
    anupana: ['Warm water', 'Buttermilk'],
    form: ['churna', 'vati'],
    safetyClass: 'B',
    source: 'charaka',
  },
  {
    id: 'ajwain',
    name: 'Ajwain',
    sanskritName: 'अजवाइन',
    latinName: 'Trachyspermum ammi',
    rasa: ['katu', 'tikta'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Dipana', 'Pachana', 'Vatanulomana', 'Shulahara', 'Krimighna'],
    guna: ['laghu', 'ruksha', 'tikshna'],
    doshaEffect: { vata: 'decreases', pitta: 'increases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'mamsa'],
    srotasTarget: ['annavaha', 'purishavaha'],
    indications: ['Indigestion', 'Gas', 'Bloating', 'Abdominal colic', 'Loss of appetite', 'Respiratory congestion'],
    contraindications: ['Pitta excess', 'Ulcers', 'Pregnancy (high dose)'],
    dosage: {
      adult: '1-3 g daily',
      child: '250-500 mg daily',
      elderly: '500 mg - 1 g daily',
    },
    anupana: ['Warm water', 'Salt'],
    form: ['churna', 'vati', 'arka'],
    safetyClass: 'A',
    source: 'bhavaprakasha',
  },

  // RESPIRATORY HERBS
  {
    id: 'vasaka',
    name: 'Vasaka / Adulsa',
    sanskritName: 'वासा',
    latinName: 'Adhatoda vasica',
    rasa: ['tikta', 'kashaya'],
    virya: 'shita',
    vipaka: 'katu',
    prabhava: ['Kaphahara', 'Pittahara', 'Shwasahara', 'Kasahara', 'Raktapittahara'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'increases', pitta: 'decreases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa'],
    srotasTarget: ['pranavaha', 'raktavaha'],
    indications: ['Cough', 'Asthma', 'Bronchitis', 'Tuberculosis', 'Bleeding disorders', 'Kapha-Pitta disorders'],
    contraindications: ['Vata excess', 'Pregnancy', 'Dry cough'],
    dosage: {
      adult: '10-20 ml fresh juice, or 3-6 g churna',
      child: '5-10 ml fresh juice, or 1-2 g churna',
      elderly: '5-10 ml fresh juice, or 2-3 g churna',
    },
    anupana: ['Honey', 'Warm water'],
    form: ['kwath', 'asava', 'arishta', 'churna', 'avaleha'],
    safetyClass: 'B',
    source: 'charaka',
  },
  {
    id: 'tulsi',
    name: 'Tulsi / Holy Basil',
    sanskritName: 'तुलसी',
    latinName: 'Ocimum sanctum',
    rasa: ['katu', 'tikta'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Kaphahara', 'Vatanulomana', 'Krimighna', 'Hridya', 'Shwasahara', 'Kasahara'],
    guna: ['laghu', 'ruksha', 'tikshna'],
    doshaEffect: { vata: 'decreases', pitta: 'increases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa'],
    srotasTarget: ['pranavaha', 'raktavaha', 'manovaha'],
    indications: ['Cough', 'Cold', 'Asthma', 'Fever', 'Stress', 'Anxiety', 'Immunity', 'Diabetes'],
    contraindications: ['Pregnancy (high dose)', 'Bleeding disorders', 'Surgery (stop 2 weeks prior)', 'Hypothyroidism'],
    dosage: {
      adult: '5-10 ml fresh juice, or 2-4 g churna',
      child: '2-5 ml fresh juice, or 1-2 g churna',
      elderly: '3-5 ml fresh juice, or 1-2 g churna',
    },
    anupana: ['Honey', 'Warm water', 'Ginger juice'],
    form: ['churna', 'kwath', 'swarasa', 'vati', 'taila'],
    safetyClass: 'A',
    source: 'charaka',
  },

  // METABOLIC / DIABETES HERBS
  {
    id: 'gudmar',
    name: 'Gudmar / Meshashringi',
    sanskritName: 'गुडमार',
    latinName: 'Gymnema sylvestre',
    rasa: ['tikta', 'kashaya'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Madhunashini', 'Pramehahara', 'Kaphahara', 'Medohara'],
    guna: ['guru', 'ruksha'],
    doshaEffect: { vata: 'increases', pitta: 'balances', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'medas'],
    srotasTarget: ['annavaha', 'medovaha', 'mutravaha'],
    indications: ['Diabetes', 'Sugar cravings', 'Obesity', 'High cholesterol'],
    contraindications: ['Hypoglycemia', 'Pregnancy', 'Insulin therapy (monitor closely)'],
    dosage: {
      adult: '2-4 g churna daily',
      child: '500 mg - 1 g daily',
      elderly: '1-2 g daily',
    },
    anupana: ['Water', 'Buttermilk'],
    form: ['churna', 'vati', 'kwath'],
    safetyClass: 'B',
    source: 'sushruta',
  },
  {
    id: 'nishamalaki',
    name: 'Nishamalaki',
    sanskritName: 'निशामलकी',
    latinName: 'Curcuma longa + Emblica officinalis',
    rasa: ['tikta', 'kashaya', 'amla', 'katu'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Pramehahara', 'Chakshushya', 'Rasayana', 'Kaphahara', 'Medohara'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'balances', pitta: 'balances', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'medas', 'mamsa'],
    srotasTarget: ['annavaha', 'medovaha', 'mutravaha', 'rasavaha'],
    indications: ['Diabetes', 'Diabetic complications', 'Eye disorders', 'Skin diseases', 'Obesity'],
    contraindications: ['Hypoglycemia', 'Gallstones', 'Bile duct obstruction'],
    dosage: {
      adult: '3-6 g churna daily',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Water', 'Honey'],
    form: ['churna', 'vati'],
    safetyClass: 'A',
    source: 'bhavaprakasha',
  },

  // SKIN HERBS
  {
    id: 'neem',
    name: 'Neem',
    sanskritName: 'निम्ब',
    latinName: 'Azadirachta indica',
    rasa: ['tikta', 'kashaya'],
    virya: 'shita',
    vipaka: 'katu',
    prabhava: ['Krimighna', 'Kushtaghna', 'Pittahara', 'Kaphahara', 'Raktashodhaka', 'Vranaropana'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'increases', pitta: 'decreases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'twak'],
    srotasTarget: ['rasavaha', 'raktavaha', 'mamsavaha', 'svedavaha'],
    indications: ['Skin diseases', 'Acne', 'Eczema', 'Psoriasis', 'Wound healing', 'Diabetes', 'Dental disorders', 'Parasites'],
    contraindications: ['Pregnancy', 'Vata excess', 'Infants', 'Male fertility (high dose)'],
    dosage: {
      adult: '2-4 g churna daily, or 10-20 ml juice',
      child: '500 mg - 1 g churna daily',
      elderly: '1-2 g churna daily',
    },
    anupana: ['Water', 'Honey'],
    form: ['churna', 'kwath', 'taila', 'lepa', 'vati', 'arishta'],
    safetyClass: 'B',
    source: 'charaka',
  },
  {
    id: 'manjishtha',
    name: 'Manjishtha',
    sanskritName: 'मञ्जिष्ठा',
    latinName: 'Rubia cordifolia',
    rasa: ['tikta', 'kashaya', 'madhura'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Raktashodhaka', 'Varnya', 'Kushtaghna', 'Shothahara', 'Pittahara'],
    guna: ['guru', 'ruksha'],
    doshaEffect: { vata: 'balances', pitta: 'decreases', kapha: 'decreases' },
    dhatuTarget: ['rasa', 'rakta', 'mamsa', 'twak'],
    srotasTarget: ['rasavaha', 'raktavaha', 'mamsavaha'],
    indications: ['Skin diseases', 'Blood purification', 'Acne', 'Hyperpigmentation', 'Wound healing', 'Menstrual disorders', 'Urinary disorders'],
    contraindications: ['Pregnancy', 'Severe Vata', 'Constipation'],
    dosage: {
      adult: '3-6 g churna daily',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Water', 'Honey', 'Milk'],
    form: ['churna', 'kwath', 'vati', 'taila', 'ghrita'],
    safetyClass: 'A',
    source: 'charaka',
  },

  // JOINT / MUSCULOSKELETAL HERBS
  {
    id: 'shallaki',
    name: 'Shallaki / Boswellia',
    sanskritName: 'शल्लकी',
    latinName: 'Boswellia serrata',
    rasa: ['tikta', 'kashaya', 'madhura'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Shothahara', 'Vedanasthapana', 'Vatanulomana', 'Sandhaniya'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'decreases', pitta: 'increases', kapha: 'decreases' },
    dhatuTarget: ['mamsa', 'asthi', 'majja', 'medas'],
    srotasTarget: ['mamsavaha', 'asthivaha', 'majjavaha'],
    indications: ['Arthritis', 'Joint pain', 'Inflammatory conditions', 'Ulcerative colitis', 'Asthma'],
    contraindications: ['Pregnancy', 'Bleeding disorders', 'Pitta excess'],
    dosage: {
      adult: '300-500 mg extract (standardized to 65% boswellic acids) 2-3 times daily',
      child: 'Not recommended',
      elderly: '250-300 mg extract 2 times daily',
    },
    anupana: ['Warm water', 'Milk'],
    form: ['vati', 'churna', 'extract'],
    safetyClass: 'B',
    source: 'modern',
  },
  {
    id: 'rasna',
    name: 'Rasna',
    sanskritName: 'रास्ना',
    latinName: 'Pluchea lanceolata',
    rasa: ['tikta', 'kashaya'],
    virya: 'ushna',
    vipaka: 'katu',
    prabhava: ['Vatahara', 'Shulahara', 'Shothahara', 'Deepana'],
    guna: ['laghu', 'ruksha'],
    doshaEffect: { vata: 'decreases', pitta: 'increases', kapha: 'decreases' },
    dhatuTarget: ['mamsa', 'asthi', 'majja'],
    srotasTarget: ['mamsavaha', 'asthivaha', 'majjavaha'],
    indications: ['Vata disorders', 'Joint pain', 'Paralysis', 'Facial palsy', 'Sciatica', 'Rheumatoid arthritis'],
    contraindications: ['Pitta excess', 'Pregnancy'],
    dosage: {
      adult: '3-6 g churna daily, or 20-40 ml kwath',
      child: '1-2 g churna daily',
      elderly: '2-3 g churna daily',
    },
    anupana: ['Warm water', 'Castor oil'],
    form: ['churna', 'kwath', 'vati', 'taila'],
    safetyClass: 'A',
    source: 'charaka',
  },
];

// ============================================================================
// CLASSICAL FORMULATIONS
// ============================================================================

export const CLASSICAL_FORMULATIONS: Formulation[] = [
  {
    id: 'avipattikar_churna',
    name: 'Avipattikar Churna',
    sanskritName: 'अविपत्तिकर चूर्ण',
    type: 'classical',
    sourceText: 'Ashtanga Hridaya, Chikitsa Sthana 12/15-16',
    herbs: [
      { herbId: 'sunthi', proportion: 1 }, // Ginger
      { herbId: 'maricha', proportion: 1 }, // Black pepper
      { herbId: 'pippali', proportion: 1 }, // Long pepper
      { herbId: 'haritaki', proportion: 1 },
      { herbId: 'vibhitaki', proportion: 1 },
      { herbId: 'amalaki', proportion: 1 },
      { herbId: 'mustaka', proportion: 1 }, // Nutgrass
      { herbId: 'vidanga', proportion: 1 }, // False black pepper
      { herbId: 'taj', proportion: 1 }, // Cinnamon
      { herbId: 'ela', proportion: 1 }, // Cardamom
      { herbId: 'patra', proportion: 1 }, // Cinnamon leaf
      { herbId: 'lavana', proportion: 8 }, // Rock salt (larger proportion)
    ],
    dosage: '3-6 g with warm water before meals',
    anupana: ['Warm water', 'Honey'],
    indications: ['Amlapitta (Hyperacidity)', 'GERD', 'Heartburn', 'Sour belching', 'Indigestion', 'Nausea', 'Constipation with acidity'],
    contraindications: ['Diarrhea', 'Ulcerative colitis (active)', 'Severe Vata', 'Hypertension (high salt)'],
    duration: '2-4 weeks',
    preparationNotes: 'All herbs powdered separately, then mixed. Salt added last.',
  },
  {
    id: 'triphala_churna',
    name: 'Triphala Churna',
    sanskritName: 'त्रिफला चूर्ण',
    type: 'classical',
    sourceText: 'Charaka Samhita, Chikitsa Sthana 1/3-4',
    herbs: [
      { herbId: 'haritaki', proportion: 1 },
      { herbId: 'vibhitaki', proportion: 1 },
      { herbId: 'amalaki', proportion: 1 },
    ],
    dosage: '3-6 g at bedtime with warm water',
    anupana: ['Warm water', 'Honey', 'Ghee'],
    indications: ['Constipation', 'Detoxification', 'Eye disorders', 'Diabetes', 'Skin diseases', 'Rasayana', 'Digestive tonic'],
    contraindications: ['Pregnancy (high dose)', 'Diarrhea', 'Severe Vata', 'Dehydration'],
    duration: 'Can be taken long-term as Rasayana',
  },
  {
    id: 'trikatu_churna',
    name: 'Trikatu Churna',
    sanskritName: 'त्रिकटु चूर्ण',
    type: 'classical',
    sourceText: 'Charaka Samhita, Chikitsa Sthana',
    herbs: [
      { herbId: 'sunthi', proportion: 1 },
      { herbId: 'maricha', proportion: 1 },
      { herbId: 'pippali', proportion: 1 },
    ],
    dosage: '125-500 mg with honey before meals',
    anupana: ['Honey', 'Warm water'],
    indications: ['Low digestion (Mandagni)', 'Ama', 'Kapha disorders', 'Respiratory congestion', 'Obesity', 'High cholesterol'],
    contraindications: ['Pitta excess', 'Ulcers', 'Acidity', 'Bleeding disorders', 'Pregnancy'],
    duration: '2-4 weeks',
  },
  {
    id: 'hingvashtak_churna',
    name: 'Hingvashtak Churna',
    sanskritName: 'हिंग्वष्टक चूर्ण',
    type: 'classical',
    sourceText: 'Bhaishajya Ratnavali, Grahani Roga Chikitsa',
    herbs: [
      { herbId: 'hingu', proportion: 1 },
      { herbId: 'sunthi', proportion: 1 },
      { herbId: 'pippali', proportion: 1 },
      { herbId: 'maricha', proportion: 1 },
      { herbId: 'ajwain', proportion: 1 },
      { herbId: 'jeeraka', proportion: 1 }, // Cumin
      { herbId: 'krishna_jeeraka', proportion: 1 }, // Black cumin
      { herbId: 'saindhava', proportion: 1 }, // Rock salt
    ],
    dosage: '1-3 g with warm water or ghee before meals',
    anupana: ['Warm water', 'Ghee', 'Buttermilk'],
    indications: ['Vata disorders of digestion', 'Gas', 'Bloating', 'Abdominal pain', 'IBS', 'Constipation', 'Loss of appetite'],
    contraindications: ['Pitta excess', 'Ulcers', 'Bleeding disorders'],
    duration: '2-4 weeks',
  },
  {
    id: 'sitopaladi_churna',
    name: 'Sitopaladi Churna',
    sanskritName: 'सीतोपलादि चूर्ण',
    type: 'classical',
    sourceText: 'Charaka Samhita, Chikitsa Sthana 18/27-28',
    herbs: [
      { herbId: 'vanshalochana', proportion: 16 }, // Bamboo silica
      { herbId: 'pippali', proportion: 8 },
      { herbId: 'ela', proportion: 4 },
      { herbId: 'tvak', proportion: 2 }, // Cinnamon
      { herbId: 'sharkara', proportion: 1 }, // Sugar
    ],
    dosage: '2-4 g with honey 2-3 times daily',
    anupana: ['Honey', 'Ghee', 'Warm water'],
    indications: ['Cough', 'Cold', 'Asthma', 'Bronchitis', 'Tuberculosis', 'Weakness', 'Low immunity'],
    contraindications: ['Diabetes (high sugar content)', 'Kapha excess with ama'],
    duration: '2-4 weeks',
  },
  {
    id: 'talishadi_churna',
    name: 'Talishadi Churna',
    sanskritName: 'तालीसादि चूर्ण',
    type: 'classical',
    sourceText: 'Ashtanga Hridaya, Chikitsa Sthana 3/123-124',
    herbs: [
      { herbId: 'talisa_patra', proportion: 1 }, // Abies webbiana
      { herbId: 'pippali', proportion: 1 },
      { herbId: 'maricha', proportion: 1 },
      { herbId: 'sunthi', proportion: 1 },
      { herbId: 'vanshalochana', proportion: 1 },
      { herbId: 'ela', proportion: 1 },
      { herbId: 'tvak', proportion: 1 },
      { herbId: 'sharkara', proportion: 8 },
    ],
    dosage: '2-4 g with honey 2-3 times daily',
    anupana: ['Honey', 'Warm water'],
    indications: ['Cough', 'Asthma', 'Bronchitis', 'Hiccup', 'Breathlessness', 'Taste loss'],
    contraindications: ['Diabetes', 'High Kapha with ama'],
    duration: '2-4 weeks',
  },
  {
    id: 'chandraprabha_vati',
    name: 'Chandraprabha Vati',
    sanskritName: 'चन्द्रप्रभा वटी',
    type: 'classical',
    sourceText: 'Bhaishajya Ratnavali, Prameha Chikitsa',
    herbs: [
      { herbId: 'guggulu', proportion: 1 },
      { herbId: 'shilajatu', proportion: 1 },
      { herbId: 'haritaki', proportion: 1 },
      { herbId: 'vibhitaki', proportion: 1 },
      { herbId: 'amalaki', proportion: 1 },
      { herbId: 'mustaka', proportion: 1 },
      { herbId: 'daruharidra', proportion: 1 },
      { herbId: 'haridra', proportion: 1 },
      { herbId: 'vidanga', proportion: 1 },
      { herbId: 'pippali', proportion: 1 },
      { herbId: 'sunthi', proportion: 1 },
      { herbId: 'maricha', proportion: 1 },
      { herbId: 'tvak', proportion: 1 },
      { herbId: 'ela', proportion: 1 },
      { herbId: 'patra', proportion: 1 },
      { herbId: 'nagakeshara', proportion: 1 },
      { herbId: 'ati_visha', proportion: 1 }, // Aconite (purified)
      { herbId: 'vacha', proportion: 1 },
      { herbId: 'musta', proportion: 1 },
      { herbId: 'sharkara', proportion: 1 }, // Sugar
    ],
    dosage: '1-2 tablets (250-500 mg) 2-3 times daily',
    anupana: ['Warm water', 'Milk', 'Honey'],
    indications: ['Urinary disorders', 'Diabetes', 'Kidney stones', 'Prostate disorders', 'Menstrual disorders', 'General debility'],
    contraindications: ['Pregnancy', 'Severe Pitta', 'Bleeding disorders'],
    duration: '4-12 weeks',
  },
  {
    id: 'mahayogaraj_guggulu',
    name: 'Mahayogaraj Guggulu',
    sanskritName: 'महायोगराज गुग्गुलु',
    type: 'classical',
    sourceText: 'Bhaishajya Ratnavali, Vataroga Chikitsa',
    herbs: [
      { herbId: 'guggulu', proportion: 1 },
      { herbId: 'triphala', proportion: 1 },
      { herbId: 'trikatu', proportion: 1 },
      { herbId: 'pippali_mula', proportion: 1 },
      { herbId: 'citraka', proportion: 1 },
      { herbId: 'vidanga', proportion: 1 },
      { herbId: 'ajwain', proportion: 1 },
      { herbId: 'hingu', proportion: 1 },
      { herbId: 'sunthi', proportion: 1 },
      { herbId: 'pippali', proportion: 1 },
      { herbId: 'maricha', proportion: 1 },
      { herbId: 'vacha', proportion: 1 },
      { herbId: 'musta', proportion: 1 },
      { herbId: 'devadaru', proportion: 1 },
      { herbId: 'shati', proportion: 1 },
      { herbId: 'saindhava', proportion: 1 },
    ],
    dosage: '1-2 tablets (250-500 mg) 2-3 times daily',
    anupana: ['Warm water', 'Dashmoola kwath', 'Ghee'],
    indications: ['Vata disorders', 'Arthritis', 'Paralysis', 'Sciatica', 'Neurological disorders', 'Joint pain', 'Muscle wasting'],
    contraindications: ['Pitta excess', 'Pregnancy', 'Ulcers', 'Bleeding disorders'],
    duration: '4-12 weeks',
  },
  {
    id: 'kaishore_guggulu',
    name: 'Kaishore Guggulu',
    sanskritName: 'कैशोर गुग्गुलु',
    type: 'classical',
    sourceText: 'Bhaishajya Ratnavali, Kushta Chikitsa',
    herbs: [
      { herbId: 'guggulu', proportion: 1 },
      { herbId: 'triphala', proportion: 1 },
      { herbId: 'trikatu', proportion: 1 },
      { herbId: 'guduchi', proportion: 1 },
      { herbId: 'danti', proportion: 1 },
      { herbId: 'trivrit', proportion: 1 },
      { herbId: 'manjishtha', proportion: 1 },
      { herbId: 'haridra', proportion: 1 },
      { herbId: 'daruharidra', proportion: 1 },
      { herbId: 'nimba', proportion: 1 },
      { herbId: 'sariva', proportion: 1 },
    ],
    dosage: '1-2 tablets (250-500 mg) 2-3 times daily',
    anupana: ['Warm water', 'Triphala kwath'],
    indications: ['Skin diseases', 'Gout', 'Rheumatoid arthritis', 'Blood purification', 'Acne', 'Diabetic wounds'],
    contraindications: ['Pregnancy', 'Diarrhea', 'Severe Vata'],
    duration: '4-12 weeks',
  },
  {
    id: 'yogaraj_guggulu',
    name: 'Yogaraj Guggulu',
    sanskritName: 'योगराज गुग्गुलु',
    type: 'classical',
    sourceText: 'Bhaishajya Ratnavali, Vataroga Chikitsa',
    herbs: [
      { herbId: 'guggulu', proportion: 1 },
      { herbId: 'triphala', proportion: 1 },
      { herbId: 'trikatu', proportion: 1 },
      { herbId: 'pippali_mula', proportion: 1 },
      { herbId: 'citraka', proportion: 1 },
      { herbId: 'vidanga', proportion: 1 },
      { herbId: 'ajwain', proportion: 1 },
      { herbId: 'hingu', proportion: 1 },
      { herbId: 'sunthi', proportion: 1 },
      { herbId: 'pippali', proportion: 1 },
      { herbId: 'maricha', proportion: 1 },
      { herbId: 'vacha', proportion: 1 },
      { herbId: 'musta', proportion: 1 },
      { herbId: 'devadaru', proportion: 1 },
      { herbId: 'shati', proportion: 1 },
      { herbId: 'saindhava', proportion: 1 },
      { herbId: 'chitraka', proportion: 1 },
      { herbId: 'pippali', proportion: 1 },
    ],
    dosage: '1-2 tablets (250-500 mg) 2-3 times daily',
    anupana: ['Warm water', 'Dashmoola kwath', 'Ghee'],
    indications: ['Vata disorders', 'Arthritis', 'Joint pain', 'Sciatica', 'Paralysis', 'Neurological conditions'],
    contraindications: ['Pitta excess', 'Pregnancy', 'Ulcers'],
    duration: '4-12 weeks',
  },
  {
    id: 'dashmoolarishta',
    name: 'Dashmoolarishta',
    sanskritName: 'दशमूलारिष्ट',
    type: 'classical',
    sourceText: 'Bhaishajya Ratnavali, Vataroga Chikitsa',
    herbs: [
      { herbId: 'bilva', proportion: 1 },
      { herbId: 'agnimantha', proportion: 1 },
      { herbId: 'shyonaka', proportion: 1 },
      { herbId: 'patala', proportion: 1 },
      { herbId: 'gambhari', proportion: 1 },
      { herbId: 'shalaparni', proportion: 1 },
      { herbId: 'prishniparni', proportion: 1 },
      { herbId: 'brihati', proportion: 1 },
      { herbId: 'kantakari', proportion: 1 },
      { herbId: 'gokshura', proportion: 1 },
      { herbId: 'draksha', proportion: 1 }, // Raisins
      { herbId: 'sharkara', proportion: 1 }, // Sugar
    ],
    dosage: '15-30 ml with equal water after meals',
    anupana: ['Water'],
    indications: ['Vata disorders', 'Postpartum care', 'General debility', 'Respiratory disorders', 'Digestive weakness', 'Neurological conditions'],
    contraindications: ['Diabetes', 'High Pitta', 'Pregnancy (first trimester)'],
    duration: '4-12 weeks',
  },
  {
    id: 'ashwagandharishta',
    name: 'Ashwagandharishta',
    sanskritName: 'अश्वगन्धारिष्ट',
    type: 'classical',
    sourceText: 'Bhaishajya Ratnavali, Vataroga Chikitsa',
    herbs: [
      { herbId: 'ashwagandha', proportion: 1 },
      { herbId: 'musali', proportion: 1 },
      { herbId: 'manjishtha', proportion: 1 },
      { herbId: 'haritaki', proportion: 1 },
      { herbId: 'vibhitaki', proportion: 1 },
      { herbId: 'amalaki', proportion: 1 },
      { herbId: 'draksha', proportion: 1 },
      { herbId: 'sharkara', proportion: 1 },
      { herbId: 'madhuka', proportion: 1 },
      { herbId: 'tvak', proportion: 1 },
      { herbId: 'ela', proportion: 1 },
      { herbId: 'patra', proportion: 1 },
      { herbId: 'nagakeshara', proportion: 1 },
      { herbId: 'priyangu', proportion: 1 },
    ],
    dosage: '15-30 ml with equal water after meals',
    anupana: ['Water'],
    indications: ['Vata disorders', 'General debility', 'Fatigue', 'Insomnia', 'Anxiety', 'Male infertility', 'Muscle wasting'],
    contraindications: ['Pregnancy', 'High Pitta', 'Diabetes'],
    duration: '4-12 weeks',
  },
];

// ============================================================================
// HERB-DRUG INTERACTIONS DATABASE
// ============================================================================

export const HERB_DRUG_INTERACTIONS: Record<string, {
  drugClass: string[];
  interaction: 'major' | 'moderate' | 'minor';
  mechanism: string;
  recommendation: string;
}[]> = {
  'ashwagandha': [
    { drugClass: ['Immunosuppressants', 'Corticosteroids'], interaction: 'moderate', mechanism: 'May stimulate immune system', recommendation: 'Monitor immune markers, adjust dose' },
    { drugClass: ['Thyroid hormone'], interaction: 'moderate', mechanism: 'May increase T4/T3 levels', recommendation: 'Monitor thyroid function, adjust medication' },
    { drugClass: ['Sedatives', 'Benzodiazepines'], interaction: 'moderate', mechanism: 'Additive CNS depression', recommendation: 'Reduce sedative dose, monitor' },
    { drugClass: ['Antidiabetics'], interaction: 'minor', mechanism: 'May lower blood glucose', recommendation: 'Monitor blood glucose' },
  ],
  'guduchi': [
    { drugClass: ['Immunosuppressants'], interaction: 'major', mechanism: 'Immunostimulatory effect opposes drug action', recommendation: 'Contraindicated in transplant patients' },
    { drugClass: ['Antidiabetics'], interaction: 'moderate', mechanism: 'Additive hypoglycemic effect', recommendation: 'Monitor blood glucose, adjust medication' },
  ],
  'guggulu': [
    { drugClass: ['Thyroid hormone'], interaction: 'moderate', mechanism: 'May enhance thyroid hormone action', recommendation: 'Monitor thyroid function' },
    { drugClass: ['Anticoagulants', 'Antiplatelets'], interaction: 'moderate', mechanism: 'May increase bleeding risk', recommendation: 'Monitor INR/bleeding time' },
    { drugClass: ['Statins'], interaction: 'minor', mechanism: 'Additive lipid-lowering', recommendation: 'Monitor lipid levels' },
  ],
  'brahmi': [
    { drugClass: ['Thyroid hormone'], interaction: 'moderate', mechanism: 'May increase T4 levels', recommendation: 'Monitor thyroid function' },
    { drugClass: ['Cholinergic drugs'], interaction: 'moderate', mechanism: 'Additive cholinergic effect', recommendation: 'Monitor for cholinergic toxicity' },
    { drugClass: ['Sedatives'], interaction: 'minor', mechanism: 'Additive CNS depression', recommendation: 'Monitor sedation' },
  ],
  'shatavari': [
    { drugClass: ['Estrogen therapy', 'OCPs', 'HRT'], interaction: 'moderate', mechanism: 'Phytoestrogenic activity', recommendation: 'Monitor hormone levels, adjust dose' },
    { drugClass: ['Diuretics'], interaction: 'minor', mechanism: 'Additive diuretic effect', recommendation: 'Monitor electrolytes' },
  ],
  'punarnava': [
    { drugClass: ['Diuretics'], interaction: 'major', mechanism: 'Potent additive diuretic effect', recommendation: 'Avoid combination, risk of electrolyte imbalance' },
    { drugClass: ['ACE inhibitors', 'ARBs'], interaction: 'moderate', mechanism: 'Additive renal effects', recommendation: 'Monitor renal function, potassium' },
    { drugClass: ['Lithium'], interaction: 'major', mechanism: 'Reduced lithium clearance', recommendation: 'Contraindicated' },
  ],
  'neem': [
    { drugClass: ['Antidiabetics'], interaction: 'moderate', mechanism: 'Additive hypoglycemic effect', recommendation: 'Monitor blood glucose' },
    { drugClass: ['Immunosuppressants'], interaction: 'moderate', mechanism: 'Immunostimulatory', recommendation: 'Monitor immune markers' },
    { drugClass: ['Lithium'], interaction: 'moderate', mechanism: 'May reduce lithium clearance', recommendation: 'Monitor lithium levels' },
  ],
  'shallaki': [
    { drugClass: ['NSAIDs'], interaction: 'minor', mechanism: 'Additive anti-inflammatory', recommendation: 'Monitor for GI effects' },
    { drugClass: ['Anticoagulants'], interaction: 'moderate', mechanism: 'May increase bleeding risk', recommendation: 'Monitor INR' },
  ],
};

// ============================================================================
// FORMULATION SELECTION ENGINE
// ============================================================================

export interface FormulationSelectionCriteria {
  diagnosis: Diagnosis;
  patientProfile: PatientProfile;
  vikriti: { vata: number; pitta: number; kapha: number; primaryImbalance: DoshaType };
  agni: AgniType;
  koshtha: KoshthaType;
  stage: Diagnosis['stage'];
}

export function selectFormulations(criteria: FormulationSelectionCriteria): {
  primary: PrescribedFormulation[];
  supportive: PrescribedFormulation[];
  adjunct: PrescribedFormulation[];
} {
  const { diagnosis, patientProfile, vikriti, agni, koshtha, stage } = criteria;
  const primary: PrescribedFormulation[] = [];
  const supportive: PrescribedFormulation[] = [];
  const adjunct: PrescribedFormulation[] = [];

  // Map conditions to classical formulations
  const conditionFormulationMap: Record<string, string[]> = {
    'Amlapitta': ['avipattikar_churna'],
    'GERD': ['avipattikar_churna'],
    'Hyperacidity': ['avipattikar_churna'],
    'Peptic Ulcer': ['avipattikar_churna', 'shatavari_ghrita'],
    'Grahani': ['hingvashtak_churna', 'trikatu_churna'],
    'IBS': ['hingvashtak_churna', 'bilva_churna'],
    'Constipation': ['triphala_churna', 'hingvashtak_churna'],
    'Bronchial Asthma': ['sitopaladi_churna', 'talishadi_churna', 'vasaka_kwath'],
    'Chronic Bronchitis': ['talishadi_churna', 'vasavaleha'],
    'Cough': ['sitopaladi_churna', 'talishadi_churna', 'kaphaketu_rasa'],
    'Diabetes': ['nishamalaki_churna', 'chandraprabha_vati', 'gudmar_churna'],
    'Obesity': ['trikatu_churna', 'guggulu', 'punarnava'],
    'Rheumatoid Arthritis': ['mahayogaraj_guggulu', 'yogaraj_guggulu', 'kaishore_guggulu'],
    'Gout': ['kaishore_guggulu', 'punarnava', 'guduchi'],
    'Osteoarthritis': ['yogaraj_guggulu', 'shallaki', 'rasna'],
    'Skin Diseases': ['kaishore_guggulu', 'manjishtha', 'neem', 'khadirarishta'],
    'Acne': ['kaishore_guggulu', 'neem', 'manjishtha'],
    'Psoriasis': ['kaishore_guggulu', 'manjishtha', 'neem', 'aragwadharishta'],
    'Urinary Disorders': ['chandraprabha_vati', 'punarnava', 'gokshura'],
    'Benign Prostatic Hyperplasia': ['chandraprabha_vati', 'gokshura', 'punarnava'],
    'Menstrual Disorders': ['chandraprabha_vati', 'ashokarishta', 'shatavari'],
    'Infertility': ['ashwagandharishta', 'shatavari', 'chandraprabha_vati'],
    'Anxiety': ['ashwagandharishta', 'brahmi', 'jatamansi'],
    'Insomnia': ['ashwagandharishta', 'brahmi', 'tagara'],
    'Memory Loss': ['brahmi', 'ashwagandharishta', 'shankhpushpi'],
    'General Debility': ['ashwagandharishta', 'chandraprabha_vati', 'chyawanprash'],
    'Postpartum': ['dashmoolarishta', 'shatavari', 'ashwagandharishta'],
  };

  // Get formulations for diagnosis
  const conditionKey = diagnosis.conditionName;
  const formulationIds = conditionFormulationMap[conditionKey] || [];

  for (const fid of formulationIds) {
    const formulation = CLASSICAL_FORMULATIONS.find(f => f.id === fid);
    if (!formulation) continue;

    // Check safety for patient
    const safety = checkFormulationSafety(formulation, patientProfile);
    if (!safety.safe) continue;

    // Determine priority based on stage and match
    let priority: 'essential' | 'supportive' | 'adjunct' = 'supportive';

    // Essential for acute/severe conditions matching primary diagnosis
    if (stage === 'vyakti' || stage === 'bheda') {
      priority = 'essential';
    }

    // Check dosha alignment
    const doshaMatch = checkDoshaAlignment(formulation, vikriti.primaryImbalance);
    if (doshaMatch === 'excellent') {
      priority = priority === 'essential' ? 'essential' : 'supportive';
    } else if (doshaMatch === 'poor') {
      priority = 'adjunct';
    }

    // Build prescribed formulation
    const prescribed: PrescribedFormulation = {
      formulationId: formulation.id,
      formulationName: formulation.name,
      dosage: formulation.dosage,
      frequency: determineFrequency(formulation, agni, koshtha),
      anupana: selectAnupana(formulation, patientProfile),
      duration: formulation.duration,
      timing: determineTiming(formulation, agni, koshtha),
      specialInstructions: safety.warnings.join('; ') || undefined,
      priority,
    };

    if (priority === 'essential') primary.push(prescribed);
    else if (priority === 'supportive') supportive.push(prescribed);
    else adjunct.push(prescribed);
  }

  // Add dosha-specific supportive formulations
  if (vikriti.primaryImbalance === 'vata' && primary.length > 0) {
    supportive.push({
      formulationId: 'ashwagandharishta',
      formulationName: 'Ashwagandharishta',
      dosage: '15-30 ml',
      frequency: '2 times daily',
      anupana: ['Equal water'],
      duration: '4-12 weeks',
      timing: 'after_food',
      priority: 'supportive',
    });
  }

  if (vikriti.primaryImbalance === 'pitta' && primary.length > 0) {
    supportive.push({
      formulationId: 'amalaki_rasayan',
      formulationName: 'Amalaki Rasayan',
      dosage: '5-10 g',
      frequency: '1-2 times daily',
      anupana: ['Milk', 'Water'],
      duration: '4-12 weeks',
      timing: 'empty_stomach',
      priority: 'supportive',
    });
  }

  if (vikriti.primaryImbalance === 'kapha' && primary.length > 0) {
    supportive.push({
      formulationId: 'trikatu_churna',
      formulationName: 'Trikatu Churna',
      dosage: '125-500 mg',
      frequency: '2-3 times daily',
      anupana: ['Honey'],
      duration: '2-4 weeks',
      timing: 'before_food',
      priority: 'supportive',
    });
  }

  return { primary, supportive, adjunct };
}

function checkFormulationSafety(formulation: Formulation, patient: PatientProfile): { safe: boolean; warnings: string[] } {
  const warnings: string[] = [];

  // Check contraindications
  for (const contra of formulation.contraindications) {
    // Pregnancy check
    if (contra.toLowerCase().includes('pregnancy') && patient.gender === 'female') {
      // In real app, check if pregnant
      warnings.push(`Contraindicated: ${contra}`);
    }

    // Medical conditions
    for (const condition of patient.medicalHistory) {
      if (condition.name.toLowerCase().includes(contra.toLowerCase().split(' ')[0])) {
        warnings.push(`Caution with ${condition.name}: ${contra}`);
      }
    }

    // Medications
    for (const med of patient.medications) {
      // Would check herb-drug interactions here
    }
  }

  // Check herb-drug interactions for each herb in formulation
  for (const fh of formulation.herbs) {
    const interactions = HERB_DRUG_INTERACTIONS[fh.herbId];
    if (interactions) {
      for (const med of patient.medications) {
        for (const interaction of interactions) {
          if (interaction.drugClass.some(dc => med.name.toLowerCase().includes(dc.toLowerCase()))) {
            warnings.push(`${fh.herbId} interacts with ${med.name}: ${interaction.recommendation}`);
          }
        }
      }
    }
  }

  return { safe: warnings.length === 0, warnings };
}

function checkDoshaAlignment(formulation: Formulation, primaryImbalance: DoshaType): 'excellent' | 'good' | 'poor' {
  // This would analyze the combined dosha effect of all herbs in formulation
  // Simplified for now - in reality would compute net dosha effect
  const indications = formulation.indications.join(' ').toLowerCase();

  if (primaryImbalance === 'vata' && (indications.includes('vata') || indications.includes('vataroga'))) return 'excellent';
  if (primaryImbalance === 'pitta' && (indications.includes('pitta') || indications.includes('pittaroga') || indications.includes('amla'))) return 'excellent';
  if (primaryImbalance === 'kapha' && (indications.includes('kapha') || indications.includes('kapharoga') || indications.includes('meda'))) return 'excellent';

  return 'good';
}

function determineFrequency(formulation: Formulation, agni: AgniType, koshtha: KoshthaType): string {
  // Adjust frequency based on agni and koshtha
  let baseFreq = '2-3 times daily';

  if (agni === 'manda' && koshtha === 'krura') {
    baseFreq = '2 times daily'; // Slow digestion, hard bowel
  } else if (agni === 'tikshna' && koshtha === 'mridu') {
    baseFreq = '3 times daily'; // Strong digestion, soft bowel
  }

  return baseFreq;
}

function selectAnupana(formulation: Formulation, patient: PatientProfile): string[] {
  // Select appropriate anupana based on patient profile
  const anupana = [...formulation.anupana];

  // Adjust for conditions
  if (patient.medicalHistory.some(m => m.name.toLowerCase().includes('diabetes'))) {
    // Remove honey/sugar
    return anupana.filter(a => !a.toLowerCase().includes('honey') && !a.toLowerCase().includes('sugar'));
  }

  if (patient.medicalHistory.some(m => m.name.toLowerCase().includes('lactose') || m.name.toLowerCase().includes('milk'))) {
    return anupana.filter(a => !a.toLowerCase().includes('milk'));
  }

  return anupana;
}

function determineTiming(formulation: Formulation, agni: AgniType, koshtha: KoshthaType): PrescribedFormulation['timing'] {
  // Classical timing based on formulation type and patient factors
  const indications = formulation.indications.join(' ').toLowerCase();

  if (indications.includes('digestion') || indications.includes('agni') || indications.includes('appetite')) {
    return 'before_food';
  }

  if (indications.includes('rasayana') || indications.includes('tonic') || indications.includes('strength')) {
    return 'after_food';
  }

  if (indications.includes('sleep') || indications.includes('insomnia') || indications.includes('nervous')) {
    return 'bedtime';
  }

  // Default based on agni
  if (agni === 'manda') return 'before_food';
  if (agni === 'tikshna') return 'after_food';

  return 'after_food';
}

// ============================================================================
// DIET & LIFESTYLE RECOMMENDATION ENGINE
// ============================================================================

export function generateDietRecommendations(
  vikriti: { primaryImbalance: DoshaType },
  diagnosis: Diagnosis,
  patient: PatientProfile
): DietRecommendation[] {
  const pathya: DietItem[] = [];
  const apathya: DietItem[] = [];

  // Dosha-specific diet
  if (vikriti.primaryImbalance === 'vata') {
    pathya.push(
      { food: 'Warm, cooked foods', preparation: 'Soups, stews, porridges', frequency: 'daily' },
      { food: 'Ghee and oils', preparation: 'Added to meals', frequency: 'daily' },
      { food: 'Sweet fruits', preparation: 'Ripe bananas, mangoes, dates', frequency: 'daily' },
      { food: 'Root vegetables', preparation: 'Sweet potato, carrot, beets (cooked)', frequency: 'daily' },
      { food: 'Nuts and seeds', preparation: 'Soaked almonds, sesame seeds', frequency: 'daily' },
      { food: 'Warm spices', preparation: 'Ginger, cinnamon, cumin, cardamom', frequency: 'daily' },
    );
    apathya.push(
      { food: 'Raw vegetables', frequency: 'avoid', notes: 'Increase Vata' },
      { food: 'Cold foods/drinks', frequency: 'avoid' },
      { food: 'Dry foods', frequency: 'avoid', notes: 'Crackers, popcorn, dry cereals' },
      { food: 'Bitter/astringent foods', frequency: 'avoid' },
      { food: 'Excessive fasting', frequency: 'avoid' },
    );
  }

  if (vikriti.primaryImbalance === 'pitta') {
    pathya.push(
      { food: 'Cooling foods', preparation: 'Cucumber, coconut, melons, ghee', frequency: 'daily' },
      { food: 'Sweet fruits', preparation: 'Grapes, pomegranate, sweet apples', frequency: 'daily' },
      { food: 'Bitter vegetables', preparation: 'Bitter gourd, leafy greens (cooked)', frequency: 'daily' },
      { food: 'Whole grains', preparation: 'Basmati rice, barley, oats', frequency: 'daily' },
      { food: 'Dairy', preparation: 'Milk, ghee, fresh yogurt (not sour)', frequency: 'daily' },
      { food: 'Coconut water', preparation: 'Fresh', frequency: 'daily' },
    );
    apathya.push(
      { food: 'Spicy foods', frequency: 'avoid', notes: 'Chili, black pepper, cayenne' },
      { food: 'Sour foods', frequency: 'avoid', notes: 'Citrus, tomatoes, vinegar, fermented foods' },
      { food: 'Salty foods', frequency: 'avoid' },
      { food: 'Alcohol', frequency: 'avoid' },
      { food: 'Fried foods', frequency: 'avoid' },
      { food: 'Hot beverages', frequency: 'avoid', notes: 'Coffee, strong tea' },
    );
  }

  if (vikriti.primaryImbalance === 'kapha') {
    pathya.push(
      { food: 'Light, warm foods', preparation: 'Steamed vegetables, clear soups', frequency: 'daily' },
      { food: 'Pungent spices', preparation: 'Ginger, black pepper, turmeric, cumin', frequency: 'daily' },
      { food: 'Bitter vegetables', preparation: 'Kale, spinach, bitter gourd', frequency: 'daily' },
      { food: 'Astringent foods', preparation: 'Legumes, pomegranate, cranberries', frequency: 'daily' },
      { food: 'Honey', preparation: 'Raw, unheated (not cooked)', frequency: 'daily' },
      { food: 'Millets', preparation: 'Barley, millet, quinoa', frequency: 'daily' },
    );
    apathya.push(
      { food: 'Heavy foods', frequency: 'avoid', notes: 'Cheese, cream, fried foods, red meat' },
      { food: 'Sweet foods', frequency: 'avoid', notes: 'Sugar, sweets, excessive fruits' },
      { food: 'Cold foods/drinks', frequency: 'avoid' },
      { food: 'Oily foods', frequency: 'avoid' },
      { food: 'Dairy (excess)', frequency: 'avoid', notes: 'Milk, cheese, yogurt' },
      { food: 'Wheat', frequency: 'avoid', notes: 'Heavy, glutenous' },
    );
  }

  // Condition-specific adjustments
  if (diagnosis.conditionName.toLowerCase().includes('diabetes')) {
    pathya.push(
      { food: 'Bitter gourd', preparation: 'Juice or cooked', frequency: 'daily' },
      { food: 'Fenugreek seeds', preparation: 'Soaked overnight', frequency: 'daily' },
      { food: 'Jamun', preparation: 'Fresh fruit', frequency: 'daily' },
      { food: 'Whole grains only', preparation: 'No refined flour', frequency: 'daily' },
    );
    apathya.push(
      { food: 'Sugar and sweets', frequency: 'avoid' },
      { food: 'Refined carbohydrates', frequency: 'avoid' },
      { food: 'Sweet fruits (excess)', frequency: 'avoid', notes: 'Mango, banana, grapes' },
    );
  }

  if (diagnosis.conditionName.toLowerCase().includes('hypertension') || diagnosis.conditionName.toLowerCase().includes('blood pressure')) {
    pathya.push(
      { food: 'Garlic', preparation: 'Raw, crushed', frequency: 'daily' },
      { food: 'Potassium-rich foods', preparation: 'Banana, spinach, avocado', frequency: 'daily' },
      { food: 'Low sodium diet', preparation: 'Rock salt instead of table salt', frequency: 'daily' },
    );
    apathya.push(
      { food: 'Excess salt', frequency: 'avoid' },
      { food: 'Processed foods', frequency: 'avoid' },
      { food: 'Caffeine (excess)', frequency: 'avoid' },
    );
  }

  return [
    { category: 'pathya', items: pathya, explanation: `Foods that pacify ${vikriti.primaryImbalance} dosha and support healing of ${diagnosis.conditionName}` },
    { category: 'apathya', items: apathya, explanation: `Foods that aggravate ${vikriti.primaryImbalance} dosha and worsen ${diagnosis.conditionName}` },
  ];
}

export function generateLifestyleRecommendations(
  vikriti: { primaryImbalance: DoshaType },
  diagnosis: Diagnosis,
  patient: PatientProfile
): LifestyleRecommendation[] {
  const recommendations: LifestyleRecommendation[] = [];

  // Dinacharya (Daily routine) based on dosha
  if (vikriti.primaryImbalance === 'vata') {
    recommendations.push(
      { category: 'dinacharya', recommendation: 'Wake up by 6 AM, perform gentle self-massage (Abhyanga) with warm sesame oil', sanskritTerm: 'Abhyanga', priority: 'high', duration: 'Daily' },
      { category: 'dinacharya', recommendation: 'Eat meals at regular times, never skip meals', priority: 'high', duration: 'Daily' },
      { category: 'nidra', recommendation: 'Sleep by 10 PM, aim for 7-8 hours', priority: 'high', duration: 'Daily' },
      { category: 'vyayama', recommendation: 'Gentle yoga, walking, tai chi - avoid excessive exercise', priority: 'medium', duration: 'Daily' },
      { category: 'manas', recommendation: 'Meditation, pranayama (Nadi Shodhana), reduce sensory overload', priority: 'high', duration: 'Daily' },
    );
  }

  if (vikriti.primaryImbalance === 'pitta') {
    recommendations.push(
      { category: 'dinacharya', recommendation: 'Wake up by 5:30-6 AM, perform cooling self-massage with coconut oil', sanskritTerm: 'Abhyanga', priority: 'high', duration: 'Daily' },
      { category: 'dinacharya', recommendation: 'Eat largest meal at noon (12-1 PM) when digestive fire is strongest', priority: 'high', duration: 'Daily' },
      { category: 'nidra', recommendation: 'Sleep by 10-11 PM, avoid late-night work', priority: 'high', duration: 'Daily' },
      { category: 'vyayama', recommendation: 'Moderate exercise - swimming, cycling, yoga (cooling practices)', priority: 'medium', duration: 'Daily' },
      { category: 'manas', recommendation: 'Cooling pranayama (Sheetali, Sheetkari), moonlight exposure, avoid conflicts', priority: 'high', duration: 'Daily' },
    );
  }

  if (vikriti.primaryImbalance === 'kapha') {
    recommendations.push(
      { category: 'dinacharya', recommendation: 'Wake up by 4:30-5:30 AM, dry brushing (Udvartana) before shower', sanskritTerm: 'Udvartana', priority: 'high', duration: 'Daily' },
      { category: 'dinacharya', recommendation: 'Light breakfast, largest meal at lunch, light early dinner', priority: 'high', duration: 'Daily' },
      { category: 'nidra', recommendation: 'Sleep by 10 PM, wake early - avoid daytime naps', priority: 'high', duration: 'Daily' },
      { category: 'vyayama', recommendation: 'Vigorous exercise - running, HIIT, strong yoga, sports', priority: 'high', duration: 'Daily' },
      { category: 'manas', recommendation: 'Stimulating pranayama (Bhastrika, Kapalabhati), new learning, social engagement', priority: 'medium', duration: 'Daily' },
    );
  }

  // Condition-specific
  if (diagnosis.conditionName.toLowerCase().includes('diabetes')) {
    recommendations.push(
      { category: 'vyayama', recommendation: 'Walk 30-45 minutes daily, preferably after meals', priority: 'high', duration: 'Daily' },
      { category: 'dinacharya', recommendation: 'Monitor blood sugar fasting and post-prandial regularly', priority: 'high', duration: 'Daily' },
    );
  }

  if (diagnosis.conditionName.toLowerCase().includes('hypertension')) {
    recommendations.push(
      { category: 'manas', recommendation: 'Daily meditation 20 minutes, avoid stressful situations', priority: 'high', duration: 'Daily' },
      { category: 'vyayama', recommendation: 'Regular aerobic exercise 30 min/day, avoid heavy weightlifting', priority: 'high', duration: 'Daily' },
    );
  }

  // Ritucharya (Seasonal) - basic
  const month = new Date().getMonth();
  const season = month >= 2 && month <= 5 ? 'vasanta' : // Spring
                 month >= 6 && month <= 9 ? 'varsha' : // Monsoon
                 month >= 10 || month <= 1 ? 'hemanta_shishira' : 'grishma'; // Winter/Summer

  recommendations.push(
    { category: 'ritucharya', recommendation: `Follow ${season} seasonal regimen appropriate for your prakriti`, priority: 'medium', duration: 'Seasonal' },
  );

  return recommendations;
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

export function getHerbById(id: string): Herb | undefined {
  return HERB_DATABASE.find(h => h.id === id);
}

export function getFormulationById(id: string): Formulation | undefined {
  return CLASSICAL_FORMULATIONS.find(f => f.id === id);
}

export function searchHerbs(query: string): Herb[] {
  const lower = query.toLowerCase();
  return HERB_DATABASE.filter(h =>
    h.name.toLowerCase().includes(lower) ||
    h.sanskritName.includes(lower) ||
    h.latinName.toLowerCase().includes(lower) ||
    h.indications.some(i => i.toLowerCase().includes(lower))
  );
}

export function checkHerbDrugInteractions(herbIds: string[], medications: string[]): {
  herbId: string;
  drug: string;
  severity: 'major' | 'moderate' | 'minor';
  recommendation: string;
}[] {
  const interactions: { herbId: string; drug: string; severity: 'major' | 'moderate' | 'minor'; recommendation: string }[] = [];

  for (const herbId of herbIds) {
    const herbInteractions = HERB_DRUG_INTERACTIONS[herbId];
    if (!herbInteractions) continue;

    for (const med of medications) {
      for (const interaction of herbInteractions) {
        if (interaction.drugClass.some(dc => med.toLowerCase().includes(dc.toLowerCase()))) {
          interactions.push({
            herbId,
            drug: med,
            severity: interaction.interaction,
            recommendation: interaction.recommendation,
          });
        }
      }
    }
  }

  return interactions;
}