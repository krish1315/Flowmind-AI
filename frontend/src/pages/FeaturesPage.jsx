import React from 'react';
import { motion } from 'framer-motion';
import {
  Brain,
  Zap,
  Shield,
  Clock,
  Database,
  Sparkles,
  Cpu,
  BarChart3,
  ArrowLeft,
  CheckCircle2,
  Activity,
  TrendingUp
} from 'lucide-react';
import Button from '../components/Button';

const FeaturesPage = ({ onBack }) => {
  const allFeatures = [
    {
      category: 'Core Intelligence',
      features: [
        {
          icon: Brain,
          title: 'Neural Email Classification',
          description: 'Advanced AI understands context, tone, and intent to sort emails with human-level accuracy.',
          details: ['99.2% classification accuracy', 'Adaptive learning', 'Context-aware tagging']
        },
        {
          icon: Activity,
          title: 'Realtime Priority Detection',
          description: 'Instantly identifies high-impact messages and flags them before you even open your inbox.',
          details: ['Smart sender scoring', 'Urgency detection', 'Custom priority rules']
        },
      ]
    },
    {
      category: 'Automation',
      features: [
        {
          icon: Zap,
          title: 'Adaptive Workflows',
          description: 'AI learns your habits and creates automated workflows that improve over time.',
          details: ['Smart auto-replies', 'Automated sorting', 'Custom triggers']
        },
        {
          icon: Clock,
          title: 'Snooze & Remind',
          description: 'Intelligent reminders that surface emails exactly when you need them.',
          details: ['Smart timing suggestions', 'Follow-up reminders', 'Deadline extraction']
        },
      ]
    },
    {
      category: 'Security & Privacy',
      features: [
        {
          icon: Shield,
          title: 'Advanced Threat Detection',
          description: 'AI-powered security that identifies phishing, spam, and malicious content instantly.',
          details: ['Real-time scanning', 'Phishing detection', 'Zero-trust architecture']
        },
        {
          icon: Database,
          title: 'Enterprise-grade Privacy',
          description: 'Your data stays yours. End-to-end encryption and zero-data-storage options.',
          details: ['E2E encryption', 'GDPR compliant', 'On-premise available']
        },
      ]
    },
    {
      category: 'Productivity',
      features: [
        {
          icon: Sparkles,
          title: 'AI Summarization',
          description: 'Get concise, intelligent summaries of long emails in milliseconds.',
          details: ['Smart TL;DR generation', 'Action item extraction', 'Key point highlighting']
        },
        {
          icon: BarChart3,
          title: 'Productivity Analytics',
          description: 'Beautiful insights into your email habits and time-saving metrics.',
          details: ['Response time tracking', 'Productivity score', 'Trend analysis']
        },
      ]
    },
  ];

  return (
    <div className="min-h-screen relative overflow-hidden isolate">
      {/* Ambient background */}
      <div className="ambient-bg">
        <div className="ambient-glow-1" />
        <div className="ambient-glow-2" />
        <div className="ambient-glow-3" />
      </div>

      <div className="container mx-auto px-8 pt-28 pb-24 relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center gap-4 mb-12"
        >
          <Button variant="secondary" onClick={onBack}>
            <ArrowLeft size={18} className="mr-2" />
            Back
          </Button>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="text-center mb-16"
        >
          <h1 className="text-5xl lg:text-6xl font-display font-bold mb-4">
            Powerful <span className="gradient-text">Features</span>
          </h1>
          <p className="text-xl text-gray-400 max-w-3xl mx-auto">
            Everything you need to transform how you work with email
          </p>
        </motion.div>

        {/* All Features */}
        <div className="space-y-16">
          {allFeatures.map((category, catIdx) => (
            <motion.div
              key={category.category}
              initial={{ opacity: 0, y: 40 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 + catIdx * 0.1 }}
            >
              <h2 className="text-3xl font-display font-bold mb-8 text-center lg:text-left">
                {category.category}
              </h2>
              <div className="grid md:grid-cols-2 gap-6">
                {category.features.map((feature, featIdx) => {
                  const Icon = feature.icon;
                  return (
                    <motion.div
                      key={feature.title}
                      initial={{ opacity: 0, y: 30 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.3 + catIdx * 0.1 + featIdx * 0.05 }}
                      whileHover={{ y: -8, scale: 1.02 }}
                      className="group"
                    >
                      <div className="glass-glow rounded-3xl p-10 border border-white/10 h-full">
                        <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-purple-500/30 to-cyan-500/30 flex items-center justify-center mb-6 border border-white/10">
                          <Icon className="w-8 h-8 text-cyan-300" />
                        </div>
                        <h3 className="text-2xl font-display font-semibold mb-3">
                          {feature.title}
                        </h3>
                        <p className="text-gray-400 mb-6 leading-relaxed">
                          {feature.description}
                        </p>
                        <div className="space-y-2">
                          {feature.details.map((detail, i) => (
                            <div key={i} className="flex items-center gap-3 text-gray-300 text-sm">
                              <CheckCircle2 className="w-5 h-5 text-cyan-400 shrink-0" />
                              <span>{detail}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            </motion.div>
          ))}
        </div>

        {/* Final CTA */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.8 }}
          className="mt-24"
        >
          <div className="glass-glow rounded-3xl p-12 text-center border border-white/10">
            <h2 className="text-4xl font-display font-bold mb-4">
              Ready to <span className="gradient-text">Transform</span> Your Inbox?
            </h2>
            <p className="text-xl text-gray-400 mb-10 max-w-2xl mx-auto">
              Start your free trial and experience intelligent email management.
            </p>
            <Button size="lg" onClick={onBack}>
              Get Started Free
            </Button>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default FeaturesPage;
