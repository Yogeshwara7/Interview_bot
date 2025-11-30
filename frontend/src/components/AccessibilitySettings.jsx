import React, { useState, useEffect } from 'react';
import AccessibilityManager from '../services/AccessibilityManager';
import './AccessibilitySettings.css';

const AccessibilitySettings = ({ isOpen, onClose }) => {
  const [preferences, setPreferences] = useState(AccessibilityManager.preferences);
  const [shortcuts, setShortcuts] = useState([]);

  useEffect(() => {
    if (isOpen) {
      // Load current preferences
      AccessibilityManager.loadSavedPreferences();
      setPreferences({ ...AccessibilityManager.preferences });
      
      // Get keyboard shortcuts
      const shortcutList = Array.from(AccessibilityManager.keyboardShortcuts.entries());
      setShortcuts(shortcutList);
    }
  }, [isOpen]);

  const handlePreferenceChange = (key, value) => {
    AccessibilityManager.updatePreference(key, value);
    setPreferences(prev => ({ ...prev, [key]: value }));
  };

  const handleClose = () => {
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="accessibility-settings-overlay" role="dialog" aria-labelledby="accessibility-title" aria-modal="true">
      <div className="accessibility-settings">
        <div className="accessibility-settings__header">
          <h2 id="accessibility-title">Accessibility Settings</h2>
          <button 
            className="accessibility-settings__close"
            onClick={handleClose}
            aria-label="Close accessibility settings"
          >
            ×
          </button>
        </div>

        <div className="accessibility-settings__content">
          {/* Visual Preferences */}
          <section className="accessibility-section">
            <h3>Visual Preferences</h3>
            
            <div className="accessibility-option">
              <label className="accessibility-label">
                <input
                  type="checkbox"
                  checked={preferences.highContrast}
                  onChange={(e) => handlePreferenceChange('highContrast', e.target.checked)}
                  aria-describedby="high-contrast-desc"
                />
                <span>High Contrast Mode</span>
              </label>
              <p id="high-contrast-desc" className="accessibility-description">
                Increases contrast between text and background for better visibility
              </p>
            </div>

            <div className="accessibility-option">
              <label className="accessibility-label">
                <input
                  type="checkbox"
                  checked={preferences.largeText}
                  onChange={(e) => handlePreferenceChange('largeText', e.target.checked)}
                  aria-describedby="large-text-desc"
                />
                <span>Large Text</span>
              </label>
              <p id="large-text-desc" className="accessibility-description">
                Increases text size throughout the interface
              </p>
            </div>

            <div className="accessibility-option">
              <label className="accessibility-label">
                <input
                  type="checkbox"
                  checked={preferences.reducedMotion}
                  onChange={(e) => handlePreferenceChange('reducedMotion', e.target.checked)}
                  aria-describedby="reduced-motion-desc"
                />
                <span>Reduced Motion</span>
              </label>
              <p id="reduced-motion-desc" className="accessibility-description">
                Minimizes animations and transitions
              </p>
            </div>

            <div className="accessibility-option">
              <label className="accessibility-label">
                <input
                  type="checkbox"
                  checked={preferences.visualIndicators}
                  onChange={(e) => handlePreferenceChange('visualIndicators', e.target.checked)}
                  aria-describedby="visual-indicators-desc"
                />
                <span>Enhanced Visual Indicators</span>
              </label>
              <p id="visual-indicators-desc" className="accessibility-description">
                Shows additional visual cues for voice recording and processing states
              </p>
            </div>
          </section>

          {/* Audio Preferences */}
          <section className="accessibility-section">
            <h3>Audio Preferences</h3>
            
            <div className="accessibility-option">
              <label className="accessibility-label">
                <input
                  type="checkbox"
                  checked={preferences.audioDescriptions}
                  onChange={(e) => handlePreferenceChange('audioDescriptions', e.target.checked)}
                  aria-describedby="audio-descriptions-desc"
                />
                <span>Audio Descriptions</span>
              </label>
              <p id="audio-descriptions-desc" className="accessibility-description">
                Provides spoken descriptions of visual elements and actions
              </p>
            </div>
          </section>

          {/* Navigation Preferences */}
          <section className="accessibility-section">
            <h3>Navigation Preferences</h3>
            
            <div className="accessibility-option">
              <label className="accessibility-label">
                <input
                  type="checkbox"
                  checked={preferences.keyboardNavigation}
                  onChange={(e) => handlePreferenceChange('keyboardNavigation', e.target.checked)}
                  aria-describedby="keyboard-nav-desc"
                />
                <span>Enhanced Keyboard Navigation</span>
              </label>
              <p id="keyboard-nav-desc" className="accessibility-description">
                Enables keyboard shortcuts and improved focus management
              </p>
            </div>

            <div className="accessibility-option">
              <label className="accessibility-label">
                <input
                  type="checkbox"
                  checked={preferences.screenReader}
                  onChange={(e) => handlePreferenceChange('screenReader', e.target.checked)}
                  aria-describedby="screen-reader-desc"
                />
                <span>Screen Reader Optimizations</span>
              </label>
              <p id="screen-reader-desc" className="accessibility-description">
                Optimizes interface for screen reader users with enhanced announcements
              </p>
            </div>
          </section>

          {/* Keyboard Shortcuts */}
          <section className="accessibility-section">
            <h3>Keyboard Shortcuts</h3>
            <div className="shortcuts-list">
              {shortcuts.map(([key, action]) => (
                <div key={key} className="shortcut-item">
                  <kbd className="shortcut-key">{key}</kbd>
                  <span className="shortcut-action">
                    {action.replace(/([A-Z])/g, ' $1').toLowerCase()}
                  </span>
                </div>
              ))}
            </div>
          </section>

          {/* Voice-Specific Settings */}
          <section className="accessibility-section">
            <h3>Voice Interview Accessibility</h3>
            
            <div className="accessibility-info">
              <h4>Voice Mode Features:</h4>
              <ul>
                <li>Text transcripts are always visible during voice recording</li>
                <li>Text input remains available as a fallback option</li>
                <li>Voice confidence scores are displayed for transparency</li>
                <li>Automatic fallback to text mode if voice system is unavailable</li>
              </ul>
            </div>

            <div className="accessibility-info">
              <h4>Audio Quality Tips:</h4>
              <ul>
                <li>Use a quiet environment for better voice recognition</li>
                <li>Speak clearly and at a moderate pace</li>
                <li>Position microphone 6-12 inches from your mouth</li>
                <li>Check audio levels before starting the interview</li>
              </ul>
            </div>
          </section>
        </div>

        <div className="accessibility-settings__footer">
          <button 
            className="accessibility-settings__save"
            onClick={handleClose}
          >
            Save Settings
          </button>
        </div>
      </div>
    </div>
  );
};

export default AccessibilitySettings;