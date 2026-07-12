import React, { useState, useEffect } from 'react';
import LandingPage from './pages/LandingPage';
import Dashboard from './pages/Dashboard';
import './index.css';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [userEmail, setUserEmail] = useState(null);

  useEffect(() => {
    // Check if tokens exist in localStorage
    const accessToken = localStorage.getItem('accessToken');
    const refreshToken = localStorage.getItem('refreshToken');
    const storedEmail = localStorage.getItem('userEmail');
    
    // Check URL params for new tokens (after login redirect)
    const urlParams = new URLSearchParams(window.location.search);
    const access = urlParams.get('access_token');
    const refresh = urlParams.get('refresh_token');
    const email = urlParams.get('user_email');
    const isDemo = urlParams.get('demo') === 'true';

    if (isDemo) {
      // Demo mode - set up dummy tokens
      localStorage.setItem('accessToken', 'demo-access-token');
      localStorage.setItem('refreshToken', 'demo-refresh-token');
      localStorage.setItem('userEmail', 'demo@flowmind.ai');
      setUserEmail('demo@flowmind.ai');
      window.history.replaceState({}, document.title, window.location.pathname);
      setIsAuthenticated(true);
    } else if (access) {
      localStorage.setItem('accessToken', access);
      localStorage.setItem('refreshToken', refresh || '');
      if (email) {
        localStorage.setItem('userEmail', email);
        setUserEmail(email);
      }
      window.history.replaceState({}, document.title, window.location.pathname);
      setIsAuthenticated(true);
    } else if (accessToken) {
      setUserEmail(storedEmail);
      setIsAuthenticated(true);
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('refreshToken');
    localStorage.removeItem('userEmail');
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
