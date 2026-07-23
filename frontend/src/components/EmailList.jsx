import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Trash, 
  FileText, 
  ChevronDown, 
  ChevronUp, 
  ExternalLink, 
  Calendar,
  Mail,
  Clock,
  Paperclip,
  Sparkles
} from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
import GlassCard from './GlassCard';
import Button from './Button';
import { generateEmailSummary } from '../services/api';

function cn(...inputs) {
  return twMerge(clsx(inputs));
}

const EmailList = ({ emails, tokens, refresh, onDelete }) => {
  const [expandedId, setExpandedId] = useState(null);
  const [emailSummaries, setEmailSummaries] = useState({}); // Stores fetched summaries by email id
  const [loadingSummary, setLoadingSummary] = useState(null);

  const toggleExpand = (id) => {
    setExpandedId(expandedId === id ? null : id);
  };

  const handleGenerateSummary = async (emailId, messageId) => {
    if (emailSummaries[emailId]) return; // Already have summary

    setLoadingSummary(emailId);
    try {
      const data = await generateEmailSummary(
        messageId,
        tokens?.accessToken,
        tokens?.refreshToken
      );
      if (data?.success) {
        setEmailSummaries(prev => ({
          ...prev,
          [emailId]: data.summary
        }));
      } else {
        alert('Failed to generate summary');
      }
    } catch (error) {
      console.error('Error generating summary:', error);
    } finally {
      setLoadingSummary(null);
    }
  };

  if (emails.length === 0) {
    return (
      <GlassCard className="text-center py-16">
        <Mail className="w-16 h-16 mx-auto mb-4 text-text-tertiary" />
        <h3 className="text-xl font-display font-semibold mb-2">No emails found</h3>
        <p className="text-text-secondary">This category is currently empty</p>
      </GlassCard>
    );
  }

  return (
    <div className="space-y-4">
      <AnimatePresence>
        {emails.map((email, index) => {
          const isExpanded = expandedId === email.id;
          const entities = typeof email.entities === 'string' 
            ? JSON.parse(email.entities) 
            : email.entities;
          const hasSummary = !!emailSummaries[email.id];
          const isLoadingSummary = loadingSummary === email.id;

          let attachments = [];
          try {
            if (email.attachment_details) {
              if (typeof email.attachment_details === 'string') {
                attachments = JSON.parse(email.attachment_details);
              } else {
                attachments = email.attachment_details;
              }
            }
          } catch (e) {
            console.error("Error parsing attachments:", e);
          }

          const getAttachmentUrl = (attId, filename) => {
            if (email.drive_links && Array.isArray(email.drive_links)) {
              const driveFile = email.drive_links.find(d => d.filename === filename);
              if (driveFile && driveFile.link) {
                return driveFile.link;
              }
            }
            return `http://localhost:8000/gmail/attachment/${email.gmail_message_id}/${attId}?access_token=${tokens?.accessToken || ''}&refresh_token=${tokens?.refreshToken || ''}`;
          };

          return (
            <motion.div
              key={email.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.05 }}
              layout
            >
              <GlassCard className="p-0 overflow-hidden">
                <div
                  className="p-6 cursor-pointer"
                  onClick={() => toggleExpand(email.id)}
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex items-center gap-3 flex-1 min-w-0">
                      <span className="text-white font-medium truncate">
                        {email.sender}
                      </span>
                      <span className="text-text-tertiary text-sm flex items-center gap-1 shrink-0">
                        <Clock size={14} />
                        {new Date(email.date).toLocaleDateString()}
                      </span>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onDelete && onDelete(e, email.gmail_message_id);
                      }}
                      className="ml-4 p-2 rounded-lg hover:bg-red-500/20 text-text-secondary hover:text-red-400 transition-colors shrink-0"
                    >
                      <Trash size={18} />
                    </button>
                  </div>

                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-lg font-semibold truncate flex-1">
                      {email.subject}
                    </h3>
                    <button className="ml-4 p-1 text-text-secondary hover:text-white shrink-0">
                      {isExpanded ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
                    </button>
                  </div>

                  <p className="text-text-secondary line-clamp-2">
                    {email.snippet || email.summary}
                  </p>

                  {/* Labels */}
                  <div className="flex items-center gap-2 mt-3 flex-wrap">
                    <span className={cn(
                        'px-3 py-1 rounded-full text-xs font-medium',
                        email.category === 'urgent_form' ? 'bg-cyan-500/20 text-cyan-300' :
                        email.category === 'unwanted' ? 'bg-red-500/20 text-red-300' :
                        email.category === 'assignment' ? 'bg-yellow-500/20 text-yellow-300' :
                        email.category === 'social_logins' ? 'bg-pink-500/20 text-pink-300' :
                        'bg-purple-500/20 text-purple-300'
                    )}>
                      {email.category?.replace('_', ' ')}
                    </span>
                    {email.normalized_deadline && (
                      <span className="flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium bg-yellow-500/20 text-yellow-300">
                        <Calendar size={12} />
                        {new Date(email.normalized_deadline).toLocaleDateString()}
                      </span>
                    )}
                    {attachments?.length > 0 && (
                      <span className="flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium bg-white/10 text-text-secondary">
                        <Paperclip size={12} />
                        {attachments.length}
                      </span>
                    )}
                  </div>
                </div>

                {/* Expanded Content */}
                <AnimatePresence>
                  {isExpanded && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      className="border-t border-white/10"
                    >
                      <div className="p-6 pt-0">
                        {/* Summary Button */}
                        {!hasSummary && (
                          <div className="mt-6 mb-6">
                            <Button
                              variant="secondary"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleGenerateSummary(email.id, email.gmail_message_id);
                              }}
                              className="gap-2"
                              disabled={isLoadingSummary}
                            >
                              <Sparkles size={18} />
                              {isLoadingSummary ? 'Generating Summary...' : 'Generate Summary'}
                            </Button>
                          </div>
                        )}

                        {/* Summary */}
                        {(hasSummary || email.snippet || email.summary) && (
                          <div className="mb-6">
                            <h4 className="text-sm font-medium text-text-secondary mb-2 flex items-center gap-2">
                              <FileText size={16} />
                              Summary
                            </h4>
                            <p className="text-white/90 leading-relaxed whitespace-pre-line">
                              {emailSummaries[email.id] || email.snippet || email.summary}
                            </p>
                          </div>
                        )}

                        {/* Attachments */}
                        {attachments?.length > 0 && (
                          <div className="mb-6">
                            <h4 className="text-sm font-medium text-text-secondary mb-3 flex items-center gap-2">
                              <Paperclip size={16} />
                              Attachments
                            </h4>
                            <div className="space-y-2">
                              {attachments.map((att, idx) => (
                                <a
                                  key={idx}
                                  href={getAttachmentUrl(att.attachment_id, att.filename)}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="flex items-center gap-3 p-3 rounded-xl bg-white/5 hover:bg-white/10 transition-colors group"
                                >
                                  <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-purple-500/20 to-cyan-500/20 flex items-center justify-center">
                                    <FileText size={20} className="text-cyan-300" />
                                  </div>
                                  <div className="flex-1 min-w-0">
                                    <p className="text-sm font-medium truncate">{att.filename}</p>
                                    <p className="text-xs text-text-tertiary">{att.mime_type}</p>
                                  </div>
                                  <ExternalLink size={16} className="text-text-tertiary group-hover:text-white transition-colors shrink-0" />
                                </a>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Links */}
                        {entities?.links?.length > 0 && (
                          <div>
                            <h4 className="text-sm font-medium text-text-secondary mb-3">Links Detected</h4>
                            <div className="space-y-2">
                              {entities.links.map((link, idx) => (
                                <a
                                  key={idx}
                                  href={link}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="flex items-center gap-2 text-cyan-300 hover:text-cyan-200 text-sm transition-colors"
                                >
                                  <ExternalLink size={14} />
                                  <span className="truncate">{link}</span>
                                </a>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </GlassCard>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
};

export default EmailList;
