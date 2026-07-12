import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Brain,
  Zap,
  Clock,
  Shield,
  Database,
  Sparkles,
  ArrowRight,
  CheckCircle2,
  Users,
  TrendingUp
} from 'lucide-react';
import AiEmailFilterHero from '../components/AiEmailFilterHero';
import Navbar from '../components/Navbar';
import Button from '../components/Button';
import FeaturesPage from './FeaturesPage';

const LandingPage = () => {
  const [view, setView] = useState('landing'); // 'landing', 'features'

  if (view === 'features') {
    return <FeaturesPage onBack={() => setView('landing')} />;
  }

  // Redirect to backend login
  const handleGetStarted = () => {
    window.location.href = 'http://localhost:8000/auth/login';
  };

  // Features data
  const features = [
    {
      icon: Brain,
      title: 'Neural Classification',
      description: 'Advanced AI understands email context and intent with human-level intelligence.',
    },
    {
      icon: Zap,
      title: 'Realtime Prioritization',
      description: 'Instantly identifies high-impact messages before they get lost in your inbox.',
    },
    {
      icon: Shield,
      title: 'Smart Security',
      description: 'Automatically detects and filters malicious emails using AI pattern recognition.',
    },
    {
      icon: Clock,
      title: 'Time-Saving Automation',
      description: 'Adaptive workflows learn your habits and handle repetitive tasks for you.',
    },
    {
      icon: Database,
      title: 'Intelligent Archive',
      description: 'Context-aware organization that retrieves emails faster than ever.',
    },
    {
      icon: Sparkles,
      title: 'AI Summarization',
      description: 'Concise, intelligent summaries of long emails in milliseconds, not minutes.',
    },
  ];

  // Process timeline
  const processSteps = [
    {
      number: '01',
      title: 'Email Enters',
      description: 'Your messages arrive securely through our encrypted pipeline.',
      status: 'INCOMING'
    },
    {
      number: '02',
      title: 'AI Scans',
      description: 'Neural engine analyzes content, sender, and context in realtime.',
      status: 'PROCESSING'
    },
    {
      number: '03',
      title: 'Intelligent Classification',
      description: 'Every email is tagged, sorted, and prioritized with 99.2% accuracy.',
      status: 'CLASSIFYING'
    },
    {
      number: '04',
      title: 'Smart Organization',
      description: 'Automatically routed to the perfect place in your intelligent inbox.',
      status: 'COMPLETE'
    },
  ];

  // Stats
  const stats = [
    { label: 'Emails Processed', value: '12.5', suffix: 'M+' },
    { label: 'Time Saved', value: '82', suffix: '%' },
    { label: 'Accuracy Rate', value: '99.2', suffix: '%' },
    { label: 'Productivity', value: '2.3x', suffix: '' },
  ];

  // Testimonials
  const testimonials = [
    {
      name: 'Sarah Chen',
      role: 'Product Lead',
      company: 'TechScale',
      quote: 'FlowMind cut my email time in half. It\'s like having an executive assistant who knows exactly what matters.',
    },
    {
      name: 'Marcus Rodriguez',
      role: 'Founder',
      company: 'Startup Studio',
      quote: 'The AI prioritization changed how I work. I no longer miss critical messages in the chaos.',
    },
    {
      name: 'Emily Watson',
      role: 'Engineering Manager',
      company: 'CloudSystems',
      quote: 'Smart, fast, and beautifully designed. This is how email should feel in 2024.',
    },
  ];

  // Pricing tiers
  const pricingPlans = [
    {
      name: 'Starter',
      price: '$12',
      period: '/mo',
      description: 'Perfect for personal use',
      features: [
        'AI email filtering',
        'Priority detection',
        '3 inboxes',
        'Basic analytics',
      ],
    },
    {
      name: 'Pro',
      price: '$29',
      period: '/mo',
      description: 'For professionals and teams',
      features: [
        'Everything in Starter',
        'AI summarization',
        'Unlimited inboxes',
        'Team collaboration',
        'Advanced analytics',
      ],
      featured: true,
    },
    {
      name: 'Enterprise',
      price: 'Custom',
      period: '',
      description: 'For large organizations',
      features: [
        'Everything in Pro',
        'Custom AI training',
        'API access',
        'Dedicated support',
        'SLA guarantee',
      ],
    },
  ];

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Ambient background */}
      <div className="ambient-bg">
        <div className="ambient-glow-1" />
        <div className="ambient-glow-2" />
        <div className="ambient-glow-3" />
      </div>

      <Navbar
        onGetStarted={handleGetStarted}
        onFeatures={() => setView('features')}
      />

      {/* Hero Section */}
      <div className="pt-24">
        <AiEmailFilterHero />
      </div>

      {/* Live AI Metrics */}
      <section className="py-16 px-8 relative z-10">
        <div className="container mx-auto max-w-6xl">
          <div className="glass-glow rounded-3xl p-12 border border-white/10">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
              {stats.map((stat, i) => (
                <motion.div
                  key={stat.label}
                  initial={{ opacity: 0, y: 30 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: i * 0.1 }}
                >
                  <div className="text-4xl lg:text-5xl font-display font-bold gradient-text mb-2">
                    {stat.value}{stat.suffix}
                  </div>
                  <div className="text-gray-400 text-sm uppercase tracking-wider">
                    {stat.label}
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Process Timeline */}
      <section className="py-24 px-8 relative z-10">
        <div className="container mx-auto max-w-6xl">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl lg:text-5xl font-display font-bold mb-4">
              How <span className="gradient-text">FlowMind</span> Works
            </h2>
            <p className="text-xl text-gray-400 max-w-2xl mx-auto">
              A seamless pipeline powered by next-generation intelligence
            </p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {processSteps.map((step, i) => (
              <motion.div
                key={step.number}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.15 }}
                whileHover={{ y: -8, scale: 1.02 }}
                className="group"
              >
                <div className="glass rounded-3xl p-8 border border-white/10 relative overflow-hidden">
                  <div className="absolute top-0 right-0 w-24 h-24 bg-gradient-to-br from-purple-500/20 to-cyan-500/20 rounded-bl-full" />
                  <div className="text-5xl font-display font-bold text-white/20 mb-4">
                    {step.number}
                  </div>
                  <div className="text-xs text-cyan-400 uppercase tracking-widest mb-2">
                    {step.status}
                  </div>
                  <h3 className="text-2xl font-display font-semibold mb-3">
                    {step.title}
                  </h3>
                  <p className="text-gray-400 text-sm leading-relaxed">
                    {step.description}
                  </p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-24 px-8 relative z-10">
        <div className="container mx-auto max-w-6xl">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl lg:text-5xl font-display font-bold mb-4">
              Intelligent <span className="gradient-text">Features</span>
            </h2>
            <p className="text-xl text-gray-400 max-w-2xl mx-auto">
              Built with premium AI, designed for human productivity
            </p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((feature, i) => {
              const Icon = feature.icon;
              return (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 30 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: i * 0.1 }}
                  whileHover={{ y: -8, scale: 1.02 }}
                  className="group"
                >
                  <div className="glass rounded-3xl p-8 border border-white/10 h-full">
                    <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-purple-500/30 to-cyan-500/30 flex items-center justify-center mb-6 border border-white/10">
                      <Icon className="w-7 h-7 text-cyan-300" />
                    </div>
                    <h3 className="text-xl font-display font-semibold mb-3">
                      {feature.title}
                    </h3>
                    <p className="text-gray-400 text-sm leading-relaxed">
                      {feature.description}
                    </p>
                  </div>
                </motion.div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Testimonials */}
      <section className="py-24 px-8 relative z-10">
        <div className="container mx-auto max-w-5xl">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl lg:text-5xl font-display font-bold mb-4">
              Loved by <span className="gradient-text">Innovators</span>
            </h2>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-6">
            {testimonials.map((t, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.1 }}
              >
                <div className="glass rounded-3xl p-8 border border-white/10 h-full">
                  <p className="text-gray-300 leading-relaxed mb-6">
                    "{t.quote}"
                  </p>
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-full bg-gradient-to-br from-purple-500/50 to-cyan-500/50 flex items-center justify-center">
                      <Users className="w-6 h-6 text-white" />
                    </div>
                    <div>
                      <div className="font-semibold">{t.name}</div>
                      <div className="text-gray-400 text-sm">
                        {t.role}, {t.company}
                      </div>
                    </div>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section className="py-24 px-8 relative z-10">
        <div className="container mx-auto max-w-5xl">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl lg:text-5xl font-display font-bold mb-4">
              Simple, <span className="gradient-text">Premium</span> Pricing
            </h2>
            <p className="text-xl text-gray-400">
              Choose the perfect plan for your workflow
            </p>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-6">
            {pricingPlans.map((plan, i) => (
              <motion.div
                key={plan.name}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.1 }}
                whileHover={{ y: -8, scale: 1.02 }}
                className="group"
              >
                <div className={`rounded-3xl p-8 border transition-all duration-300 ${plan.featured ? 'glass-glow border-cyan-400/40' : 'glass border-white/10'}`}>
                  <div className="text-center mb-8">
                    <h3 className="text-xl font-display font-semibold mb-2">{plan.name}</h3>
                    <p className="text-gray-400 text-sm mb-6">{plan.description}</p>
                    <div className="flex items-end justify-center gap-1">
                      <div className="text-5xl font-display font-bold gradient-text">{plan.price}</div>
                      <div className="text-gray-400 mb-2">{plan.period}</div>
                    </div>
                  </div>
                  <ul className="space-y-4 mb-8">
                    {plan.features.map((f, i) => (
                      <li key={i} className="flex items-center gap-3 text-gray-300 text-sm">
                        <CheckCircle2 className="w-5 h-5 text-cyan-400 shrink-0" />
                        <span>{f}</span>
                      </li>
                    ))}
                  </ul>
                  <Button
                    variant={plan.featured ? 'primary' : 'secondary'}
                    className="w-full"
                    onClick={handleGetStarted}
                  >
                    Get Started
                    <ArrowRight size={18} className="ml-2" />
                  </Button>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="py-24 px-8 relative z-10">
        <div className="container mx-auto max-w-4xl">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="glass-glow rounded-3xl p-12 text-center border border-white/10"
          >
            <h2 className="text-4xl lg:text-5xl font-display font-bold mb-6">
              Your Inbox, <span className="gradient-text">Reimagined</span>
            </h2>
            <p className="text-xl text-gray-400 mb-10 max-w-2xl mx-auto">
              Join thousands of users who've transformed how they work with email.
            </p>
            <Button size="lg" onClick={handleGetStarted}>
              Start Free Today
              <ArrowRight size={20} className="ml-2" />
            </Button>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-16 px-8 relative z-10 border-t border-white/10">
        <div className="container mx-auto max-w-6xl">
          <div className="grid md:grid-cols-4 gap-10 mb-12">
            <div className="md:col-span-2">
              <div className="flex items-center gap-3 mb-6">
                <div className="w-10 h-10 rounded-full bg-gradient-to-br from-purple-500/80 to-cyan-500/80 flex items-center justify-center shadow-[0_0_20px_rgba(168,85,247,0.5)]">
                  <img
                    src="/flowmind-logo.png"
                    alt="FlowMind AI"
                    className="w-7 h-7 object-contain"
                    onError={(e) => { e.target.style.display = 'none'; }}
                  />
                </div>
                <span className="text-xl font-display font-bold gradient-text">FlowMind AI</span>
              </div>
              <p className="text-gray-400 mb-6 max-w-md">
                Intelligence that organizes, prioritizes, and transforms how you handle email.
              </p>
            </div>

            <div>
              <h4 className="text-lg font-semibold mb-6">Product</h4>
              <ul className="space-y-3">
                <li><button onClick={() => setView('features')} className="text-gray-400 hover:text-white transition-colors">Features</button></li>
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">Pricing</a></li>
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">API</a></li>
              </ul>
            </div>

            <div>
              <h4 className="text-lg font-semibold mb-6">Company</h4>
              <ul className="space-y-3">
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">About</a></li>
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">Blog</a></li>
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">Contact</a></li>
              </ul>
            </div>
          </div>

          <div className="border-t border-white/10 pt-8 flex flex-col md:flex-row justify-between items-center gap-6">
            <p className="text-gray-400 text-sm">
              © 2024 FlowMind AI. All rights reserved.
            </p>
            <div className="flex gap-6">
              <a href="#" className="text-gray-400 hover:text-white transition-colors text-sm">Privacy</a>
              <a href="#" className="text-gray-400 hover:text-white transition-colors text-sm">Terms</a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;
