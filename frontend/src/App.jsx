import React, { useState, useEffect } from 'react';
import LandingPage from './pages/LandingPage';
import Dashboard from './pages/Dashboard';
import './index.css';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [userEmail, setUserEmail] = useState(null);

  useEffect(() => {
    try {
      console.log("=== App.jsx useEffect ===");
      // Check URL params for new tokens (after login redirect)
      const urlParams = new URLSearchParams(window.location.search);
      console.log("URL params:", Object.fromEntries(urlParams.entries()));
      const access = urlParams.get('access_token');
      const refresh = urlParams.get('refresh_token');
      const email = urlParams.get('user_email');
      const isDemo = urlParams.get('demo') === 'true';

      console.log("access:", access ? "present (" + access.length + " chars)" : "null");
      console.log("refresh:", refresh ? "present (" + refresh.length + " chars)" : "null");
      console.log("email:", email);
      console.log("isDemo:", isDemo);

      if (access) {
        // Real Google login - set tokens
        console.log("Using real Google login");
        localStorage.setItem('accessToken', access);
        localStorage.setItem('refreshToken', refresh || '');
        if (email) {
          localStorage.setItem('userEmail', email);
          setUserEmail(email);
        }
        try {
          window.history.replaceState({}, document.title, window.location.pathname);
        } catch (historyErr) {
          console.warn("Could not update history:", historyErr);
        }
        setIsAuthenticated(true);
        console.log("setIsAuthenticated(true) applied");
      } else if (isDemo) {
        // Demo mode - set up dummy tokens
        console.log("Using demo mode");
        localStorage.setItem('accessToken', 'demo-access-token');
        localStorage.setItem('refreshToken', 'demo-refresh-token');
        localStorage.setItem('userEmail', 'demo@flowmind.ai');
        setUserEmail('demo@flowmind.ai');
        try {
          window.history.replaceState({}, document.title, window.location.pathname);
        } catch (historyErr) {
          console.warn("Could not update history:", historyErr);
        }
        setIsAuthenticated(true);
        console.log("setIsAuthenticated(true) applied (demo)");
      } else {
        // Check localStorage for existing tokens
        const storedAccessToken = localStorage.getItem('accessToken');
        const storedEmail = localStorage.getItem('userEmail');
        console.log("storedAccessToken:", storedAccessToken ? "present (" + storedAccessToken.length + " chars)" : "null");
        console.log("storedEmail:", storedEmail);
        if (storedAccessToken) {
          if (storedEmail) setUserEmail(storedEmail);
          setIsAuthenticated(true);
          console.log("setIsAuthenticated(true) applied from localStorage");
        } else {
          console.log("No auth found - showing LandingPage");
        }
      }
    } catch (err) {
      console.error("APP AUTH USEEFFECT ERROR:", err);
      console.error(err.stack || err);
    }
  }, []);

  const handleLogout = () => {
    localStorage.clear(); // Clear all localStorage to avoid old demo data
    setIsAuthenticated(false);
    setUserEmail(null);
  };

  if (isAuthenticated) {
    return <Dashboard onBack={handleLogout} userEmail={userEmail || 'demo@flowmind.ai'} />;
  }

  return (
    <div className="min-h-screen">
      <LandingPage />
    </div>
  );
}

export default App;
