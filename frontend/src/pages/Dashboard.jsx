import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  RefreshCw, 
  ShieldAlert, 
  LogOut,
  Bell,
  Zap,
  Activity,
  TrendingUp,
  Clock,
  Calendar as CalendarIcon,
  BarChart3,
  Brain,
  Mail,
  Inbox,
  CheckCircle2,
  AlertTriangle,
  Users,
  FolderOpen,
  Sparkles,
  Cpu,
  User,
  X,
  Trash2
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area, PieChart, Pie, Cell } from 'recharts';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

import DashboardSidebar from '../components/DashboardSidebar';
import GlassCard from '../components/GlassCard';
import Button from '../components/Button';
import { 
  fetchEmails, 
  getEmailsByCategory, 
  getCategories, 
  deleteEmail,
  deleteUnwanted,
  getUserProfile,
  saveUserProfile,
  getNotifications,
  markNotificationRead,
  deleteNotification,
  generateDemoNotifications,
  getDashboardStats,
  getDeadlines,
  getInboxSummary
} from '../services/api';
import EmailList from '../components/EmailList';

// Utility for merging classes
function cn(...inputs) {
  return twMerge(clsx(inputs));
}

const Dashboard = ({ onBack, userEmail: initialEmail }) => {
  const [emails, setEmails] = useState([]);
  const [categories, setCategories] = useState(['unknown', 'unwanted', 'assignment', 'meeting', 'finance', 'urgent_form']);
  const [activeCategory, setActiveCategory] = useState('unknown');
  const [loading, setLoading] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  // Get tokens and userEmail dynamically from localStorage/prop
  const getTokens = () => ({
    accessToken: localStorage.getItem('accessToken') || '',
    refreshToken: localStorage.getItem('refreshToken') || ''
  });
  const userEmail = initialEmail || localStorage.getItem('userEmail') || 'demo@flowmind.ai';
  
  // State for new features
  const [showProfileModal, setShowProfileModal] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showDeadlinesModal, setShowDeadlinesModal] = useState(false);
  const [showAISummaryModal, setShowAISummaryModal] = useState(false);
  const [inboxSummary, setInboxSummary] = useState('');
  const [isLoadingSummary, setIsLoadingSummary] = useState(false);
  const [userProfile, setUserProfile] = useState({
    full_name: '',
    phone: '',
    address: '',
    date_of_birth: '',
    occupation: '',
    company: ''
  });
  const [notifications, setNotifications] = useState([]);
  const [dashboardData, setDashboardData] = useState(null);
  const [deadlines, setDeadlines] = useState([]);

  // Load emails when category changes
  useEffect(() => {
    loadEmails(activeCategory);
  }, [activeCategory]);

  // Load dashboard data on mount
  useEffect(() => {
    loadDashboardData();
    loadUserProfile();
    loadNotifications();
  }, []);

  const loadEmails = async (category) => {
    setLoading(true);
    const currentTokens = getTokens();
    try {
      const catData = await getCategories();
      if (catData.success) {
        setCategories(catData.categories);
      }

      const data = await getEmailsByCategory(
        category, 
        currentTokens.accessToken, 
        currentTokens.refreshToken, 
        userEmail
      );
      if (data.success) {
        setEmails(data.emails);
      }
    } catch (error) {
      console.error("Error loading emails:", error);
    } finally {
      setLoading(false);
    }
  };

  const loadDashboardData = async () => {
    try {
      const data = await getDashboardStats(userEmail);
      if (data.success) {
        setDashboardData(data);
      }
    } catch (error) {
      console.error("Error loading dashboard data:", error);
      // Fallback to demo data
      setDashboardData({
        stats: {
          today_emails: 142,
          efficiency: "85%",
          avg_response: "1.2h",
          upcoming: 8
        },
        chart_data: [
          { time: '00:00', emails: 12, processed: 8 },
          { time: '04:00', emails: 8, processed: 5 },
          { time: '08:00', emails: 24, processed: 18 },
          { time: '12:00', emails: 45, processed: 35 },
          { time: '16:00', emails: 67, processed: 52 },
          { time: '20:00', emails: 34, processed: 28 },
          { time: '24:00', emails: 21, processed: 16 }
        ],
        category_distribution: [
          { name: 'Work', value: 45, color: '#a855f7' },
          { name: 'Personal', value: 25, color: '#22d3ee' },
          { name: 'Meetings', value: 15, color: '#f59e0b' },
          { name: 'Finance', value: 10, color: '#10b981' },
          { name: 'Other', value: 5, color: '#ef4444' }
        ]
      });
    }
  };

  const loadUserProfile = async () => {
    try {
      const profile = await getUserProfile(userEmail);
      if (profile) {
        setUserProfile(profile);
      }
    } catch (error) {
      console.error("Error loading user profile:", error);
    }
  };

  const loadNotifications = async () => {
    try {
      const notifs = await getNotifications(userEmail);
      setNotifications(notifs);
    } catch (error) {
      console.error("Error loading notifications:", error);
    }
  };

  const handleFetchNewEmails = async () => {
    const currentTokens = getTokens();
    if (!currentTokens.accessToken || currentTokens.accessToken === 'demo-access-token') {
      window.location.href = 'http://localhost:8000/auth/login';
      return;
    }
    setLoading(true);
    try {
      const response = await fetchEmails(currentTokens.accessToken, currentTokens.refreshToken, userEmail);
      if (response.success) {
        // Refresh emails
        await loadEmails(activeCategory);
        // Refresh dashboard data
        await loadDashboardData();
        // Refresh notifications
        await loadNotifications();
        alert("Emails fetched successfully!");
      }
    } catch (error) {
      console.error("Error fetching new emails:", error);
      alert("Error fetching emails");
    } finally {
      setLoading(false);
    }
  };

  // Quick action 1: Clear Unwanted Emails
  const handleClearUnwanted = async () => {
    const currentTokens = getTokens();
    if (!currentTokens.accessToken || currentTokens.accessToken === 'demo-access-token') {
      alert("Please sign in first!");
      return;
    }
    if (window.confirm("Delete all unwanted emails?")) {
      try {
        const result = await deleteUnwanted(currentTokens.accessToken, currentTokens.refreshToken, userEmail);
        if (result?.success) {
          alert(`Successfully deleted ${result.deleted_emails} unwanted emails!`);
          await loadEmails(activeCategory);
        } else {
          alert("Failed to delete unwanted emails.");
        }
      } catch (error) {
        console.error("Error clearing unwanted emails:", error);
        alert("Error clearing unwanted emails.");
      }
    }
  };

  // Quick action 2: View Deadlines
  const handleViewDeadlines = async () => {
    try {
      const data = await getDeadlines(userEmail);
      if (data?.success) {
        setDeadlines(data.deadlines);
      }
      setShowDeadlinesModal(true);
    } catch (error) {
      console.error("Error loading deadlines:", error);
    }
  };

  // Quick action 3: AI Summary
  const handleAISummary = async () => {
    setShowAISummaryModal(true);
    setIsLoadingSummary(true);
    try {
      const currentTokens = getTokens();
      const response = await getInboxSummary(
        currentTokens.accessToken,
        currentTokens.refreshToken,
        userEmail
      );
      if (response.success) {
        setInboxSummary(response.summary);
      }
    } catch (error) {
      console.error('Error getting inbox summary:', error);
      setInboxSummary('Could not load inbox summary.');
    } finally {
      setIsLoadingSummary(false);
    }
  };

  const handleDeleteEmail = async (e, gmailId) => {
    e.stopPropagation();
    const currentTokens = getTokens();
    if (window.confirm("Delete this email?")) {
      try {
        await deleteEmail(gmailId, currentTokens.accessToken, currentTokens.refreshToken);
        await loadEmails(activeCategory);
      } catch (error) {
        console.error("Delete failed:", error);
        alert("Failed to delete email.");
      }
    }
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    try {
      await saveUserProfile({
        user_email: userEmail,
        ...userProfile
      });
      alert('Profile saved successfully!');
      setShowProfileModal(false);
    } catch (error) {
      console.error("Error saving profile:", error);
      alert('Error saving profile');
    }
  };

  const handleMarkNotificationRead = async (id) => {
    try {
      await markNotificationRead(id);
      setNotifications(notifications.map(n => 
        n.id === id ? { ...n, read: true } : n
      ));
    } catch (error) {
      console.error("Error marking notification read:", error);
    }
  };

  const handleDeleteNotification = async (id) => {
    try {
      await deleteNotification(id);
      setNotifications(notifications.filter(n => n.id !== id));
    } catch (error) {
      console.error("Error deleting notification:", error);
    }
  };

  const unreadCount = notifications.filter(n => !n.read).length;

  const stats = dashboardData?.stats || {
    today_emails: 142,
    efficiency: "85%",
    avg_response: "1.2h",
    upcoming: 8
  };

  const chartData = dashboardData?.chart_data || [
    { time: '00:00', emails: 12, processed: 8 },
    { time: '04:00', emails: 8, processed: 5 },
    { time: '08:00', emails: 24, processed: 18 },
    { time: '12:00', emails: 45, processed: 35 },
    { time: '16:00', emails: 67, processed: 52 },
    { time: '20:00', emails: 34, processed: 28 },
    { time: '24:00', emails: 21, processed: 16 }
  ];

  const categoryDistribution = dashboardData?.category_distribution || [
    { name: 'Work', value: 45, color: '#a855f7' },
    { name: 'Personal', value: 25, color: '#22d3ee' },
    { name: 'Meetings', value: 15, color: '#f59e0b' },
    { name: 'Finance', value: 10, color: '#10b981' },
    { name: 'Other', value: 5, color: '#ef4444' }
  ];

  return (
    <div className="flex min-h-screen bg-background">
      {/* Ambient Background */}
      <div className="ambient-bg fixed inset-0 z-0 pointer-events-none">
        <div className="ambient-glow-1" />
        <div className="ambient-glow-2" />
        <div className="ambient-glow-3" />
      </div>

      {/* Sidebar */}
      <DashboardSidebar
        activeCategory={activeCategory}
        setActiveCategory={setActiveCategory}
        categories={categories}
        collapsed={sidebarCollapsed}
        setCollapsed={setSidebarCollapsed}
      />

      {/* Main Content */}
      <main className="flex-1 relative z-10 overflow-y-auto">
        {/* Header */}
        <header className="glass border-b border-white/10 sticky top-0 z-20">
          <div className="px-8 py-4 flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Button
                variant="secondary"
                onClick={onBack}
                className="gap-2"
                title="Logout"
              >
                <LogOut size={18} />
                <span className="hidden md:inline">Logout</span>
              </Button>
              <div>
                <h1 className="text-2xl font-display font-bold capitalize">
                  {activeCategory.replace('_', ' ')}
                </h1>
                <p className="text-text-secondary text-sm">
                  {emails.length} {emails.length === 1 ? 'email' : 'emails'}
                </p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <Button
                variant="secondary"
                onClick={handleFetchNewEmails}
                disabled={loading}
                className="gap-2"
              >
                <RefreshCw className={loading ? 'animate-spin' : ''} size={18} />
                <span className={sidebarCollapsed ? 'hidden md:inline' : ''}>
                  Fetch New Emails
                </span>
              </Button>
              
              {/* Notification Bell */}
              <div className="relative">
                <button 
                  className="relative p-2 rounded-xl hover:bg-white/10 transition-colors text-text-secondary hover:text-white"
                  onClick={() => setShowNotifications(!showNotifications)}
                >
                  <Bell size={20} />
                  {unreadCount > 0 && (
                    <span className="absolute top-1 right-1 w-5 h-5 bg-purple-500 rounded-full text-xs flex items-center justify-center animate-pulse">
                      {unreadCount}
                    </span>
                  )}
                </button>
                
                {/* Notifications Dropdown */}
                <AnimatePresence>
                  {showNotifications && (
                    <motion.div
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -10 }}
                      className="absolute right-0 top-12 w-80 glass rounded-2xl border border-white/10 p-4 shadow-xl z-50"
                    >
                      <div className="flex items-center justify-between mb-4">
                        <h3 className="font-display font-semibold">Notifications</h3>
                        <button 
                          onClick={() => setShowNotifications(false)}
                          className="text-text-secondary hover:text-white"
                        >
                          <X size={16} />
                        </button>
                      </div>
                      <div className="space-y-3 max-h-80 overflow-y-auto">
                        {notifications.map((notif) => (
                          <div 
                            key={notif.id} 
                            className={cn(
                              "p-3 rounded-xl border transition-all cursor-pointer",
                              notif.read ? "border-white/5 bg-white/5" : "border-purple-500/30 bg-purple-500/10"
                            )}
                            onClick={() => handleMarkNotificationRead(notif.id)}
                          >
                            <div className="flex items-start justify-between">
                              <div className="flex-1">
                                <div className={cn(
                                  "font-medium text-sm flex items-center gap-2",
                                  notif.type === "urgent" ? "text-red-400" : 
                                  notif.type === "warning" ? "text-yellow-400" : "text-white"
                                )}>
                                  {notif.title}
                                </div>
                                <p className="text-text-secondary text-xs mt-1">{notif.message}</p>
                                {notif.deadline_date && (
                                  <p className="text-purple-400 text-xs mt-1">
                                    Deadline: {new Date(notif.deadline_date).toLocaleDateString()}
                                  </p>
                                )}
                              </div>
                              <button 
                                onClick={(e) => {
                                  e.stopPropagation();
                                  handleDeleteNotification(notif.id);
                                }}
                                className="text-text-secondary hover:text-red-400 ml-2"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          </div>
                        ))}
                        {notifications.length === 0 && (
                          <p className="text-text-secondary text-center py-4">No notifications</p>
                        )}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
              
              {/* Profile Button */}
              <button
                onClick={() => setShowProfileModal(true)}
                className="flex items-center gap-2 p-2 rounded-xl hover:bg-white/10 transition-colors text-text-secondary hover:text-white"
              >
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-purple-500 to-cyan-500 flex items-center justify-center">
                  <User size={16} />
                </div>
                <span className="hidden md:inline text-sm">Profile</span>
              </button>
            </div>
          </div>
        </header>

        {/* Dashboard Grid */}
        <div className="p-8">
          {/* Welcome Section */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <GlassCard hoverEffect={true} className="overflow-hidden">
              <div className="flex flex-col md:flex-row items-center justify-between gap-6 p-6">
                <div className="flex items-center gap-6">
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
                    className="w-20 h-20 rounded-2xl bg-gradient-to-br from-purple-500/30 to-cyan-500/30 flex items-center justify-center border border-white/10"
                  >
                    <Brain className="w-10 h-10 text-cyan-300" />
                  </motion.div>
                  <div>
                    <h2 className="text-2xl font-display font-bold mb-1">
                      Welcome back! <span className="gradient-text">AI is working</span>
                    </h2>
                    <p className="text-text-secondary">
                      Your inbox is being optimized in real-time
                    </p>
                  </div>
                </div>
                <div className="flex gap-4">
                  <div className="text-center">
                    <div className="text-3xl font-display font-bold gradient-text">99.2%</div>
                    <div className="text-text-secondary text-sm">Accuracy</div>
                  </div>
                  <div className="w-px bg-white/10" />
                  <div className="text-center">
                    <div className="text-3xl font-display font-bold gradient-text">2.3x</div>
                    <div className="text-text-secondary text-sm">Productivity</div>
                  </div>
                </div>
              </div>
            </GlassCard>
          </motion.div>

          {/* Stats Row */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            {[
              { icon: Inbox, label: "Today's Emails", value: stats.today_emails, trend: "+12%", color: "text-cyan-300", bgColor: "bg-cyan-500/10" },
              { icon: TrendingUp, label: "Efficiency", value: stats.efficiency, trend: "+5%", color: "text-purple-400", bgColor: "bg-purple-500/10" },
              { icon: Clock, label: "Avg. Response", value: stats.avg_response, trend: "-20%", color: "text-blue-300", bgColor: "bg-blue-500/10" },
              { icon: CalendarIcon, label: "Upcoming", value: stats.upcoming, trend: "deadlines", color: "text-yellow-300", bgColor: "bg-yellow-500/10" },
            ].map((stat, i) => {
              const Icon = stat.icon;
              return (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.1 }}
                  whileHover={{ y: -4 }}
                >
                  <GlassCard hoverEffect={true}>
                    <div className="flex items-start justify-between mb-4">
                      <div className={cn("p-3 rounded-xl", stat.bgColor, stat.color)}>
                        <Icon size={24} />
                      </div>
                      <span className="text-green-400 text-sm font-medium">{stat.trend}</span>
                    </div>
                    <motion.div
                      key={stat.value}
                      initial={{ scale: 0.9 }}
                      animate={{ scale: 1 }}
                      className="text-3xl font-display font-bold mb-1"
                    >
                      {stat.value}
                    </motion.div>
                    <div className="text-text-secondary text-sm">{stat.label}</div>
                  </GlassCard>
                </motion.div>
              );
            })}
          </div>

          {/* Content Grid */}
          <div className="grid lg:grid-cols-3 gap-8">
            {/* Left Column - Email List */}
            <div className="lg:col-span-2 space-y-6">
              {/* Email List */}
              <EmailList
                emails={emails}
                tokens={getTokens()}
                refresh={() => loadEmails(activeCategory)}
                onDelete={handleDeleteEmail}
              />

              {/* Activity Chart */}
              <GlassCard>
                <div className="flex items-center justify-between mb-6">
                  <h3 className="font-display font-semibold flex items-center gap-2">
                    <Activity size={18} className="text-cyan-400" />
                    Email Activity
                  </h3>
                  <div className="flex gap-2">
                    <Button variant="ghost" size="sm" className="text-sm">Day</Button>
                    <Button variant="ghost" size="sm" className="text-sm">Week</Button>
                  </div>
                </div>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <defs>
                        <linearGradient id="colorEmails" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#a855f7" stopOpacity={0.3} />
                          <stop offset="95%" stopColor="#a855f7" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="colorProcessed" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.3} />
                          <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis 
                        dataKey="time" 
                        stroke="rgba(255,255,255,0.3)" 
                        fontSize={12}
                        tickLine={false}
                        axisLine={false}
                      />
                      <YAxis 
                        stroke="rgba(255,255,255,0.3)" 
                        fontSize={12}
                        tickLine={false}
                        axisLine={false}
                      />
                      <Tooltip
                        contentStyle={{ 
                          background: 'rgba(20,20,30,0.95)',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '12px'
                        }}
                      />
                      <Area 
                        type="monotone" 
                        dataKey="emails" 
                        stroke="#a855f7" 
                        strokeWidth={3}
                        fill="url(#colorEmails)"
                      />
                      <Area 
                        type="monotone" 
                        dataKey="processed" 
                        stroke="#22d3ee" 
                        strokeWidth={3}
                        fill="url(#colorProcessed)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </GlassCard>
            </div>

            {/* Right Column - Widgets */}
            <div className="space-y-6">
              {/* Category Distribution */}
              <GlassCard>
                <h3 className="font-display font-semibold mb-4 flex items-center gap-2">
                  <BarChart3 size={18} className="text-purple-400" />
                  Categories
                </h3>
                <div className="h-48 mb-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={categoryDistribution}
                        cx="50%"
                        cy="50%"
                        innerRadius={50}
                        outerRadius={70}
                        paddingAngle={5}
                        dataKey="value"
                      >
                        {categoryDistribution.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{ 
                          background: 'rgba(20,20,30,0.95)',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '12px'
                        }}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="space-y-2">
                  {categoryDistribution.map((cat, i) => (
                    <div key={i} className="flex items-center justify-between text-sm">
                      <div className="flex items-center gap-2">
                        <div className="w-3 h-3 rounded-full" style={{ backgroundColor: cat.color }} />
                        <span className="text-text-secondary">{cat.name}</span>
                      </div>
                      <span className="text-white font-medium">{cat.value}%</span>
                    </div>
                  ))}
                </div>
              </GlassCard>

              {/* Quick Actions */}
              <GlassCard>
                <h3 className="font-display font-semibold mb-4 flex items-center gap-2">
                  <Zap size={18} className="text-yellow-400" />
                  Quick Actions
                </h3>
                <div className="space-y-3">
                  <Button
                    variant="secondary"
                    className="w-full justify-start"
                    onClick={handleClearUnwanted}
                  >
                    <ShieldAlert size={18} className="mr-2" />
                    Clear Unwanted
                  </Button>
                  <Button variant="ghost" className="w-full justify-start" onClick={handleViewDeadlines}>
                    <CalendarIcon size={18} className="mr-2" />
                    View Deadlines
                  </Button>
                  <Button variant="ghost" className="w-full justify-start" onClick={handleAISummary}>
                    <Sparkles size={18} className="mr-2" />
                    AI Summary
                  </Button>
                </div>
              </GlassCard>

              {/* Recent Activity */}
              <GlassCard>
                <h3 className="font-display font-semibold mb-4 flex items-center gap-2">
                  <Activity size={18} className="text-green-400" />
                  Recent Activity
                </h3>
                <div className="space-y-4">
                  {[
                    { action: "Classified 12 emails", time: "2 min ago", icon: Brain, color: "text-purple-400" },
                    { action: "Cleared unwanted items", time: "15 min ago", icon: ShieldAlert, color: "text-cyan-400" },
                    { action: "Detected 3 meetings", time: "1 hour ago", icon: CalendarIcon, color: "text-yellow-400" },
                    { action: "Synced with Gmail", time: "2 hours ago", icon: RefreshCw, color: "text-green-400" }
                  ].map((activity, i) => {
                    const Icon = activity.icon;
                    return (
                      <motion.div
                        key={i}
                        initial={{ opacity: 0, x: 20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: 0.5 + i * 0.1 }}
                        className="flex items-start gap-3"
                      >
                        <div className={cn("p-2 rounded-lg bg-white/5 mt-0.5", activity.color)}>
                          <Icon size={14} />
                        </div>
                        <div className="flex-1">
                          <p className="text-sm">{activity.action}</p>
                          <p className="text-text-secondary text-xs mt-0.5">{activity.time}</p>
                        </div>
                      </motion.div>
                    );
                  })}
                </div>
              </GlassCard>

              {/* AI Status */}
              <GlassCard className="border-cyan-400/20">
                <div className="flex items-center gap-3 mb-3">
                  <div className="relative">
                    <Cpu className="w-5 h-5 text-cyan-400" />
                    <span className="absolute -top-0.5 -right-0.5 w-2 h-2 bg-green-400 rounded-full animate-pulse" />
                  </div>
                  <div>
                    <h3 className="font-display font-semibold text-sm">AI Engine Active</h3>
                    <p className="text-text-secondary text-xs">Processing in real-time</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <div className="flex-1 h-1.5 bg-white/10 rounded-full overflow-hidden">
                    <motion.div
                      className="h-full bg-gradient-to-r from-purple-500 to-cyan-400"
                      initial={{ width: '0%' }}
                      animate={{ width: '85%' }}
                      transition={{ duration: 1.5 }}
                    />
                  </div>
                  <span className="text-cyan-400 text-xs font-medium">85%</span>
                </div>
              </GlassCard>
            </div>
          </div>
        </div>
      </main>

      {/* Profile Modal */}
      <AnimatePresence>
        {showProfileModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
            onClick={() => setShowProfileModal(false)}
          >
            <motion.div
              initial={{ scale: 0.9, y: 20 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.9, y: 20 }}
              className="glass rounded-3xl border border-white/10 p-6 max-w-md w-full max-h-[90vh] overflow-y-auto"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-display font-bold">User Profile</h2>
                <button 
                  onClick={() => setShowProfileModal(false)}
                  className="text-text-secondary hover:text-white"
                >
                  <X size={24} />
                </button>
              </div>
              
              <form onSubmit={handleSaveProfile} className="space-y-4">
                <div>
                  <label className="block text-sm text-text-secondary mb-1">Full Name</label>
                  <input
                    type="text"
                    value={userProfile.full_name || ''}
                    onChange={(e) => setUserProfile({ ...userProfile, full_name: e.target.value })}
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:outline-none focus:border-purple-500"
                    placeholder="John Doe"
                  />
                </div>
                
                <div>
                  <label className="block text-sm text-text-secondary mb-1">Email</label>
                  <input
                    type="email"
                    value={userEmail}
                    disabled
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white opacity-50 cursor-not-allowed"
                  />
                </div>
                
                <div>
                  <label className="block text-sm text-text-secondary mb-1">Phone</label>
                  <input
                    type="tel"
                    value={userProfile.phone || ''}
                    onChange={(e) => setUserProfile({ ...userProfile, phone: e.target.value })}
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:outline-none focus:border-purple-500"
                    placeholder="+1 234 567 8900"
                  />
                </div>
                
                <div>
                  <label className="block text-sm text-text-secondary mb-1">Date of Birth</label>
                  <input
                    type="date"
                    value={userProfile.date_of_birth || ''}
                    onChange={(e) => setUserProfile({ ...userProfile, date_of_birth: e.target.value })}
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:outline-none focus:border-purple-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm text-text-secondary mb-1">Occupation</label>
                  <input
                    type="text"
                    value={userProfile.occupation || ''}
                    onChange={(e) => setUserProfile({ ...userProfile, occupation: e.target.value })}
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:outline-none focus:border-purple-500"
                    placeholder="Software Engineer"
                  />
                </div>
                
                <div>
                  <label className="block text-sm text-text-secondary mb-1">Company</label>
                  <input
                    type="text"
                    value={userProfile.company || ''}
                    onChange={(e) => setUserProfile({ ...userProfile, company: e.target.value })}
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:outline-none focus:border-purple-500"
                    placeholder="FlowMind AI"
                  />
                </div>
                
                <div>
                  <label className="block text-sm text-text-secondary mb-1">Address</label>
                  <textarea
                    value={userProfile.address || ''}
                    onChange={(e) => setUserProfile({ ...userProfile, address: e.target.value })}
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:outline-none focus:border-purple-500 resize-none"
                    rows={3}
                    placeholder="123 Main St, City, Country"
                  />
                </div>
                
                <div className="flex gap-3 pt-4">
                  <Button
                    type="button"
                    variant="secondary"
                    className="flex-1"
                    onClick={() => setShowProfileModal(false)}
                  >
                    Cancel
                  </Button>
                  <Button type="submit" className="flex-1">
                    Save Profile
                  </Button>
                </div>
              </form>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Deadlines Modal */}
      <AnimatePresence>
        {showDeadlinesModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
            onClick={() => setShowDeadlinesModal(false)}
          >
            <motion.div
              initial={{ scale: 0.9, y: 20 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.9, y: 20 }}
              className="glass rounded-3xl border border-white/10 p-8 max-w-md w-full max-h-[90vh] overflow-y-auto"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-display font-bold flex items-center gap-2">
                  <CalendarIcon size={24} className="text-purple-400" />
                  Upcoming Deadlines
                </h2>
                <button 
                  onClick={() => setShowDeadlinesModal(false)}
                  className="text-text-secondary hover:text-white"
                >
                  <X size={24} />
                </button>
              </div>

              {deadlines.length === 0 ? (
                <div className="text-center py-8 text-text-secondary">
                  No deadlines found! You're all caught up!
                </div>
              ) : (
                <div className="space-y-4">
                  {deadlines.map((deadline, i) => (
                    <div 
                      key={i} 
                      className={cn(
                        "p-4 rounded-xl border transition-all",
                        deadline.type === "urgent" ? "border-red-400/30 bg-red-400/10" : 
                        deadline.type === "warning" ? "border-yellow-400/30 bg-yellow-400/10" :
                        "border-white/10 bg-white/5"
                      )}
                    >
                      <div className="font-semibold text-white mb-1">{deadline.title}</div>
                      <div className="text-text-secondary text-sm mb-2">{deadline.message}</div>
                      {deadline.deadline_date && (
                        <div className="text-purple-400 text-sm flex items-center gap-1">
                          <CalendarIcon size={14} />
                          Due: {new Date(deadline.deadline_date).toLocaleDateString()}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* AI Summary Modal */}
      <AnimatePresence>
        {showAISummaryModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
            onClick={() => setShowAISummaryModal(false)}
          >
            <motion.div
              initial={{ scale: 0.9, y: 20 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.9, y: 20 }}
              className="glass rounded-3xl border border-white/10 p-8 max-w-lg w-full max-h-[90vh] overflow-y-auto"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-display font-bold flex items-center gap-2">
                  <Sparkles size={24} className="text-cyan-400" />
                  AI Summary
                </h2>
                <button 
                  onClick={() => setShowAISummaryModal(false)}
                  className="text-text-secondary hover:text-white"
                >
                  <X size={24} />
                </button>
              </div>

              <div className="space-y-4 text-text-secondary">
                {isLoadingSummary ? (
                  <div className="flex items-center justify-center py-8">
                    <RefreshCw className="animate-spin text-cyan-400" size={32} />
                  </div>
                ) : (
                  <div className="whitespace-pre-line">{inboxSummary}</div>
                )}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default Dashboard;
