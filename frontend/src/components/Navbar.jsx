import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Menu, X, ArrowRight, ChevronRight } from 'lucide-react';

const Navbar = ({ onGetStarted, onFeatures }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const navItems = [
    { name: 'Features', onClick: onFeatures, id: 'features' },
  ];

  return (
    <motion.nav
      initial={{ y: -100 }}
      animate={{ y: 0 }}
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${scrolled ? 'glass-glow py-3' : 'py-5'}`}
    >
      <div className="container mx-auto px-8">
        <div className="flex items-center justify-between">
          <div
            className="flex items-center gap-3 cursor-pointer"
            onClick={() => {
              window.scrollTo({ top: 0, behavior: 'smooth' });
              if (isOpen) setIsOpen(false);
            }}
          >
            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-purple-500/80 to-cyan-500/80 flex items-center justify-center shadow-[0_0_20px_rgba(168,85,247,0.5)]">
              <img
                src="/flowmind-logo.png"
                alt="FlowMind AI"
                className="w-7 h-7 object-contain"
                onError={(e) => {
                  // Fallback if logo not found
                  e.target.style.display = 'none';
                }}
              />
            </div>
            <span className="text-xl font-bold bg-gradient-to-r from-purple-400 to-cyan-300 bg-clip-text text-transparent">
              FlowMind AI
            </span>
          </div>

          {/* Desktop Nav */}
          <div className="hidden md:flex items-center gap-8">
            {navItems.map((item, i) => (
              <motion.button
                key={item.name}
                onClick={item.onClick}
                initial={{ opacity: 0, y: -20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
                className="text-gray-400 hover:text-white transition-colors relative group"
              >
                {item.name}
                <span className="absolute bottom-0 left-0 w-0 h-0.5 bg-gradient-to-r from-purple-500 to-cyan-400 group-hover:w-full transition-all duration-300" />
              </motion.button>
            ))}
            <motion.button
              onClick={onGetStarted}
              initial={{ opacity: 0, y: -20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              className="glass-glow px-6 py-3 rounded-xl border border-cyan-400/30 text-white font-medium hover:border-cyan-400/60 transition-all duration-300 flex items-center gap-2"
            >
              Get Started
              <ArrowRight size={18} />
            </motion.button>
          </div>

          {/* Mobile Menu Toggle */}
          <button
            className="md:hidden text-white p-2"
            onClick={() => setIsOpen(!isOpen)}
          >
            {isOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>

        {/* Mobile Nav */}
        <AnimatePresence>
          {isOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="md:hidden mt-4 overflow-hidden"
            >
              <div className="glass rounded-2xl p-6 flex flex-col gap-4">
                {navItems.map((item, i) => (
                  <motion.button
                    key={item.name}
                    onClick={() => {
                      item.onClick();
                      setIsOpen(false);
                    }}
                    initial={{ x: -20, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    transition={{ delay: i * 0.1 }}
                    className="flex items-center justify-between text-gray-400 hover:text-white py-2"
                  >
                    {item.name}
                    <ChevronRight size={16} />
                  </motion.button>
                ))}
                <motion.button
                  onClick={() => {
                    onGetStarted();
                    setIsOpen(false);
                  }}
                  initial={{ x: -20, opacity: 0 }}
                  animate={{ x: 0, opacity: 1 }}
                  transition={{ delay: 0.2 }}
                  className="w-full mt-2 glass-glow px-6 py-3 rounded-xl border border-cyan-400/30 text-white font-medium hover:border-cyan-400/60 transition-all duration-300 flex items-center justify-center gap-2"
                >
                  Get Started
                  <ArrowRight size={18} />
                </motion.button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.nav>
  );
};

export default Navbar;
