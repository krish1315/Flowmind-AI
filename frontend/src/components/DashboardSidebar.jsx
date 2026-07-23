import React from 'react';
import { motion } from 'framer-motion';
import { 
  Inbox, 
  Trash2, 
  AlertCircle, 
  ClipboardList, 
  Landmark, 
  Users, 
  FileText, 
  Zap, 
  Settings,
  Calendar,
  Search,
  Bell,
  ChevronLeft,
  User
} from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
import Logo from './Logo';

function cn(...inputs) {
  return twMerge(clsx(inputs));
}

const DashboardSidebar = ({ activeCategory, setActiveCategory, categories, collapsed, setCollapsed }) => {
  const getIcon = (category) => {
    switch (category) {
      case 'important': return <Inbox />;
      case 'unwanted': return <Trash2 />;
      case 'unknown': return <AlertCircle />;
      case 'assignment': return <ClipboardList />;
      case 'finance': return <Landmark />;
      case 'meeting': return <Users />;
      case 'invoice': return <FileText />;
      default: return <FileText />;
    }
  };

  return (
    <motion.aside
      initial={{ width: collapsed ? 80 : 280 }}
      animate={{ width: collapsed ? 80 : 280 }}
      className="glass border-r border-white/10 h-screen sticky top-0 z-30 overflow-hidden transition-all duration-300"
    >
      <div className="p-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10">
            <Logo className="w-full h-full drop-shadow-[0_0_20px_rgba(168,85,247,0.5)]" />
          </div>
          {!collapsed && (
            <motion.span
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-xl font-bold font-display gradient-text"
            >
              FlowMind AI
            </motion.span>
          )}
        </div>
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="p-2 rounded-lg hover:bg-white/10 transition-colors text-text-secondary"
        >
          <ChevronLeft className={cn(collapsed && 'rotate-180')} size={20} />
        </button>
      </div>

      <div className="px-4 mb-6">
        {!collapsed && (
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-tertiary" />
            <input
              type="text"
              placeholder="Search emails..."
              className="w-full bg-white/5 border border-white/10 rounded-xl py-2.5 pl-10 pr-4 text-sm focus:outline-none focus:border-purple-400/50 transition-all"
            />
          </div>
        )}
      </div>

      <nav className="px-4 space-y-2">
        {categories.map((category) => (
          <button
            key={category}
            onClick={() => setActiveCategory(category)}
            className={cn(
              'w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200',
              activeCategory === category
                ? 'bg-gradient-to-r from-purple-600/30 to-cyan-600/30 border border-purple-400/30 text-white shadow-lg shadow-purple-500/10'
                : 'text-text-secondary hover:bg-white/5 hover:text-white'
            )}
          >
            <span className={activeCategory === category ? 'text-cyan-300' : ''}>
              {getIcon(category)}
            </span>
            {!collapsed && (
              <span className="capitalize">
                {category.replace('_', ' ')}
              </span>
            )}
          </button>
        ))}
      </nav>
    </motion.aside>
  );
};

export default DashboardSidebar;
