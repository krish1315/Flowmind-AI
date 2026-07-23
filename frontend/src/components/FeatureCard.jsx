import React from 'react';
import { motion } from 'framer-motion';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs) {
  return twMerge(clsx(inputs));
}

const FeatureCard = ({ icon: Icon, title, description, delay = 0 }) => {
  return (
    <motion.div
      initial={{ opacity: 0, y: 30 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-50px' }}
      transition={{ duration: 0.5, delay }}
      whileHover={{ 
        y: -10, 
        rotateX: 5,
        scale: 1.02 
      }}
      className="group relative"
    >
      <div className="absolute inset-0 rounded-2xl bg-gradient-to-br from-purple-500/20 via-transparent to-electric-500/20 opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
      
      <div className="relative glass rounded-2xl p-8 border border-white/10 group-hover:border-purple-400/30 transition-all duration-300">
        <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-xl bg-gradient-to-br from-purple-500/20 to-electric-500/20 group-hover:from-purple-500/40 group-hover:to-electric-500/40 transition-all duration-300">
          <Icon className="h-7 w-7 text-electric-300 group-hover:text-white transition-colors duration-300" />
        </div>
        
        <h3 className="mb-3 text-xl font-semibold font-display text-white group-hover:text-electric-200 transition-colors duration-300">
          {title}
        </h3>
        
        <p className="text-text-secondary leading-relaxed">
          {description}
        </p>

        <div className="mt-4 h-1 w-0 group-hover:w-full bg-gradient-to-r from-purple-500 to-electric-400 transition-all duration-500 rounded-full" />
      </div>
    </motion.div>
  );
};

export default FeatureCard;
