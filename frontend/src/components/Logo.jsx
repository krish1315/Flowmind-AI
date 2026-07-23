import React from 'react';

const Logo = ({ className = '' }) => (
  <svg 
    className={className}
    viewBox="0 0 256 256" 
    fill="none" 
    xmlns="http://www.w3.org/2000/svg"
  >
    {/* Background glow effects */}
    <defs>
      <radialGradient id="logoGlow1" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stopColor="#a855f7" stopOpacity="0.4" />
        <stop offset="100%" stopColor="#a855f7" stopOpacity="0" />
      </radialGradient>
      <radialGradient id="logoGlow2" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.3" />
        <stop offset="100%" stopColor="#22d3ee" stopOpacity="0" />
      </radialGradient>
      <linearGradient id="logoGradient" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#a855f7" />
        <stop offset="50%" stopColor="#6366f1" />
        <stop offset="100%" stopColor="#22d3ee" />
      </linearGradient>
    </defs>

    {/* Outer circle */}
    <circle cx="128" cy="128" r="100" stroke="url(#logoGradient)" strokeWidth="8" fill="none" />
    
    {/* Inner decorative lines */}
    <circle cx="128" cy="128" r="80" stroke="url(#logoGradient)" strokeWidth="4" fill="none" opacity="0.5" />

    {/* Main 'F' shape */}
    <g transform="translate(40, 30)">
      <path 
        d="M80 40 L80 180 M80 40 L140 40 M80 90 L120 90 M80 140 L130 140" 
        stroke="url(#logoGradient)" 
        strokeWidth="20" 
        strokeLinecap="round" 
        strokeLinejoin="round" 
        fill="none"
      />
    </g>
    
    {/* Sparkle */}
    <g transform="translate(180, 50)">
      <path 
        d="M20 0 L25 15 L40 20 L25 25 L20 40 L15 25 L0 20 L15 15 Z" 
        fill="url(#logoGradient)" 
        opacity="0.8"
      />
    </g>
  </svg>
);

export default Logo;
