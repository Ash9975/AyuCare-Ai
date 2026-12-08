'use client';

import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Leaf, Sparkles, Brain, Target, Shield, BookOpen, Zap, Droplet, Flame,
  ArrowRight, CheckCircle, Users, Award, Globe, HeartPulse, Stethoscope,
  Search, Activity, History, TrendingUp
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';

const features = [
  {
    icon: Stethoscope,
    title: 'Symptom Recognition',
    description: 'Pick from a searchable list or describe what you feel in your own words. We recognise 130+ symptoms and ask the follow-up questions that matter.',
    color: 'ayurveda',
  },
  {
    icon: Search,
    title: 'Possible Conditions, Explained',
    description: 'See which conditions the model considered and exactly why — supporting symptoms, what is missing, and where the model is uncertain, in everyday English.',
    color: 'vata',
  },
  {
    icon: Activity,
    title: 'Personalised Care Guidance',
    description: 'Safe lifestyle, diet, sleep, monitoring and when to seek care — kept separate from the condition list so it never reads as a diagnosis.',
    color: 'kapha',
  },
  {
    icon: Shield,
    title: 'Safety Screening First',
    description: 'Emergency red flags are checked before anything else and block the routine assessment, telling you to seek care instead of showing a wellness plan.',
    color: 'pitta',
  },
  {
    icon: History,
    title: 'Assessment History & Progress',
    description: 'Every check is saved to your account. Compare symptoms over time, see which ones recur, and record how things actually went.',
    color: 'vata',
  },
  {
    icon: Brain,
    title: 'Prakriti & Vikriti (optional)',
    description: 'Explore your Ayurvedic constitution as a secondary wellness feature — never used to predict disease or override serious symptoms.',
    color: 'kapha',
  },
];

const stats = [
  { value: '41', label: 'Conditions Covered', icon: Award },
  { value: '132', label: 'Symptoms Recognized', icon: Brain },
  { value: '1st', label: 'Safety Screen Before Results', icon: Shield },
  { value: '0', label: 'Hardcoded Answers', icon: CheckCircle },
];

const testimonials = [
  {
    name: 'Dr. Priya Sharma',
    role: 'Ayurvedic Practitioner',
    content: 'What I appreciate is the honesty: it shows why a condition was suggested, what is missing, and never pretends to be a diagnosis. The safety screening catching red flags first is exactly right.',
    avatar: 'PS',
  },
  {
    name: 'Rajesh Kumar',
    role: 'Wellness Enthusiast',
    content: 'I described my symptoms in plain words, answered a few quick questions, and finally understood what was going on well enough to talk to my doctor about it.',
    avatar: 'RK',
  },
  {
    name: 'Anita Deshmukh',
    role: 'Software Engineer',
    content: 'Being able to look back at previous assessments and see which symptoms kept coming back made a real difference. The care guidance is practical and never pushes anything.',
    avatar: 'AD',
  },
];

export function LandingPage() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="min-h-screen bg-gradient-to-b from-sage-50 via-white to-sage-50"
    >
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-white/80 backdrop-blur-sm border-b border-sage-100">
        <div className="container-main flex items-center justify-between h-16">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 flex items-center justify-center">
              <Leaf className="w-5 h-5 text-white" />
            </div>
            <span className="font-display font-bold text-xl text-sage-900">AyuCare</span>
          </div>
          <div className="hidden md:flex items-center gap-8">
            <Link to="#features" className="text-sage-600 hover:text-sage-900 font-medium transition-colors">Features</Link>
            <Link to="#how-it-works" className="text-sage-600 hover:text-sage-900 font-medium transition-colors">How It Works</Link>
            <Link to="#testimonials" className="text-sage-600 hover:text-sage-900 font-medium transition-colors">Testimonials</Link>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/login" className="text-sage-600 hover:text-sage-900 font-medium transition-colors hidden sm:block">
              Sign In
            </Link>
            <Link to="/register">
              <Button size="md" className="hidden sm:inline-flex">
                Get Started Free
              </Button>
            </Link>
            <Link to="/register" className="sm:hidden">
              <Button size="sm" className="w-full">
                Get Started Free
              </Button>
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="pt-32 pb-20 px-4">
        <div className="container-main">
          <div className="max-w-4xl mx-auto text-center">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
              className="mb-8"
            >
              <Badge variant="secondary" className="mb-4 text-sm px-4 py-2">
                <Shield className="w-3 h-3 mr-1" />
                Safety screening runs before any assessment
              </Badge>
              <h1 className="font-display text-4xl md:text-6xl lg:text-7xl font-bold text-sage-900 leading-tight mb-6">
                Check Your Symptoms,{' '}
                <span className="bg-gradient-to-r from-ayurveda-500 via-dosha-pitta to-dosha-kapha bg-clip-text text-transparent">
                  Understand What They May Mean
                </span>
              </h1>
              <p className="text-lg md:text-xl text-sage-600 max-w-2xl mx-auto mb-10 leading-relaxed">
                Describe what you feel, answer a few quick questions, and get possible
                conditions with a plain-English explanation and personalised care
                guidance — with honest uncertainty and emergency screening first.
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2, duration: 0.6 }}
              className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16"
            >
              <Link to="/register">
                <Button size="lg" className="w-full sm:w-auto px-10 py-4 text-lg">
                  <Stethoscope className="w-5 h-5 mr-2" />
                  Check Your Symptoms
                </Button>
              </Link>
              <Link to="#how-it-works">
                <Button size="lg" variant="secondary" className="w-full sm:w-auto px-10 py-4 text-lg">
                  <Target className="w-5 h-5 mr-2" />
                  See How It Works
                </Button>
              </Link>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4, duration: 0.6 }}
              className="grid grid-cols-2 md:grid-cols-4 gap-6 max-w-2xl mx-auto"
            >
              {stats.map((stat, i) => (
                <motion.div
                  key={stat.label}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.4 + i * 0.1, duration: 0.4 }}
                  className="p-4 bg-white rounded-2xl border border-sage-200"
                >
                  <stat.icon className="w-6 h-6 text-ayurveda-500 mx-auto mb-2" />
                  <div className="text-3xl font-bold text-ayurveda-600">{stat.value}</div>
                  <div className="text-sm text-sage-600">{stat.label}</div>
                </motion.div>
              ))}
            </motion.div>
          </div>
        </div>
      </section>

      {/* Trust Indicators */}
      <section className="py-12 px-4 bg-white border-y border-sage-100">
        <div className="container-main">
          <div className="flex flex-wrap justify-center items-center gap-8 text-sage-500">
            <div className="flex items-center gap-2">
              <Shield className="w-5 h-5" />
              <span className="font-medium">Emergency screening first</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle className="w-5 h-5" />
              <span className="font-medium">No probabilities presented as disease risk</span>
            </div>
            <div className="flex items-center gap-2">
              <BookOpen className="w-5 h-5" />
              <span className="font-medium">Explanations in everyday English</span>
            </div>
            <div className="flex items-center gap-2">
              <HeartPulse className="w-5 h-5" />
              <span className="font-medium">Not a diagnosis — ever</span>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-20 px-4 bg-white">
        <div className="container-main">
          <div className="text-center mb-16">
            <h2 className="font-display text-3xl md:text-4xl font-bold text-sage-900 mb-4">
              Everything You Need for Holistic Wellness
            </h2>
            <p className="text-sage-600 max-w-2xl mx-auto">
              Built on classical foundations with modern intelligence for authentic Ayurvedic practice
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((feature, i) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
                className="p-6 bg-sage-50 rounded-2xl border border-sage-100 hover:border-ayurveda-200 transition-colors"
              >
                <div className={`w-12 h-12 rounded-xl flex items-center justify-center mb-4`} style={{ backgroundColor: `var(--${feature.color})` }}>
                  <feature.icon className="w-6 h-6 text-white" />
                </div>
                <h3 className="font-semibold text-sage-900 mb-2">{feature.title}</h3>
                <p className="text-sage-600 text-sm">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-20 px-4 bg-sage-50">
        <div className="container-main">
          <div className="text-center mb-16">
            <h2 className="font-display text-3xl md:text-4xl font-bold text-sage-900 mb-4">
              From Symptom to Guidance in Four Steps
            </h2>
            <p className="text-sage-600 max-w-2xl mx-auto">
              The whole journey, with safety screening built in from the start
            </p>
          </div>

          <div className="grid md:grid-cols-4 gap-6">
            {[
              { step: 1, title: 'Enter Your Symptoms', desc: 'Pick from a searchable list or describe them in your own words. We recognise what we can and tell you what we could not.', icon: Stethoscope },
              { step: 2, title: 'Answer Quick Questions', desc: 'Duration, severity, how it is changing, plus questions specific to your symptoms — tap to answer, free text always available.', icon: Target },
              { step: 3, title: 'Safety Screening', desc: 'Red flags are checked first. Anything urgent blocks the routine assessment and tells you to seek care instead.', icon: Shield },
              { step: 4, title: 'Conditions & Care Guidance', desc: 'Possible conditions with why they fit and what is missing, then a separate care guidance section — plus an optional AI explanation.', icon: Activity },
            ].map((step, i) => (
              <motion.div
                key={step.step}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
                className="relative"
              >
                <div className="absolute -left-6 top-0 hidden md:block">
                  <div className="w-1 h-full bg-sage-200" />
                </div>
                <div className="relative z-10 p-6 bg-white rounded-2xl border border-sage-200">
                  <div className="w-12 h-12 rounded-xl bg-ayurveda-100 flex items-center justify-center mb-4">
                    <step.icon className="w-6 h-6 text-ayurveda-600" />
                  </div>
                  <div className="flex items-center gap-2 mb-3">
                    <span className="text-3xl font-bold text-ayurveda-600">{step.step}</span>
                    <h3 className="font-semibold text-sage-900">{step.title}</h3>
                  </div>
                  <p className="text-sage-600 text-sm">{step.desc}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Testimonials */}
      <section id="testimonials" className="py-20 px-4 bg-white">
        <div className="container-main">
          <div className="text-center mb-16">
            <h2 className="font-display text-3xl md:text-4xl font-bold text-sage-900 mb-4">
              Trusted by Practitioners & Users
            </h2>
            <p className="text-sage-600 max-w-2xl mx-auto">
              Real stories from people experiencing the AyuCare difference
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {testimonials.map((testimonial, i) => (
              <motion.div
                key={testimonial.name}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
                className="p-6 bg-sage-50 rounded-2xl border border-sage-100"
              >
                <div className="flex items-center gap-2 mb-4">
                  {[...Array(5)].map((_, j) => (
                    <svg key={j} className="w-5 h-5 text-amber-400" fill="currentColor" viewBox="0 0 20 20">
                      <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                    </svg>
                  ))}
                </div>
                <p className="text-sage-700 mb-4">{testimonial.content}</p>
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-ayurveda-100 flex items-center justify-center text-ayurveda-700 font-semibold">
                    {testimonial.avatar}
                  </div>
                  <div>
                    <p className="font-medium text-sage-900">{testimonial.name}</p>
                    <p className="text-sm text-sage-500">{testimonial.role}</p>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 px-4 bg-gradient-to-br from-ayurveda-600 to-ayurveda-800">
        <div className="container-main text-center">
          <h2 className="font-display text-3xl md:text-4xl font-bold text-white mb-4">
            Not Feeling Well? Check Your Symptoms.
          </h2>
          <p className="text-ayurveda-100 mb-8 max-w-xl mx-auto">
            Free to start. Safety screening runs first, and nothing here is a
            substitute for professional medical advice.
          </p>
          <Link to="/register">
            <Button size="lg" variant="secondary" className="w-full sm:w-auto px-10 py-4 text-lg bg-white text-ayurveda-600 hover:bg-ayurveda-50">
              <Stethoscope className="w-5 h-5 mr-2" />
              Start Your First Check
            </Button>
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 px-4 border-t border-sage-200 bg-white">
        <div className="container-main">
          <div className="grid md:grid-cols-4 gap-8 mb-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 flex items-center justify-center">
                  <Leaf className="w-5 h-5 text-white" />
                </div>
                <span className="font-display font-bold text-xl text-sage-900">AyuCare</span>
              </div>
              <p className="text-sage-600 text-sm">
                Authentic Ayurvedic intelligence for the modern world. Based on Charaka Samhita, Sushruta Samhita, and Ashtanga Hridaya.
              </p>
            </div>
            <div>
              <h4 className="font-semibold text-sage-900 mb-4">Product</h4>
              <ul className="space-y-2 text-sm text-sage-600">
                <li><a href="/symptoms" className="hover:text-ayurveda-600">Check Symptoms</a></li>
                <li><a href="/symptoms/history" className="hover:text-ayurveda-600">Previous Assessments</a></li>
                <li><a href="/chat" className="hover:text-ayurveda-600">AI Assistant</a></li>
                <li><a href="/assessment" className="hover:text-ayurveda-600">Prakriti &amp; Vikriti</a></li>
                <li><a href="/progress" className="hover:text-ayurveda-600">Progress Tracking</a></li>
              </ul>
            </div>
            <div>
              <h4 className="font-semibold text-sage-900 mb-4">Resources</h4>
              <ul className="space-y-2 text-sm text-sage-600">
                <li><span className="text-sage-400 cursor-default">Classical Texts Reference</span></li>
                <li><span className="text-sage-400 cursor-default">Herb Database</span></li>
                <li><span className="text-sage-400 cursor-default">Formulary</span></li>
                <li><span className="text-sage-400 cursor-default">Practitioner Directory</span></li>
                <li><span className="text-sage-400 cursor-default">API Documentation</span></li>
              </ul>
            </div>
            <div>
              <h4 className="font-semibold text-sage-900 mb-4">Company</h4>
              <ul className="space-y-2 text-sm text-sage-600">
                <li><span className="text-sage-400 cursor-default">About Us</span></li>
                <li><span className="text-sage-400 cursor-default">Blog</span></li>
                <li><span className="text-sage-400 cursor-default">Careers</span></li>
                <li><span className="text-sage-400 cursor-default">Contact</span></li>
                <li><span className="text-sage-400 cursor-default">Press</span></li>
              </ul>
            </div>
          </div>
          <div className="pt-8 border-t border-sage-200 flex flex-col md:flex-row items-center justify-between gap-4">
            <p className="text-sm text-sage-500">
              © 2024 AyuCare. Not a substitute for professional medical advice. Always consult a qualified practitioner.
            </p>
            <div className="flex items-center gap-4">
              <span className="text-sage-400 hover:text-ayurveda-400 cursor-default"><svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M24 4.557c-.883.392-1.832.656-2.828.775 1.017-.609 1.798-1.574 2.165-2.724-.951.564-2.005.974-3.127 1.195-.897-.957-2.178-1.555-3.594-1.555-2.717 0-4.92 2.203-4.92 4.917 0 .39.045.765.127 1.124C7.691 8.095 4.067 6.13 1.64 3.162c-.427.722-.666 1.561-.666 2.475 0 1.71.87 3.213 2.188 4.096-.807-.026-1.566-.247-2.228-.616v.06c0 2.385 1.693 4.374 3.946 4.827-.413.111-.849.171-1.296.171-.314 0-.615-.03-.916-.086.631 1.953 2.445 3.377 4.604 3.417-1.687 1.319-3.809 2.105-6.102 2.105-.39 0-.779-.023-1.17-.067 2.189 1.394 4.768 2.212 7.557 2.212 9.054 0 13.999-7.496 13.999-13.986 0-.213 0-.424-.015-.635.962-.695 1.797-1.562 2.457-2.549z"/></svg></span>
              <span className="text-sage-400 hover:text-ayurveda-400 cursor-default"><svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M19.615 3.184c-3.604-.246-11.631-.245-15.23 0-3.897.266-4.356 2.62-4.385 8.816.029 6.185.484 8.549 4.385 8.816 3.6.245 11.626.246 15.23 0 3.897-.266 4.356-2.62 4.385-8.816-.029-6.185-.484-8.549-4.385-8.816zm-10.615 12.816v-8.385H4.385v8.385h4.615zm6.93 0h-4.615v-4.332c0-1.722-.017-3.934-2.398-3.934-2.4 0-2.77 1.872-2.77 3.805v4.465h-4.615V9.385h4.212v1.445h.026c.586-1.107 2.02-2.273 4.158-2.273 4.454 0 5.27 2.922 5.27 6.717v4.526z"/></svg></span>
              <span className="text-sage-400 hover:text-ayurveda-400 cursor-default"><svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 0C8.74 0 8.333.015 7.053.072 5.775.132 4.905.333 4.14.63c-.789.306-1.459.717-2.126 1.384S.935 3.35.63 4.14C.333 4.905.131 5.775.072 7.053.012 8.333 0 8.74 0 12s.015 3.667.072 4.947c.06 1.277.261 2.148.558 2.913.306.788.717 1.459 1.384 2.126.667.666 1.336 1.079 2.126 1.384.766.296 1.636.499 2.913.558C8.333 23.988 8.74 24 12 24s3.667-.015 4.947-.072c1.277-.06 2.148-.262 2.913-.558.788-.306 1.459-.718 2.126-1.384.666-.667 1.079-1.335 1.384-2.126.296-.765.499-1.636.558-2.913.06-1.28.072-1.687.072-4.947s-.015-3.667-.072-4.947c-.06-1.277-.262-2.149-.558-2.913-.306-.789-.718-1.459-1.384-2.126C21.319 1.347 20.651.935 19.86.63c-.765-.297-1.636-.499-2.913-.558C15.667.012 15.26 0 12 0zm0 2.16c3.203 0 3.585.016 4.85.071 1.17.055 1.805.249 2.227.415.562.217.96.477 1.382.896.419.42.679.819.896 1.381.164.422.36 1.057.413 2.227.057 1.266.07 1.646.07 4.85s-.015 3.585-.074 4.85c-.061 1.17-.256 1.805-.421 2.227-.224.562-.479.96-.899 1.382-.419.419-.824.679-1.38.896-.42.164-1.065.36-2.235.413-1.274.057-1.649.07-4.859.07-3.211 0-3.586-.015-4.859-.074-1.171-.061-1.816-.256-2.236-.421-.569-.224-.96-.479-1.379-.899-.421-.419-.69-.824-.9-1.38-.165-.42-.359-1.065-.42-2.235-.045-1.26-.061-1.649-.061-4.844 0-3.196.016-3.586.061-4.861.061-1.17.255-1.814.42-2.234.21-.57.479-.96.9-1.381.419-.419.81-.689 1.379-.898.42-.166 1.051-.361 2.221-.421 1.275-.045 1.65-.06 4.859-.06l.045.03zm0 3.678c-3.405 0-6.162 2.76-6.162 6.162 0 3.405 2.76 6.162 6.162 6.162 3.405 0 6.162-2.76 6.162-6.162 0-3.405-2.76-6.162-6.162-6.162zM12 16c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4zm7.846-10.405c0 .795-.646 1.44-1.44 1.44-.795 0-1.44-.646-1.44-1.44 0-.794.646-1.439 1.44-1.439.793-.001 1.44.645 1.44 1.439z"/></svg></span>
            </div>
          </div>
        </div>
      </footer>
    </motion.div>
  );
}