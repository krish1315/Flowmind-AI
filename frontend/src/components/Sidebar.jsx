import React from 'react';
import { Inbox, Trash2, AlertCircle, RefreshCcw, ShieldAlert, Zap, Folder, FileText, Landmark, Users, ClipboardList, Presentation, Search, MailWarning } from 'lucide-react';

const Sidebar = ({ activeCategory, setCategory, categories, view, setView, onFetchNew, onDeleteUnwanted }) => {
  
  const getIcon = (id) => {
    switch (id) {
      case 'important': return <Inbox size={20} />;
      case 'unwanted': return <Trash2 size={20} />;
      case 'unknown': return <AlertCircle size={20} />;
      case 'assignment': return <ClipboardList size={20} />;
      case 'finance': return <Landmark size={20} />;
      case 'invoice': return <FileText size={20} />;
      case 'meeting': return <Users size={20} />;
      case 'ppt': return <Presentation size={20} />;
      case 'research': return <Search size={20} />;
      case 'urgent_form': return <MailWarning size={20} />;
      default: return <Folder size={20} />;
    }
  };

  return (
    <div className="sidebar">
      <h1>FlowMind AI</h1>
      
      <nav className="sidebar-nav">
        <div 
          className={`nav-item ${view === 'automations' ? 'active' : ''}`}
          onClick={() => setView('automations')}
        >
          <Zap size={20} />
          <span>Automations</span>
        </div>

        <div className="nav-divider">Folders</div>

        {categories.filter(c => ['unwanted', 'unknown'].includes(c)).map((catId) => (
          <div
            key={catId}
            className={`nav-item ${view === 'emails' && activeCategory === catId ? 'active' : ''}`}
            onClick={() => {
              setView('emails');
              setCategory(catId);
            }}
          >
            {getIcon(catId)}
            <span style={{ textTransform: 'capitalize' }}>{catId.replace('_', ' ')}</span>
          </div>
        ))}

        <div className="nav-divider">Categories</div>

        {categories.filter(c => !['important', 'unwanted', 'unknown'].includes(c)).map((catId) => (
          <div
            key={catId}
            className={`nav-item ${view === 'emails' && activeCategory === catId ? 'active' : ''}`}
            onClick={() => {
              setView('emails');
              setCategory(catId);
            }}
          >
            {getIcon(catId)}
            <span style={{ textTransform: 'capitalize' }}>{catId.replace('_', ' ')}</span>
          </div>
        ))}
      </nav>

      <div className="sidebar-actions">
        <button className="action-btn fetch-btn" onClick={onFetchNew}>
          <RefreshCcw size={16} style={{ marginRight: '8px' }} />
          Fetch Emails
        </button>
        <button className="action-btn delete-btn" onClick={onDeleteUnwanted}>
          <ShieldAlert size={16} style={{ marginRight: '8px' }} />
          Clear Unwanted
        </button>
      </div>
    </div>
  );
};

export default Sidebar;
