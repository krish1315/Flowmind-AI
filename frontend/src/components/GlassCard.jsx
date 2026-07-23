import React from 'react';
import { motion } from 'framer-motion';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs) {
  return twMerge(clsx(inputs));
}

const GlassCard = ({ 
  children, 
  glow = false, 
  hoverEffect = true, 
  className,
  ...props 
}) => {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-50px' }}
      whileHover={hoverEffect ? { y: -8, scale: 1.02 } : {}}
      transition={{ duration: 0.5, ease: 'easeOut' }}
      className={cn(
        'relative rounded-2xl p-6 transition-all duration-300',
        glow ? 'glass-glow' : 'glass',
        className
      )}
      {...props}
    >
      {children}
    </motion.div>
  );
};

export default GlassCard;
