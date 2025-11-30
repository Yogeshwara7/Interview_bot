import React from 'react';
import './SystemDownNotice.css';

const SystemDownNotice = ({ 
  isVisible, 
  onClose,
  message = "Voice system is currently down. Please try again later."
}) => {
  if (!isVisible) return null;

  return (
    <div className="system-down-notice">
      <div className="system-down-notice__content">
        <div className="system-down-notice__icon">
          🚫
        </div>
        <div className="system-down-notice__message">
          {message}
        </div>
        <button 
          className="system-down-notice__close"
          onClick={onClose}
          aria-label="Close notice"
        >
          ✕
        </button>
      </div>
    </div>
  );
};

export default SystemDownNotice;