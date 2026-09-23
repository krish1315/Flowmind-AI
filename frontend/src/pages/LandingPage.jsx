import React, { useState, useRef, useEffect } from 'react';
import { motion, useScroll, useTransform, useInView, AnimatePresence } from 'framer-motion';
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

// ---- Reusable animation helpers (no DOM restructure, just wrappers) ----
const fadeUpVariants = (delay = 0, y = 30) => ({
  hidden: { opacity: 0, y },
  show: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.7,
      delay,
      ease: [0.22, 1, 0.36, 1],
    },
  },
});

const stagger = {
  hidden: {},
  show: {
    transition: {
      staggerChildren: 0.08,
      delayChildren: 0.05,
    },
  },
};

// Animated counter that counts up when it enters the viewport
const CountUp = ({ value, suffix = '', duration = 1.6, className = '' }) => {
  const ref = useRef(null);
  const inView = useInView(ref, { once: true, amount: 0.5 });
  const [display, setDisplay] = useState('0');
  useEffect(() => {
    if (!inView) return;
    const start = performance.now();
    const numeric = parseFloat(value) || 0;
    const decimals = (value.toString().split('.')[1] || '').length;
    let raf;
    const tick = (now) => {
      const t = Math.min(1, (now - start) / (duration * 1000));
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay((numeric * eased).toFixed(decimals));
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [inView, value, duration]);
  return (
    <span ref={ref} className={className}>
      {display}
      {suffix}
    </span>
  );
};

// Staggered-char reveal for quotes/titles (wraps existing text, doesn't change content)
const StaggerText = ({ children, as: As = 'p', className = '', split = 'words', delay = 0 }) => {
  const text = typeof children === 'string' ? children : '';
  const items = split === 'chars' ? text.split('') : text.split(' ');
  const spaceChar = split === 'chars' ? '' : ' ';
  return (
    <As className={className}>
      <motion.span
        variants={stagger}
        initial="hidden"
        whileInView="show"
        viewport={{ once: true, amount: 0.4 }}
      >
        {items.map((s, i) => (
          <motion.span
            key={i}
            variants={fadeUpVariants(delay + i * 0.015, 8)}
            style={{ display: 'inline-block' }}
          >
            {s}
            {i < items.length - 1 ? spaceChar : null}
          </motion.span>
        ))}
      </motion.span>
    </As>
  );
};

// Section wrapper: add reveal + subtle parallaxed side glows (content untouched)
const SectionShell = ({
  children,
  id,
  className = '',
  delay = 0,
  glow = true,
}) => {
  const ref = useRef(null);
  return (
    <motion.section
      id={id}
      ref={ref}
      className={`relative z-10 ${className}`}
      variants={fadeUpVariants(delay, 40)}
      initial="hidden"
      whileInView="show"
      viewport={{ once: true, amount: 0.15 }}
    >
      {glow && (
        <>
          <motion.div
            className="pointer-events-none absolute -left-40 top-10 w-96 h-96 rounded-full bg-purple-500/10 blur-[120px]"
            aria-hidden="true"
            variants={fadeUpVariants(delay + 0.1, 60)}
          />
          <motion.div
            className="pointer-events-none absolute -right-40 bottom-10 w-96 h-96 rounded-full bg-cyan-500/10 blur-[120px]"
            aria-hidden="true"
            variants={fadeUpVariants(delay + 0.2, -60)}
          />
        </>
      )}
      {children}
    </motion.section>
  );
};

const LandingPage = () => {
  const [view, setView] = useState('landing'); // 'landing', 'features'
  const { scrollYProgress } = useScroll();

  // Hero parallax — driven by global scroll progress
  const heroParallax = useTransform(scrollYProgress, [0, 0.3], [0, -60]);
  const heroScale = useTransform(scrollYProgress, [0, 0.3], [1, 0.96]);
  const heroOpacity = useTransform(scrollYProgress, [0.15, 0.35], [1, 0.6]);
  const ambientDrift1 = useTransform(scrollYProgress, [0, 1], [0, -120]);
  const ambientDrift2 = useTransform(scrollYProgress, [0, 1], [0, 120]);
  const ambientDrift3 = useTransform(scrollYProgress, [0, 1], [0, 80]);

  // Scroll-progress page decoration (top bar)
  const progressWidth = useTransform(scrollYProgress, [0, 1], ['0%', '100%']);

  // Navbar scroll offset: must be declared unconditionally BEFORE any early return
  const navbarOffset = useTransform(scrollYProgress, [0, 0.05], [0, -4]);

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
    <div className="min-h-screen relative overflow-hidden isolate">
      {/* Global scroll progress bar (top of page, reacts live to scroll) */}
      <motion.div
        className="fixed top-0 left-0 right-0 h-[2px] z-[100] bg-gradient-to-r from-purple-500 via-fuchsia-400 to-cyan-400 origin-left pointer-events-none"
        style={{ scaleX: progressWidth }}
        aria-hidden="true"
      />

      {/* Ambient background — each glow drifts differently as the user scrolls */}
      <div className="ambient-bg">
        <motion.div
          className="ambient-glow-1"
          style={{ y: ambientDrift1 }}
          aria-hidden="true"
        />
        <motion.div
          className="ambient-glow-2"
          style={{ y: ambientDrift2 }}
          aria-hidden="true"
        />
        <motion.div
          className="ambient-glow-3"
          style={{ y: ambientDrift3 }}
          aria-hidden="true"
        />
      </div>

      {/* Aurora flame background: starts below hero, spans rest of page to the very bottom */}
      <div
        className="pointer-events-none absolute left-0 right-0 bottom-0 z-0 overflow-hidden"
        style={{ top: '80vh' }}
        aria-hidden="true"
      >
        {/* Base wash: dark aurora gradient so page under non-glass sections doesn't go pure black */}
        <div
          className="absolute inset-0 opacity-80"
          style={{
            background:
              'radial-gradient(ellipse 120% 80% at 50% 100%, rgba(16,185,129,0.14) 0%, rgba(34,211,238,0.07) 40%, rgba(79,70,229,0.06) 65%, transparent 90%)',
          }}
        />
        {/* Aurora flame 1: deep forest green — billows up from bottom-left */}
        <motion.div
          className="absolute rounded-full"
          style={{
            width: 900,
            height: 900,
            left: -240,
            bottom: -360,
            background:
              'radial-gradient(circle, rgba(16,185,129,0.6) 0%, rgba(5,150,105,0.38) 35%, rgba(6,95,70,0.18) 60%, transparent 75%)',
            filter: 'blur(120px)',
            mixBlendMode: 'screen',
          }}
          animate={{
            x: [0, 80, -40, 0],
            y: [0, -60, 30, 0],
            scale: [1, 1.08, 0.96, 1],
            rotate: [0, 6, -3, 0],
          }}
          transition={{ repeat: Infinity, duration: 18, ease: 'easeInOut' }}
        />
        {/* Aurora flame 2: mint/cyan + bright emerald flame up bottom-center-right */}
        <motion.div
          className="absolute rounded-full"
          style={{
            width: 1100,
            height: 1100,
            right: -300,
            bottom: -420,
            background:
              'radial-gradient(circle, rgba(45,212,191,0.55) 0%, rgba(34,211,238,0.35) 38%, rgba(16,185,129,0.2) 62%, transparent 78%)',
            filter: 'blur(140px)',
            mixBlendMode: 'screen',
          }}
          animate={{
            x: [0, -90, 40, 0],
            y: [0, 80, -40, 0],
            scale: [1, 1.05, 0.98, 1],
            rotate: [0, -5, 4, 0],
          }}
          transition={{ repeat: Infinity, duration: 22, ease: 'easeInOut' }}
        />
        {/* Aurora flame 3: tall cyan-green flame shooting up from middle-right */}
        <motion.div
          className="absolute rounded-[45%]"
          style={{
            width: 700,
            height: 1400,
            right: '5%',
            top: -100,
            background:
              'radial-gradient(ellipse 60% 100% at 50% 100%, rgba(94,234,212,0.46) 0%, rgba(16,185,129,0.28) 45%, rgba(34,211,238,0.12) 75%, transparent 90%)',
            filter: 'blur(110px)',
            mixBlendMode: 'screen',
          }}
          animate={{
            x: [0, -40, 60, 0],
            y: [0, 40, -30, 0],
            scaleY: [1, 1.08, 0.94, 1],
            scaleX: [1, 0.92, 1.05, 1],
            rotate: [0, -3, 2, 0],
          }}
          transition={{ repeat: Infinity, duration: 25, ease: 'easeInOut' }}
        />
        {/* Aurora flame 4: deep indigo/violet wash for dark violet corners */}
        <motion.div
          className="absolute rounded-full"
          style={{
            width: 800,
            height: 800,
            left: '35%',
            top: '15%',
            background:
              'radial-gradient(circle, rgba(99,102,241,0.34) 0%, rgba(139,92,246,0.20) 40%, rgba(79,70,229,0.09) 65%, transparent 80%)',
            filter: 'blur(140px)',
            mixBlendMode: 'screen',
          }}
          animate={{
            x: [0, 60, -60, 0],
            y: [0, 80, -60, 0],
            scale: [1, 1.04, 0.97, 1],
          }}
          transition={{ repeat: Infinity, duration: 30, ease: 'easeInOut' }}
        />
        {/* Aurora flame 5: subtle violet-purple hint bottom-center (reference has purple) */}
        <motion.div
          className="absolute rounded-full"
          style={{
            width: 750,
            height: 750,
            left: '20%',
            bottom: '-280px',
            background:
              'radial-gradient(circle, rgba(168,85,247,0.26) 0%, rgba(124,58,237,0.13) 45%, transparent 75%)',
            filter: 'blur(130px)',
            mixBlendMode: 'screen',
          }}
          animate={{
            x: [0, 100, -60, 0],
            y: [0, -80, 50, 0],
            scale: [1, 1.1, 0.95, 1],
          }}
          transition={{ repeat: Infinity, duration: 28, ease: 'easeInOut' }}
        />
        {/* Aurora flame 6: teal-turquoise top layer (the bright light-cyan highlights from reference) */}
        <motion.div
          className="absolute rounded-full"
          style={{
            width: 700,
            height: 700,
            right: '18%',
            top: '40%',
            background:
              'radial-gradient(circle, rgba(110,231,183,0.48) 0%, rgba(34,211,238,0.24) 40%, rgba(16,185,129,0.09) 68%, transparent 82%)',
            filter: 'blur(120px)',
            mixBlendMode: 'screen',
          }}
          animate={{
            x: [0, -70, 50, 0],
            y: [0, 50, -70, 0],
            scale: [1, 0.94, 1.08, 1],
          }}
          transition={{ repeat: Infinity, duration: 20, ease: 'easeInOut' }}
        />
        {/* Soft gradient veil at the top of the aurora layer so the transition at ~80vh is smooth against the hero tail */}
        <div
          className="absolute inset-x-0 top-0 h-56"
          style={{
            background:
              'linear-gradient(to bottom, rgba(10,10,15,1), rgba(10,10,15,0.6) 45%, rgba(10,10,15,0))',
          }}
        />
      </div>

      {/* Navbar — subtle fade + shrink once the user starts scrolling */}
      <motion.div
        style={{
          y: navbarOffset,
        }}
      >
        <Navbar
          onGetStarted={handleGetStarted}
          onFeatures={() => setView('features')}
        />
      </motion.div>

      {/* Hero Section — whole hero parallaxes, scales, and dims slightly on scroll */}
      <motion.div
        className="pt-24 relative"
        style={{
          y: heroParallax,
          scale: heroScale,
          opacity: heroOpacity,
          transformOrigin: 'center top',
        }}
      >
        <AiEmailFilterHero />
      </motion.div>

      {/* Live AI Metrics */}
      <SectionShell className="py-16 px-8" delay={0} customGlow={true}>
        <div className="container mx-auto max-w-6xl">
          <motion.div
            variants={fadeUpVariants(0, 24)}
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, amount: 0.5 }}
            className="text-center mb-10"
          >
            <StaggerText
              as="h2"
              className="text-3xl lg:text-4xl font-display font-bold mb-3"
              split="words"
            >
              Trusted by teams who value their time
            </StaggerText>
            <p className="text-gray-400">
              Real numbers from real users around the world
            </p>
          </motion.div>
          <motion.div
            className="glass-glow rounded-3xl p-12 border border-white/10"
            variants={fadeUpVariants(0.05, 24)}
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, amount: 0.3 }}
          >
            <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
              {stats.map((stat, i) => (
                <motion.div
                  key={stat.label}
                  variants={fadeUpVariants(i * 0.08, 30)}
                  whileHover={{ y: -6, scale: 1.03 }}
                  transition={{ type: 'spring', stiffness: 260, damping: 22 }}
                >
                  <div className="text-4xl lg:text-5xl font-display font-bold gradient-text mb-2">
                    <AnimatePresence>
                      {stat.value === '2.3x' ? (
                        <span key={stat.label}>{stat.value}{stat.suffix}</span>
                      ) : (
                        <CountUp
                          key={stat.label}
                          value={stat.value}
                          suffix={stat.suffix}
                        />
                      )}
                    </AnimatePresence>
                  </div>
                  <div className="text-gray-400 text-sm uppercase tracking-wider">
                    {stat.label}
                  </div>
                </motion.div>
              ))}
            </div>
          </motion.div>
        </div>
      </SectionShell>

      {/* Interactive Process Timeline */}
      <SectionShell className="py-24 px-8" delay={0}>
        <div className="container mx-auto max-w-6xl">
          <motion.div
            variants={fadeUpVariants(0, 24)}
            initial="hidden"
            whileInView="show"
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl lg:text-5xl font-display font-bold mb-4">
              How <span className="gradient-text">FlowMind</span> Works
            </h2>
            <StaggerText
              as="p"
              className="text-xl text-gray-400 max-w-2xl mx-auto"
              split="words"
              delay={0.05}
            >
              A seamless pipeline powered by next-generation intelligence
            </StaggerText>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {processSteps.map((step, i) => (
              <motion.div
                key={step.number}
                variants={fadeUpVariants(i * 0.15, 30)}
                initial="hidden"
                whileInView="show"
                viewport={{ once: true, amount: 0.25 }}
                whileHover={{ y: -8, scale: 1.02 }}
                transition={{ type: 'spring', stiffness: 260, damping: 22 }}
                className="group"
              >
                <div className="glass rounded-3xl p-8 border border-white/10 relative overflow-hidden">
                  <motion.div
                    className="absolute top-0 right-0 w-24 h-24 bg-gradient-to-br from-purple-500/20 to-cyan-500/20 rounded-bl-full"
                    aria-hidden="true"
                    whileInView={{ opacity: [0, 1], scale: [0.6, 1] }}
                    viewport={{ once: true }}
                    transition={{ delay: i * 0.15 + 0.2, duration: 0.7, ease: 'easeOut' }}
                  />
                  <motion.div
                    className="text-5xl font-display font-bold text-white/20 mb-4"
                    initial={{ x: -30, opacity: 0, rotate: -10 }}
                    whileInView={{ x: 0, opacity: 1, rotate: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: i * 0.15, duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
                  >
                    {step.number}
                  </motion.div>
                  <div className="text-xs text-cyan-400 uppercase tracking-widest mb-2">
                    {step.status}
                  </div>
                  <motion.h3
                    className="text-2xl font-display font-semibold mb-3"
                    initial={{ opacity: 0, y: 10 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: i * 0.15 + 0.15, duration: 0.5 }}
                  >
                    {step.title}
                  </motion.h3>
                  <StaggerText
                    as="p"
                    className="text-gray-400 text-sm leading-relaxed"
                    split="words"
                    delay={i * 0.15 + 0.25}
                  >
                    {step.description}
                  </StaggerText>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </SectionShell>

      {/* Features Section */}
      <SectionShell id="features" className="py-24 px-8" delay={0}>
        <div className="container mx-auto max-w-6xl">
          <motion.div
            variants={fadeUpVariants(0, 24)}
            initial="hidden"
            whileInView="show"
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
                  variants={fadeUpVariants(i * 0.1, 30)}
                  initial="hidden"
                  whileInView="show"
                  viewport={{ once: true, amount: 0.2 }}
                  whileHover={{ y: -8, scale: 1.02 }}
                  transition={{ type: 'spring', stiffness: 260, damping: 22 }}
                  className="group"
                >
                  <div className="glass rounded-3xl p-8 border border-white/10 h-full relative overflow-hidden">
                    <motion.div
                      className="w-14 h-14 rounded-2xl bg-gradient-to-br from-purple-500/30 to-cyan-500/30 flex items-center justify-center mb-6 border border-white/10"
                      whileHover={{
                        rotate: [0, -8, 8, -4, 0],
                        scale: 1.08,
                      }}
                      transition={{ duration: 0.5 }}
                      whileInView={{
                        opacity: [0, 1],
                        rotate: [-25, 0],
                        scale: [0.6, 1],
                      }}
                      viewport={{ once: true }}
                    >
                      <Icon className="w-7 h-7 text-cyan-300" />
                    </motion.div>
                    <h3 className="text-xl font-display font-semibold mb-3">
                      {feature.title}
                    </h3>
                    <StaggerText
                      as="p"
                      className="text-gray-400 text-sm leading-relaxed"
                      split="words"
                      delay={i * 0.05}
                    >
                      {feature.description}
                    </StaggerText>
                  </div>
                </motion.div>
              );
            })}
          </div>
        </div>
      </SectionShell>

      {/* Testimonials */}
      <SectionShell className="py-24 px-8" delay={0}>
        <div className="container mx-auto max-w-5xl">
          <motion.div
            variants={fadeUpVariants(0, 24)}
            initial="hidden"
            whileInView="show"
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
                variants={fadeUpVariants(i * 0.1, 30)}
                initial="hidden"
                whileInView="show"
                viewport={{ once: true, amount: 0.25 }}
                whileHover={{ y: -6, scale: 1.01 }}
                transition={{ type: 'spring', stiffness: 260, damping: 22 }}
              >
                <div className="glass rounded-3xl p-8 border border-white/10 h-full">
                  <StaggerText
                    as="p"
                    className="text-gray-300 leading-relaxed mb-6"
                    split="words"
                    delay={i * 0.05}
                  >
                    "{t.quote}"
                  </StaggerText>
                  <motion.div
                    className="flex items-center gap-4"
                    initial={{ opacity: 0, x: -20 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: i * 0.1 + 0.3, duration: 0.6 }}
                    whileHover={{ x: 4 }}
                  >
                    <motion.div
                      className="w-12 h-12 rounded-full bg-gradient-to-br from-purple-500/50 to-cyan-500/50 flex items-center justify-center"
                      whileHover={{ rotate: [0, -10, 10, 0], scale: 1.05 }}
                      transition={{ duration: 0.6 }}
                    >
                      <Users className="w-6 h-6 text-white" />
                    </motion.div>
                    <div>
                      <div className="font-semibold">{t.name}</div>
                      <div className="text-gray-400 text-sm">
                        {t.role}, {t.company}
                      </div>
                    </div>
                  </motion.div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </SectionShell>

      {/* Pricing */}
      <SectionShell className="py-24 px-8" delay={0}>
        <div className="container mx-auto max-w-5xl">
          <motion.div
            variants={fadeUpVariants(0, 24)}
            initial="hidden"
            whileInView="show"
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
                variants={fadeUpVariants(i * 0.1, 30)}
                initial="hidden"
                whileInView="show"
                viewport={{ once: true, amount: 0.25 }}
                whileHover={{ y: -8, scale: 1.02 }}
                transition={{ type: 'spring', stiffness: 260, damping: 22 }}
                className="group"
              >
                <motion.div
                  className={`rounded-3xl p-8 border transition-all duration-300 ${plan.featured ? 'glass-glow border-cyan-400/40' : 'glass border-white/10'}`}
                  whileInView={plan.featured ? { boxShadow: ['0 0 0 rgba(34,211,238,0)', '0 0 40px rgba(34,211,238,0.25)', '0 0 0 rgba(34,211,238,0)'] } : undefined}
                  viewport={{ once: true }}
                  transition={plan.featured ? { repeat: Infinity, duration: 3.2, ease: 'easeInOut' } : undefined}
                >
                  <div className="text-center mb-8">
                    <h3 className="text-xl font-display font-semibold mb-2">{plan.name}</h3>
                    <p className="text-gray-400 text-sm mb-6">{plan.description}</p>
                    <motion.div
                      className="flex items-end justify-center gap-1"
                      initial={{ scale: 0.7, opacity: 0 }}
                      whileInView={{ scale: 1, opacity: 1 }}
                      viewport={{ once: true }}
                      transition={{ delay: i * 0.1 + 0.15, duration: 0.7, ease: [0.22, 1, 0.36, 1], type: 'spring' }}
                    >
                      <div className="text-5xl font-display font-bold gradient-text">{plan.price}</div>
                      <div className="text-gray-400 mb-2">{plan.period}</div>
                    </motion.div>
                  </div>
                  <motion.ul
                    className="space-y-4 mb-8"
                    variants={stagger}
                    initial="hidden"
                    whileInView="show"
                    viewport={{ once: true, amount: 0.4 }}
                  >
                    {plan.features.map((f, j) => (
                      <motion.li
                        key={j}
                        variants={fadeUpVariants(0, 8)}
                        className="flex items-center gap-3 text-gray-300 text-sm"
                      >
                        <motion.div whileHover={{ rotate: [0, 10, -10, 0] }}>
                          <CheckCircle2 className="w-5 h-5 text-cyan-400 shrink-0" />
                        </motion.div>
                        <span>{f}</span>
                      </motion.li>
                    ))}
                  </motion.ul>
                  <Button
                    variant={plan.featured ? 'primary' : 'secondary'}
                    className="w-full"
                    onClick={handleGetStarted}
                  >
                    Get Started
                    <ArrowRight size={18} className="ml-2" />
                  </Button>
                </motion.div>
              </motion.div>
            ))}
          </div>
        </div>
      </SectionShell>

      {/* Final CTA */}
      <SectionShell className="py-24 px-8" delay={0}>
        <div className="container mx-auto max-w-4xl">
          <motion.div
            variants={fadeUpVariants(0, 30)}
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, amount: 0.3 }}
            className="glass-glow rounded-3xl p-12 text-center border border-white/10 relative overflow-hidden"
          >
            {/* Animated background beams inside CTA card */}
            <motion.div
              className="pointer-events-none absolute -top-20 -left-20 w-80 h-80 rounded-full bg-purple-500/30 blur-3xl"
              aria-hidden="true"
              animate={{ x: [0, 40, 0], y: [0, -20, 0], opacity: [0.5, 0.8, 0.5] }}
              transition={{ repeat: Infinity, duration: 6, ease: 'easeInOut' }}
            />
            <motion.div
              className="pointer-events-none absolute -bottom-20 -right-20 w-80 h-80 rounded-full bg-cyan-500/30 blur-3xl"
              aria-hidden="true"
              animate={{ x: [0, -40, 0], y: [0, 20, 0], opacity: [0.5, 0.8, 0.5] }}
              transition={{ repeat: Infinity, duration: 7, ease: 'easeInOut' }}
            />
            <div className="relative z-10">
              <StaggerText
                as="h2"
                className="text-4xl lg:text-5xl font-display font-bold mb-6"
                split="words"
              >
                Your Inbox, <span className="gradient-text">Reimagined</span>
              </StaggerText>
              <StaggerText
                as="p"
                className="text-xl text-gray-400 mb-10 max-w-2xl mx-auto"
                split="words"
                delay={0.1}
              >
                Join thousands of users who've transformed how they work with email.
              </StaggerText>
              <motion.div
                initial={{ opacity: 0, y: 16, scale: 0.95 }}
                whileInView={{ opacity: 1, y: 0, scale: 1 }}
                viewport={{ once: true }}
                transition={{ delay: 0.35, duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
                whileHover={{ scale: 1.04 }}
                whileTap={{ scale: 0.97 }}
                className="inline-block"
              >
                <Button size="lg" onClick={handleGetStarted}>
                  Start Free Today
                  <ArrowRight size={20} className="ml-2" />
                </Button>
              </motion.div>
            </div>
          </motion.div>
        </div>
      </SectionShell>

      {/* Footer */}
      <motion.footer
        className="py-16 px-8 relative z-10 border-t border-white/10"
        variants={fadeUpVariants(0, 40)}
        initial="hidden"
        whileInView="show"
        viewport={{ once: true, amount: 0.2 }}
      >
        <div className="container mx-auto max-w-6xl">
          <motion.div
            className="grid md:grid-cols-4 gap-10 mb-12"
            variants={stagger}
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, amount: 0.2 }}
          >
            <motion.div variants={fadeUpVariants(0, 14)} className="md:col-span-2">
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
            </motion.div>

            <motion.div variants={fadeUpVariants(0.05, 14)}>
              <h4 className="text-lg font-semibold mb-6">Product</h4>
              <ul className="space-y-3">
                <li><button onClick={() => setView('features')} className="text-gray-400 hover:text-white transition-colors">Features</button></li>
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">Pricing</a></li>
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">API</a></li>
              </ul>
            </motion.div>

            <motion.div variants={fadeUpVariants(0.1, 14)}>
              <h4 className="text-lg font-semibold mb-6">Company</h4>
              <ul className="space-y-3">
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">About</a></li>
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">Blog</a></li>
                <li><a href="#" className="text-gray-400 hover:text-white transition-colors">Contact</a></li>
              </ul>
            </motion.div>
          </motion.div>

          <motion.div
            className="border-t border-white/10 pt-8 flex flex-col md:flex-row justify-between items-center gap-6"
            variants={fadeUpVariants(0.2, 14)}
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, amount: 0.3 }}
          >
            <p className="text-gray-400 text-sm">
              © 2024 FlowMind AI. All rights reserved.
            </p>
            <div className="flex gap-6">
              <a href="#" className="text-gray-400 hover:text-white transition-colors text-sm">Privacy</a>
              <a href="#" className="text-gray-400 hover:text-white transition-colors text-sm">Terms</a>
            </div>
          </motion.div>
        </div>
      </motion.footer>
    </div>
  );
};

export default LandingPage;
