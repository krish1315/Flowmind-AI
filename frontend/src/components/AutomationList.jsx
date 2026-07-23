import React from 'react';
import { CheckCircle, Info } from 'lucide-react';

const AutomationList = ({ recommendations, onApprove }) => {
  if (recommendations.length === 0) {
    return (
      <div className="automation-list">
        <div className="no-data">No automation suggestions yet. Keep using the platform to detect patterns!</div>
      </div>
    );
  }

  return (
    <div className="automation-list">
      {recommendations.map((rec) => (
        <div key={rec.id} className={`automation-card ${rec.approved ? 'approved' : ''}`}>
          <div className="automation-info">
            <div className="automation-header">
              <span className="workflow-badge">{rec.workflow_type.replace(/_/g, ' ')}</span>
              <span className="confidence">Score: {rec.confidence_score}%</span>
            </div>
            <p className="suggestion-text">{rec.suggestion}</p>
            <div className="sender-info">
              <Info size={14} />
              <span>Target: {rec.sender}</span>
            </div>
          </div>
          <div className="automation-actions">
            {!rec.approved ? (
              <button 
                className="approve-btn" 
                onClick={() => onApprove(rec.id)}
              >
                <CheckCircle size={18} />
                Approve
              </button>
            ) : (
              <span className="status-approved">Active</span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
};

export default AutomationList;
