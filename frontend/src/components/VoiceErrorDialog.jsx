import React, { useState } from 'react';
import './VoiceErrorDialog.css';

const VoiceErrorDialog = ({
  isOpen,
  errorInfo,
  onClose,
  onAction,
  onDismiss
}) => {
  const [showDetails, setShowDetails] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);

  if (!isOpen || !errorInfo) return null;

  const getSeverityIcon = (severity) => {
    switch (severity) {
      case 'high': return '🚨';
      case 'medium': return '⚠️';
      case 'low': return 'ℹ️';
      default: return '⚠️';
    }
  };

  const getSeverityClass = (severity) => {
    switch (severity) {
      case 'high': return 'voice-error-dialog--high';
      case 'medium': return 'voice-error-dialog--medium';
      case 'low': return 'voice-error-dialog--low';
      default: return 'voice-error-dialog--medium';
    }
  };

  const handleAction = (action) => {
    if (onAction) {
      onAction(action);
    }
    onClose();
  };

  return (
    <div className="voice-error-dialog-overlay">
      <div className={`voice-error-dialog ${getSeverityClass(errorInfo.severity)}`}>
        {/* Header */}
        <div className="voice-error-dialog__header">
          <div className="voice-error-dialog__icon">
            {getSeverityIcon(errorInfo.severity)}
          </div>
          <h3 className="voice-error-dialog__title">
            Voice Feature Issue
          </h3>
          <button 
            className="voice-error-dialog__close"
            onClick={onClose}
            aria-label="Close dialog"
          >
            ✕
          </button>
        </div>

        {/* Message */}
        <div className="voice-error-dialog__content">
          <p className="voice-error-dialog__message">
            {errorInfo.message}
          </p>

          {/* Recovery Count Warning */}
          {errorInfo.recoveryCount > 1 && (
            <div className="voice-error-dialog__warning">
              <span className="voice-error-dialog__warning-icon">🔄</span>
              This issue has occurred {errorInfo.recoveryCount} times. 
              Consider switching to text mode for a better experience.
            </div>
          )}

          {/* Auto-fallback Notice */}
          {errorInfo.autoFallback && (
            <div className="voice-error-dialog__auto-fallback">
              <span className="voice-error-dialog__auto-fallback-icon">🔄</span>
              Automatically switching to {errorInfo.fallbackMode} mode...
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="voice-error-dialog__actions">
          {errorInfo.actions?.map((action, index) => (
            <button
              key={index}
              className={`voice-error-dialog__action ${
                index === 0 ? 'voice-error-dialog__action--primary' : ''
              }`}
              onClick={() => handleAction(action.action)}
            >
              {action.label}
            </button>
          ))}
        </div>

        {/* Expandable Details */}
        <div className="voice-error-dialog__expandable">
          <button
            className="voice-error-dialog__expand-btn"
            onClick={() => setShowDetails(!showDetails)}
          >
            {showDetails ? '▼' : '▶'} Technical Details
          </button>
          
          {showDetails && (
            <div className="voice-error-dialog__details">
              <div className="voice-error-dialog__detail-item">
                <strong>Error Type:</strong> {errorInfo.errorInfo?.type}
              </div>
              <div className="voice-error-dialog__detail-item">
                <strong>Time:</strong> {new Date(errorInfo.errorInfo?.timestamp).toLocaleString()}
              </div>
              {errorInfo.errorInfo?.context && Object.keys(errorInfo.errorInfo.context).length > 0 && (
                <div className="voice-error-dialog__detail-item">
                  <strong>Context:</strong>
                  <pre className="voice-error-dialog__context">
                    {JSON.stringify(errorInfo.errorInfo.context, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Help Suggestions */}
        {errorInfo.suggestions && (
          <div className="voice-error-dialog__expandable">
            <button
              className="voice-error-dialog__expand-btn"
              onClick={() => setShowSuggestions(!showSuggestions)}
            >
              {showSuggestions ? '▼' : '▶'} Troubleshooting Tips
            </button>
            
            {showSuggestions && (
              <div className="voice-error-dialog__suggestions">
                <ul className="voice-error-dialog__suggestions-list">
                  {errorInfo.suggestions.map((suggestion, index) => (
                    <li key={index} className="voice-error-dialog__suggestion">
                      {suggestion}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Don't show again option for low severity */}
        {errorInfo.severity === 'low' && (
          <div className="voice-error-dialog__footer">
            <label className="voice-error-dialog__checkbox">
              <input 
                type="checkbox" 
                onChange={(e) => {
                  if (e.target.checked && onDismiss) {
                    onDismiss(errorInfo.errorInfo?.type);
                  }
                }}
              />
              Don't show this type of error again
            </label>
          </div>
        )}
      </div>
    </div>
  );
};

export default VoiceErrorDialog;