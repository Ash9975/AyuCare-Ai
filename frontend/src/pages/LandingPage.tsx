'use client';

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { useTheme } from 'next-themes';
import {
  Leaf, Shield, Brain, Target, BookOpen, HeartPulse, Stethoscope,
  Search, Activity, History, CheckCircle, Sun, Moon, Mail,
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';

/*
  Brand glyphs: lucide-react no longer ships Instagram/LinkedIn marks, so the
  two official 24×24 simple-icons paths are inlined (fill=currentColor, so
  they inherit the same hover/focus colors as the Mail icon next to them).
*/
function InstagramGlyph({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44 1.44-.645 1.44-1.44-.644-1.44-1.44-1.44z" />
    </svg>
  );
}

function LinkedinGlyph({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.225 0z" />
    </svg>
  );
}

const features = [
  {
    icon: Stethoscope,
    title: 'Symptom Recognition',
    description: 'Pick from a searchable list or describe what you feel in your own words. We recognise 130+ symptoms and ask the follow-up questions that matter.',
    color: 'bg-ayurveda-600',
  },
  {
    icon: Search,
    title: 'Possible Conditions, Explained',
    description: 'See which conditions the model considered and exactly why — supporting symptoms, what is missing, and where the model is uncertain, in everyday English.',
    color: 'bg-dosha-vata',
  },
  {
    icon: Activity,
    title: 'Personalised Care Guidance',
    description: 'Safe lifestyle, diet, sleep, monitoring and when to seek care — kept separate from the condition list so it never reads as a diagnosis.',
    color: 'bg-dosha-kapha',
  },
  {
    icon: Shield,
    title: 'Safety Screening First',
    description: 'Emergency red flags are checked before anything else and block the routine assessment, telling you to seek care instead of showing a wellness plan.',
    color: 'bg-dosha-pitta',
  },
  {
    icon: History,
    title: 'Assessment History & Progress',
    description: 'Every check is saved to your account. Compare symptoms over time, see which ones recur, and record how things actually went.',
    color: 'bg-dosha-vata',
  },
  {
    icon: Brain,
    title: 'Prakriti & Vikriti (optional)',
    description: 'Explore your Ayurvedic constitution as a secondary wellness feature — never used to predict disease or override serious symptoms.',
    color: 'bg-dosha-kapha',
  },
];

const steps = [
  { step: 1, title: 'Enter Your Symptoms', desc: 'Pick from a searchable list or describe them in your own words. We recognise what we can and tell you what we could not.', icon: Stethoscope },
  { step: 2, title: 'Answer Quick Questions', desc: 'Duration, severity, how it is changing, plus questions specific to your symptoms — tap to answer, free text always available.', icon: Target },
  { step: 3, title: 'Safety Screening', desc: 'Red flags are checked first. Anything urgent blocks the routine assessment and tells you to seek care instead.', icon: Shield },
  { step: 4, title: 'Conditions & Care Guidance', desc: 'Possible conditions with why they fit and what is missing, then a separate care guidance section — plus an optional AI explanation.', icon: Activity },
];

const trustItems = [
  { icon: Shield, label: 'Emergency screening first' },
  { icon: CheckCircle, label: 'No probabilities presented as disease risk' },
  { icon: BookOpen, label: 'Explanations in everyday English' },
  { icon: HeartPulse, label: 'Not a diagnosis — ever' },
];

const sectionLinks = [
  { id: 'features', label: 'Features' },
  { id: 'how-it-works', label: 'How It Works' },
  { id: 'safety', label: 'Safety' },
];

const socialLinks = [
  { href: 'https://www.instagram.com/aashish__21_/', label: 'Instagram', icon: InstagramGlyph },
  { href: 'https://www.linkedin.com/in/ashish-pimpalshende/', label: 'LinkedIn', icon: LinkedinGlyph },
  { href: 'mailto:ash.pimpalshende@gmail.com', label: 'Email', icon: Mail },
];

// Evaluated once at module load so the footer year never changes mid-session
// and the render stays pure.
const CURRENT_YEAR = new Date().getFullYear();

/**
 * In-page anchor that actually scrolls.
 *
 * `<Link to="#features">` only pushes a router state change — react-router
 * does not move the viewport — so the nav links used to do nothing but rewrite
 * the URL. This keeps a real `href` (keyboard, right-click and copy-link all
 * work) and scrolls with the fixed navbar offset applied via `scroll-mt-*`
 * on the target sections.
 */
function scrollToSection(id: string) {
  return (event: React.MouseEvent<HTMLAnchorElement>) => {
    const target = document.getElementById(id);
    if (!target) return;
    event.preventDefault();
    target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    window.history.replaceState(null, '', `#${id}`);
  };
}

export function LandingPage() {
  // Theme toggle for the marketing page; next-themes persists the choice and
  // falls back to the OS preference while the value is still "system".
  const { resolvedTheme, setTheme } = useTheme();
  const [themeMounted, setThemeMounted] = useState(false);
  useEffect(() => setThemeMounted(true), []);
  const isDark = themeMounted && resolvedTheme === 'dark';

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="min-h-screen bg-gradient-to-b from-sage-50 via-card to-sage-50"
    >
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-card/80 backdrop-blur-sm border-b border-sage-100" aria-label="Primary">
        <div className="container-main flex items-center justify-between h-16">
          <Link to="/" className="flex items-center gap-2" aria-label="AyuCare home">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center">
              <Leaf className="w-5 h-5 text-white" />
            </div>
            <span className="font-display font-bold text-xl text-sage-900">AyuCare</span>
          </Link>

          <div className="hidden md:flex items-center gap-8">
            {sectionLinks.map((link) => (
              <a
                key={link.id}
                href={`#${link.id}`}
                onClick={scrollToSection(link.id)}
                className="text-sage-600 hover:text-sage-900 font-medium transition-colors"
              >
                {link.label}
              </a>
            ))}
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              className="p-2 text-sage-500 hover:text-sage-700 rounded-lg hover:bg-sage-100"
              onClick={() => setTheme(isDark ? 'light' : 'dark')}
              aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
              title={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
            >
              {isDark ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>
            <Link to="/login" className="text-sage-600 hover:text-sage-900 font-medium transition-colors hidden sm:block">
              Sign In
            </Link>
            <Link to="/register" className="hidden sm:block">
              <Button size="md">Get Started Free</Button>
            </Link>
            <Link to="/register" className="sm:hidden">
              <Button size="sm">Get Started Free</Button>
            </Link>
          </div>
        </div>

        {/* Section links stay reachable on small screens instead of vanishing */}
        <div className="md:hidden container-main flex gap-5 overflow-x-auto pb-2 -mt-1 scrollbar-hide">
          {sectionLinks.map((link) => (
            <a
              key={link.id}
              href={`#${link.id}`}
              onClick={scrollToSection(link.id)}
              className="text-sm text-sage-600 hover:text-sage-900 font-medium whitespace-nowrap transition-colors"
            >
              {link.label}
            </a>
          ))}
        </div>
      </nav>

      {/* Hero Section */}
      <section className="pt-36 md:pt-32 pb-20 px-4">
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
                <span className="bg-gradient-to-r from-ayurveda-500 via-dosha-pitta to-dosha-kapha bg-clip-text text-transparent dark:bg-none dark:text-ayurveda-400">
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
              className="flex flex-col sm:flex-row items-center justify-center gap-4"
            >
              <Link to="/register" className="w-full sm:w-auto">
                <Button size="lg" className="w-full sm:w-auto px-10 py-4 text-lg">
                  <Stethoscope className="w-5 h-5 mr-2" />
                  Check Your Symptoms
                </Button>
              </Link>
              <a
                href="#how-it-works"
                onClick={scrollToSection('how-it-works')}
                className="w-full sm:w-auto"
              >
                <Button size="lg" variant="secondary" className="w-full sm:w-auto px-10 py-4 text-lg">
                  <Target className="w-5 h-5 mr-2" />
                  See How It Works
                </Button>
              </a>
            </motion.div>
          </div>
        </div>
      </section>

      {/* Trust Indicators — honest statements about how the product behaves */}
      <section id="safety" className="py-12 px-4 bg-card border-y border-sage-100 scroll-mt-28 md:scroll-mt-20">
        <div className="container-main">
          <div className="flex flex-wrap justify-center items-center gap-x-8 gap-y-4 text-sage-600">
            {trustItems.map((item) => (
              <div key={item.label} className="flex items-center gap-2">
                <item.icon className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400" aria-hidden="true" />
                <span className="font-medium">{item.label}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-20 px-4 bg-card scroll-mt-28 md:scroll-mt-20">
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
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: '-60px' }}
                transition={{ delay: i * 0.05 }}
                className="p-6 bg-sage-50 rounded-2xl border border-sage-100 hover:border-ayurveda-200 dark:hover:border-ayurveda-900 transition-colors"
              >
                <div className={`w-12 h-12 rounded-xl flex items-center justify-center mb-4 ${feature.color}`}>
                  <feature.icon className="w-6 h-6 text-on" aria-hidden="true" />
                </div>
                <h3 className="font-semibold text-sage-900 mb-2">{feature.title}</h3>
                <p className="text-sage-600 text-sm">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-20 px-4 bg-sage-50 scroll-mt-28 md:scroll-mt-20">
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
            {steps.map((step, i) => (
              <motion.div
                key={step.step}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: '-60px' }}
                transition={{ delay: i * 0.05 }}
                className="relative"
              >
                <div className="absolute -left-6 top-0 hidden md:block" aria-hidden="true">
                  <div className="w-1 h-full bg-sage-200" />
                </div>
                <div className="relative z-10 p-6 bg-card rounded-2xl border border-sage-200">
                  <div className="w-12 h-12 rounded-xl bg-ayurveda-100 dark:bg-ayurveda-900 flex items-center justify-center mb-4">
                    <step.icon className="w-6 h-6 text-ayurveda-600 dark:text-ayurveda-400" aria-hidden="true" />
                  </div>
                  <div className="flex items-center gap-2 mb-3">
                    <span className="text-3xl font-bold text-ayurveda-600 dark:text-ayurveda-400" aria-hidden="true">{step.step}</span>
                    <h3 className="font-semibold text-sage-900">{step.title}</h3>
                  </div>
                  <p className="text-sage-600 text-sm">{step.desc}</p>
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
          <p className="text-white mb-8 max-w-xl mx-auto">
            Free to start. Safety screening runs first, and nothing here is a
            substitute for professional medical advice.
          </p>
          <Link to="/register" className="inline-block">
            <Button size="lg" variant="secondary" className="w-full sm:w-auto px-10 py-4 text-lg bg-card text-ayurveda-600 hover:bg-ayurveda-50 dark:bg-sage-900 dark:text-sage-50 dark:hover:bg-white">
              <Stethoscope className="w-5 h-5 mr-2" />
              Start Your First Check
            </Button>
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 px-4 border-t border-sage-200 bg-card">
        <div className="container-main">
          <div className="grid md:grid-cols-3 gap-8 mb-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center">
                  <Leaf className="w-5 h-5 text-white" />
                </div>
                <span className="font-display font-bold text-xl text-sage-900">AyuCare</span>
              </div>
              <p className="text-sage-600 text-sm">
                Ayurvedic wellness intelligence for the modern world — built on
                classical references such as Charaka Samhita, Sushruta Samhita
                and Ashtanga Hridaya. Not a substitute for professional medical
                advice.
              </p>
              <div className="flex items-center gap-3 mt-5">
                {socialLinks.map((social) => (
                  <a
                    key={social.label}
                    href={social.href}
                    target={social.href.startsWith('mailto:') ? undefined : '_blank'}
                    rel={social.href.startsWith('mailto:') ? undefined : 'noopener noreferrer'}
                    aria-label={social.href.startsWith('mailto:') ? `Email AyuCare` : `AyuCare on ${social.label}`}
                    className="p-2 rounded-lg text-sage-500 hover:text-ayurveda-600 dark:hover:text-ayurveda-400 hover:bg-sage-100 transition-colors"
                  >
                    <social.icon className="w-5 h-5" aria-hidden="true" />
                  </a>
                ))}
              </div>
            </div>

            <div>
              <h4 className="font-semibold text-sage-900 mb-4">Product</h4>
              <ul className="space-y-2 text-sm text-sage-600">
                <li><Link to="/symptoms" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Check Symptoms</Link></li>
                <li><Link to="/symptoms/history" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Previous Assessments</Link></li>
                <li><Link to="/chat" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">AI Assistant</Link></li>
                <li><Link to="/assessment" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Prakriti &amp; Vikriti</Link></li>
                <li><Link to="/progress" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Progress Tracking</Link></li>
                <li><Link to="/daily-planner" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Daily Planner</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="font-semibold text-sage-900 mb-4">Explore</h4>
              <ul className="space-y-2 text-sm text-sage-600">
                <li><a href="#features" onClick={scrollToSection('features')} className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Features</a></li>
                <li><a href="#how-it-works" onClick={scrollToSection('how-it-works')} className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">How It Works</a></li>
                <li><a href="#safety" onClick={scrollToSection('safety')} className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Safety &amp; Limitations</a></li>
                <li><Link to="/login" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Sign In</Link></li>
                <li><Link to="/register" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">Create Account</Link></li>
              </ul>
            </div>
          </div>

          <div className="pt-8 border-t border-sage-200 flex flex-col md:flex-row items-center justify-between gap-4">
            <p className="text-sm text-sage-500 text-center md:text-left">
              © {CURRENT_YEAR} AyuCare. Not a substitute for professional medical advice. Always consult a qualified practitioner.
            </p>
            <div className="flex items-center gap-4 text-sm text-sage-500">
              <a href="mailto:ash.pimpalshende@gmail.com" className="hover:text-ayurveda-600 dark:hover:text-ayurveda-400 transition-colors">
                ash.pimpalshende@gmail.com
              </a>
            </div>
          </div>
        </div>
      </footer>
    </motion.div>
  );
}
