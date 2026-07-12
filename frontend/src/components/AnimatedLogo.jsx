import React, { useState, useEffect } from 'react';
import { motion, useAnimation, useMotionValue, useSpring } from 'framer-motion';
import { clsx } from 'clsx';

const AnimatedLogo = ({ 
  size = 200, 
  showOrbit = true, 
  showParticles = true,
  interactive = true
}) => {
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 });
  const springX = useSpring(0, { stiffness: 200, damping: 20 });
  const springY = useSpring(0, { stiffness: 200, damping: 20 });
  const controls = useAnimation();

  useEffect(() => {
    const handleMouseMove = (e) => {
      const x = (e.clientX / window.innerWidth - 0.5) * 20;
      const y = (e.clientY / window.innerHeight - 0.5) * 20;
      springX.set(x);
      springY.set(y);
    };

    if (interactive) {
      window.addEventListener('mousemove', handleMouseMove);
      return () => window.removeEventListener('mousemove', handleMouseMove);
    }
  }, [interactive, springX, springY]);

  useEffect(() => {
    controls.start({
      scale: [1, 1.05, 1],
      transition: { duration: 3, repeat: Infinity, ease: 'easeInOut' }
    });
  }, [controls]);

  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      {/* Outer Orbital Rings */}
      {showOrbit && (
        <>
          <motion.div
            className="absolute rounded-full border border-electric-400/20"
            style={{
              width: size * 1.6,
              height: size * 1.6,
            }}
            animate={{
              rotate: 360,
            }}
            transition={{
              duration: 25,
              repeat: Infinity,
              ease: 'linear',
            }}
          >
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-2 h-2 bg-electric-400 rounded-full shadow-[0_0_10px_rgba(34,211,238,0.8)]" />
          </motion.div>

          <motion.div
            className="absolute rounded-full border border-purple-400/20"
            style={{
              width: size * 1.3,
              height: size * 1.3,
            }}
            animate={{
              rotate: -360,
            }}
            transition={{
              duration: 20,
              repeat: Infinity,
              ease: 'linear',
            }}
          >
            <div className="absolute bottom-0 left-1/2 -translate-x-1/2 w-2 h-2 bg-purple-400 rounded-full shadow-[0_0_10px_rgba(168,85,247,0.8)]" />
          </motion.div>

          <motion.div
            className="absolute rounded-full border border-neon-400/20"
            style={{
              width: size * 1.0,
              height: size * 1.0,
            }}
            animate={{
              rotate: 360,
            }}
            transition={{
              duration: 15,
              repeat: Infinity,
              ease: 'linear',
            }}
          >
            <div className="absolute right-0 top-1/2 -translate-y-1/2 w-1.5 h-1.5 bg-neon-400 rounded-full shadow-[0_0_8px_rgba(56,189,248,0.8)]" />
          </motion.div>
        </>
      )}

      {/* Energy Particles */}
      {showParticles && (
        <div className="absolute inset-0 pointer-events-none">
          {[...Array(8)].map((_, i) => (
            <motion.div
              key={i}
              className="absolute w-1 h-1 rounded-full"
              style={{
                background: i % 2 === 0 ? '#a855f7' : '#06b6d4',
                boxShadow: i % 2 === 0 
                  ? '0 0 10px #a855f7' 
                  : '0 0 10px #06b6d4',
              }}
              animate={{
                x: [
                  Math.cos(i * Math.PI / 4) * (size * 0.8),
                  Math.cos((i + 1) * Math.PI / 4) * (size * 0.8),
                ],
                y: [
                  Math.sin(i * Math.PI / 4) * (size * 0.8),
                  Math.sin((i + 1) * Math.PI / 4) * (size * 0.8),
                ],
                opacity: [0.3, 1, 0.3],
              }}
              transition={{
                duration: 3 + i * 0.5,
                repeat: Infinity,
                ease: 'easeInOut',
                delay: i * 0.2,
              }}
            />
          ))}
        </div>
      )}

      {/* Main Logo with Parallax */}
      <motion.div
        className="relative z-10"
        style={{
          x: interactive ? springX : 0,
          y: interactive ? springY : 0,
        }}
        animate={controls}
        whileHover={{ 
          scale: 1.1,
          rotate: interactive ? [0, 2, -2, 0] : 0,
          transition: { duration: 0.5 }
        }}
      >
        <div className="relative">
          {/* Glow effect behind logo */}
          <div 
            className="absolute inset-0 rounded-full blur-2xl opacity-60"
            style={{
              background: 'radial-gradient(circle, rgba(168,85,247,0.4) 0%, rgba(6,182,212,0.3) 50%, transparent 70%)',
              transform: 'scale(1.3)',
            }}
          />
          
          {/* Logo Image */}
          <img
            src="https://coresg-normal.trae.ai/api/ide/v1/text_to_image?prompt=FlowMind%20AI%20logo%20futuristic%20purple%20cyan%20gradient&image_size=square_hd"
            alt="FlowMind AI"
            className="relative z-10 drop-shadow-2xl"
            style={{
              width: size,
              height: size,
              filter: 'drop-shadow(0 0 20px rgba(168,85,247,0.5)) drop-shadow(0 0 40px rgba(6,182,212,0.3))',
            }}
          />

          {/* Inner glow */}
          <div 
            className="absolute inset-0 rounded-full pointer-events-none"
            style={{
              background: 'radial-gradient(circle at 30% 30%, rgba(255,255,255,0.2) 0%, transparent 50%)',
              mixBlendMode: 'overlay',
            }}
          />
        </div>
      </motion.div>

      {/* Pulsing Core */}
      <motion.div
        className="absolute w-8 h-8 rounded-full bg-gradient-to-r from-purple-500 to-electric-400 blur-md"
        animate={{
          scale: [1, 1.3, 1],
          opacity: [0.5, 0.8, 0.5],
        }}
        transition={{
          duration: 2,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
      />
    </div>
  );
};

export default AnimatedLogo;
