import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import {
  Mail,
  AlertTriangle,
  Star,
  ShoppingBag,
  Briefcase,
  User,
  TrendingUp,
  Archive,
  Zap
} from 'lucide-react';

// Categories with styling
const CATEGORIES = [
  { id: 'work', name: 'Work', color: '#22d3ee', icon: Briefcase, count: 89 },
  { id: 'personal', name: 'Personal', color: '#22c55e', icon: User, count: 67 },
  { id: 'priority', name: 'Priority', color: '#ec4899', icon: TrendingUp, count: 23 },
  { id: 'spam', name: 'Spam', color: '#f97316', icon: AlertTriangle, count: 124 },
  { id: 'promotions', name: 'Promotions', color: '#a855f7', icon: ShoppingBag, count: 213 },
  { id: 'archive', name: 'Archive', color: '#64748b', icon: Archive, count: 456 },
];

// Floating particle component
const FloatingParticle = ({ delay, x, y, size }) => (
  <motion.div
    className="absolute rounded-full bg-white/40"
    style={{ width: size, height: size, left: x, top: y }}
    initial={{ opacity: 0, scale: 0 }}
    animate={{
      opacity: [0, 0.7, 0],
      scale: [0, 1.8, 0],
      x: [0, 30, 0],
      y: [0, -50, 0],
    }}
    transition={{
      duration: 4,
      repeat: Infinity,
      delay,
      ease: 'easeInOut',
    }}
  />
);

// Animated email card
const AnimatedEmail = ({ email, index }) => {
  return (
    <motion.div
      className="absolute z-30"
      initial={{ x: -300, y: 150 + index * 80, opacity: 0, scale: 0.5 }}
      animate={{
        x: [ -300, -100, 0, 400 ],
        y: [ 150 + index * 80, 50, 0, -100 - index * 50 ],
        opacity: [0, 1, 1, 0],
        scale: [0.5, 1, 1, 0.5],
        rotate: [0, 5, -5, 0],
      }}
      transition={{
        duration: 10,
        repeat: Infinity,
        delay: email.delay,
        ease: 'easeInOut',
      }}
    >
      <div
        className="glass rounded-xl p-3 border border-white/20 shadow-lg"
        style={{ boxShadow: `0 0 20px ${email.color}40` }}
      >
        <div className="flex items-center gap-2 mb-2">
          <div
            className="w-6 h-6 rounded-full flex items-center justify-center"
            style={{ background: `linear-gradient(135deg, ${email.color}, ${email.color}80)` }}
          >
            <Mail className="w-3 h-3 text-white" />
          </div>
          <div className="text-xs text-gray-400 truncate max-w-[100px]">
            {email.subject}
          </div>
        </div>
        <div className="h-1 w-full bg-white/10 rounded-full overflow-hidden">
          <motion.div
            className="h-full"
            style={{ background: `linear-gradient(90deg, ${email.color}, ${email.color}80)` }}
            initial={{ width: '0%' }}
            animate={{ width: '100%' }}
            transition={{
              duration: 2,
              repeat: Infinity,
              delay: email.delay,
              ease: 'easeInOut',
            }}
          />
        </div>
      </div>
    </motion.div>
  );
};

// AI Core component
const AiCore = ({ mousePos }) => {
  return (
    <div className="relative w-80 h-80 flex items-center justify-center">
      {/* Outer rotating rings */}
      {[...Array(4)].map((_, i) => (
        <motion.div
          key={i}
          className="absolute rounded-full border border-dashed"
          style={{
            width: `${140 + i * 50}px`,
            height: `${140 + i * 50}px`,
            borderColor: i % 2 === 0 ? 'rgba(34, 211, 238, 0.4)' : 'rgba(168, 85, 247, 0.3)',
          }}
          animate={{ rotate: i % 2 === 0 ? 360 : -360 }}
          transition={{
            duration: 25 + i * 8,
            repeat: Infinity,
            ease: 'linear',
          }}
        />
      ))}

      {/* Central pulsing glow */}
      <motion.div
        className="absolute w-52 h-52 rounded-full"
        style={{
          background: 'radial-gradient(circle, rgba(168,85,247,0.7) 0%, rgba(34,211,238,0.3) 40%, transparent 70%)',
        }}
        animate={{
          scale: [1, 1.3, 1],
          opacity: [0.5, 1, 0.5],
        }}
        transition={{
          duration: 4,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
      />

      {/* Core glass shell */}
      <motion.div
        className="relative z-10 glass-glow rounded-full p-8 border border-cyan-400/50 shadow-2xl"
        style={{
          x: mousePos.x * 0.05,
          y: mousePos.y * 0.05,
        }}
      >
        <div className="w-28 h-28 flex items-center justify-center">
          <div className="w-20 h-20 rounded-full bg-gradient-to-br from-purple-500/80 to-cyan-500/80 flex items-center justify-center shadow-[0_0_30px_rgba(168,85,247,0.6)]">
            {/* Your custom logo will appear here once you place it in /public */}
            <img
              src="/flowmind-logo.png"
              alt="FlowMind AI"
              className="w-14 h-14 object-contain drop-shadow-lg"
              onError={(e) => {
                // Fallback to Zap icon if logo not found yet
                e.target.style.display = 'none';
                e.target.nextElementSibling.style.display = 'block';
              }}
            />
            <Zap className="w-10 h-10 text-white drop-shadow-lg hidden" />
          </div>
        </div>
        <div className="text-center mt-4">
          <div className="text-xs font-display text-cyan-300 tracking-widest uppercase">
            AI Processing
          </div>
        </div>
      </motion.div>

      {/* Scanning beams */}
      {[...Array(5)].map((_, i) => (
        <motion.div
          key={i}
          className="absolute w-0.5 h-48 bg-gradient-to-t from-transparent via-cyan-400 to-transparent"
          style={{
            transformOrigin: 'center bottom',
            bottom: '50%',
          }}
          animate={{
            rotate: [i * 72, i * 72 + 360],
            opacity: [0, 0.8, 0],
          }}
          transition={{
            duration: 6,
            repeat: Infinity,
            delay: i * 0.8,
            ease: 'linear',
          }}
        />
      ))}

      {/* Floating particles */}
      {[...Array(25)].map((_, i) => (
        <FloatingParticle
          key={i}
          delay={i * 0.25}
          x={Math.random() * 300 - 150}
          y={Math.random() * 300 - 150}
          size={Math.random() * 4 + 2}
        />
      ))}
    </div>
  );
};

// Category card component
const CategoryCard = ({ category, index }) => {
  const Icon = category.icon;
  return (
    <motion.div
      initial={{ opacity: 0, y: 40, x: 30 }}
      whileInView={{ opacity: 1, y: 0, x: 0 }}
      viewport={{ once: true }}
      transition={{ delay: index * 0.1 }}
      whileHover={{ scale: 1.05, y: -5 }}
      className="group"
    >
      <div className="glass rounded-2xl p-5 border border-white/10 hover:border-white/30 transition-all duration-300">
        <div className="flex items-center gap-3 mb-3">
          <div
            className="w-12 h-12 rounded-xl flex items-center justify-center shadow-lg"
            style={{
              background: `linear-gradient(135deg, ${category.color}, ${category.color}80)`,
              boxShadow: `0 0 20px ${category.color}40`,
            }}
          >
            <Icon className="w-6 h-6 text-white" />
          </div>
          <div className="flex-1">
            <div className="text-sm font-medium capitalize">{category.name}</div>
          </div>
          <motion.div
            key={category.count}
            initial={{ scale: 0.5, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="text-xl font-display font-bold bg-gradient-to-r from-purple-400 to-cyan-300 bg-clip-text text-transparent"
          >
            {category.count}
          </motion.div>
        </div>

        {/* Mini stack animation */}
        <div className="relative h-14 overflow-hidden">
          {[...Array(3)].map((_, i) => (
            <motion.div
              key={i}
              className="absolute left-0 right-0 glass rounded-lg p-2.5 border border-white/5"
              style={{ top: `${i * 10}px` }}
              animate={{
                y: [0, -6, 0],
                opacity: [0.6, 1, 0.6],
              }}
              transition={{
                duration: 2.5,
                repeat: Infinity,
                delay: i * 0.35,
                ease: 'easeInOut',
              }}
            >
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-full bg-white/10" />
                <div className="flex-1">
                  <div className="h-2.5 bg-white/10 rounded w-3/4 mb-1" />
                  <div className="h-1.5 bg-white/5 rounded w-1/2" />
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </motion.div>
  );
};

// Main Hero component
const AiEmailFilterHero = () => {
  const [mousePos, setMousePos] = useState({ x: 0, y: 0 });
  const containerRef = useRef(null);

  useEffect(() => {
    const handleMouseMove = (e) => {
      const rect = containerRef.current?.getBoundingClientRect();
      if (rect) {
        setMousePos({
          x: e.clientX - rect.left - rect.width / 2,
          y: e.clientY - rect.top - rect.height / 2,
        });
      }
    };
    window.addEventListener('mousemove', handleMouseMove);
    return () => window.removeEventListener('mousemove', handleMouseMove);
  }, []);

  // Mock emails for animation
  const mockEmails = [
    { id: 1, subject: 'Invoice #2024-05', color: '#22d3ee', delay: 0 },
    { id: 2, subject: 'Flash Sale!', color: '#a855f7', delay: 2 },
    { id: 3, subject: 'Meeting Tomorrow', color: '#ec4899', delay: 4 },
    { id: 4, subject: 'Free Gift', color: '#f97316', delay: 6 },
    { id: 5, subject: 'Lunch Plans?', color: '#22c55e', delay: 3 },
  ];

  return (
    <div
      ref={containerRef}
      className="relative overflow-hidden min-h-[90vh] w-full flex flex-col lg:flex-row items-center justify-center gap-16 px-8 py-20"
    >
      {/* Background video (desktop only, mobile falls back to existing ambient) */}
      <video
        className="hidden md:block absolute top-0 left-0 w-full h-full object-cover z-0"
        autoPlay
        muted
        loop
        playsInline
        preload="none"
        aria-hidden="true"
        role="presentation"
      >
        <source src="/hero.mp4" type="video/mp4" />
      </video>

      {/* Gradient overlay for text readability */}
      <div className="absolute inset-0 z-10 bg-gradient-to-b from-[#0A0A1A]/60 via-[#0A0A1A]/20 to-[#0A0A1A]/80" />

      {/* Ambient background */}
      <div className="absolute inset-0 pointer-events-none z-0">
        <div className="absolute top-1/4 left-1/4 w-[30rem] h-[30rem] rounded-full bg-purple-500/20 blur-[120px]" />
        <div className="absolute bottom-1/4 right-1/4 w-[28rem] h-[28rem] rounded-full bg-cyan-500/20 blur-[120px]" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[38rem] h-[38rem] rounded-full bg-gradient-to-br from-purple-900/30 via-transparent to-cyan-900/30 blur-3xl" />
      </div>

      {/* Existing hero content wrapper — bumped above overlay via z-20, preserves original flex layout */}
      <div className="relative z-20 w-full flex flex-col lg:flex-row items-center justify-center gap-16">
      {/* Left - Hero content */}
      <div className="relative z-10 max-w-xl text-center lg:text-left">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="inline-flex items-center gap-2 glass px-4 py-2 rounded-full mb-6 border border-cyan-400/30"
        >
          <Zap className="w-4 h-4 text-yellow-400" />
          <span className="text-sm text-gray-400">
            AI-Powered Email Intelligence
          </span>
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ delay: 0.1 }}
          className="text-5xl lg:text-7xl font-bold mb-6 leading-tight"
        >
          <span className="bg-gradient-to-r from-purple-500 to-cyan-400 bg-clip-text text-transparent">
            Intelligent
          </span>
          <br />
          <span className="text-white">Email Filtering</span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ delay: 0.2 }}
          className="text-xl text-gray-400 mb-8 max-w-lg mx-auto lg:mx-0"
        >
          Watch emails get classified, sorted, and organized by our advanced AI
          in real-time. A cinematic preview of your future inbox.
        </motion.p>
      </div>

      {/* Center - AI Core */}
      <div className="relative z-10">
        <AiCore mousePos={mousePos} />

        {/* Animated email particles */}
        <div className="absolute inset-0 pointer-events-none">
          {mockEmails.map((email, i) => (
            <AnimatedEmail key={email.id} email={email} index={i} />
          ))}
        </div>
      </div>

      {/* Right - Category cards */}
      <div className="w-full lg:w-80 z-20">
        <div className="grid grid-cols-2 lg:grid-cols-1 gap-5">
          {CATEGORIES.map((category, i) => (
            <CategoryCard key={category.id} category={category} index={i} />
          ))}
        </div>
      </div>
      </div>
    </div>
  );
};

export default AiEmailFilterHero;
