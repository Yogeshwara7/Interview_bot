import React, { useState, useEffect } from 'react';
import AccessibilityManager from '../services/AccessibilityManager';
import './VoiceErrorRecovery.css';

const VoiceErrorRecovery = ({ 
  error, 
  onRetry, 
  onSwitchToText, 
  onDismiss, 
  onReportIssue,
  networkQuality = 'unknown',
  isVisible = false 
}) => {
  const [recoveryStep, setRecoveryStep] = useState(0);
  const [isRetrying, setIsRetrying] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [userFeedback, setUserFeedback] = useState('');
  const [hasTriedSteps, setHasTriedSteps] = useState([]);

  // Error recovery steps based on error type
  const getRecoverySteps = (errorType) => {
    const commonSteps = [
      {
        title: "Check Your Connection",
        description: "Ensure you have a stable internet connection",
        action: "refresh",
        icon: "🌐",
        automated: true
      },
      {
        title: "Refresh Permissions",
        description: "Grant microphone access if prompted",
        action: "permissions",
        icon: "🎤",
        automated: false
      },
      {
        title: "Switch to Text Mode",
        description: "Continue with text input as a fallback",
        action: "fallback",
        icon: "⌨️",
        automated: false
      }
    ];

    const errorSpecificSteps = {
      'microphone_error': [
        {
          title: "Check Microphone",
          description: "Ensure your microphone is connected and working",
          action: "microphone",
          icon: "🎙️",
          automated: false
        },
        {
          title: "Browser Permissions",
          description: "Allow microphone access in your browser settings",
          action: "browser_permissions",
          icon: "🔒",
          automated: false
        },
        ...commonSteps
      ],
      'network_error': [
        {
          title: "Check Internet",
          description: "Verify your internet connection is stable",
          action: "network",
          icon: "📡",
          automated: true
        },
        {
          title: "Reduce Quality",
          description: "Lower audio quality for better performance",
          action: "quality",
          icon: "⚙️",
          automated: true
        },
        ...commonSteps
      ],
      'processing_error': [
        {
          title: "Retry Processing",
          description: "Attempt to process your audio again",
          action: "retry",
          icon: "🔄",
          automated: true
        },
        {
          title: "Clear Audio Cache",
          description: "Clear temporary audio data",
          action: "clear_cache",
          icon: "🗑️",
          automated: true
        },
        ...commonSteps
      ],
      'timeout_error': [
        {
          title: "Speak More Clearly",
          description: "Try speaking slower and more clearly",
          action: "guidance",
          icon: "🗣️",
          automated: false
        },
        {
          title: "Reduce Background Noise",
          description: "Find a quieter environment",
          action: "environment",
          icon: "🔇",
          automated: false
        },
        ...commonSteps
      ]
    };

    return errorSpecificSteps[errorType] || commonSteps;
  };

  const recoverySteps = getRecoverySteps(error?.type || 'unknown');

  useEffect(() => {
    if (isVisible && error) {
      // Announce error to screen readers
      AccessibilityManager.announceToScreenReader(
        `Voice system error occurred: ${error.message}. Recovery options are available.`,
        'assertive'
      );
      
      // Focus on the error recovery dialog
      AccessibilityManager.manageFocusForVoiceState('error');
    }
  }, [isVisible, error]);

  const handleRetry = async () => {
    setIsRetrying(true);
    
    try {
      // Mark this step as tried
      const currentStep = recoverySteps[recoveryStep];
      if (currentStep && !hasTriedSteps.includes(currentStep.action)) {
        setHasTriedSteps(prev => [...prev, currentStep.action]);
      }

      // Announce retry attempt
      AccessibilityManager.announceToScreenReader('Retrying voice system...');
      
      await onRetry();
      
      // If successful, announce success
      AccessibilityManager.announceToScreenReader('Voice system recovered successfully.');
      
    } catch (retryError) {
      console.error('Retry failed:', retryError);
      
      // Move to next recovery step
      if (recoveryStep < recoverySteps.length - 1) {
        setRecoveryStep(prev => prev + 1);
        AccessibilityManager.announceToScreenReader('Trying next recovery step...');
      } else {
        AccessibilityManager.announceToScreenReader('All recovery steps attempted. Please try text mode.');
      }
    } finally {
      setIsRetrying(false);
    }
  };

  const handleSwitchToText = () => {
    AccessibilityManager.announceToScreenReader('Switching to text input mode.');
    onSwitchToText();
  };

  const handleStepAction = async (step) => {
    switch (step.action) {
      case 'refresh':
        // Refresh connection
        await handleRetry();
        break;
        
      case 'permissions':
        // Guide user to grant permissions
        AccessibilityManager.announceToScreenReader('Please grant microphone permissions when prompted.');
        try {
          await navigator.mediaDevices.getUserMedia({ audio: true });
          AccessibilityManager.announceToScreenReader('Microphone permissions granted.');
          await handleRetry();
        } catch (permError) {
          AccessibilityManager.announceToScreenReader('Microphone permissions denied. Please check browser settings.');
        }
        break;
        
      case 'fallback':
        handleSwitchToText();
        break;
        
      case 'microphone':
        // Test microphone
        AccessibilityManager.announceToScreenReader('Testing microphone...');
        try {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          stream.getTracks().forEach(track => track.stop());
          AccessibilityManager.announceToScreenReader('Microphone test successful.');
          await handleRetry();
        } catch (micError) {
          AccessibilityManager.announceToScreenReader('Microphone test failed. Please check your microphone.');
        }
        break;
        
      case 'clear_cache':
        // Clear audio cache
        AccessibilityManager.announceToScreenReader('Clearing audio cache...');
        localStorage.removeItem('voiceAudioCache');
        await handleRetry();
        break;
        
      default:
        await handleRetry();
    }
  };

  const getErrorIcon = (errorType) => {
    const icons = {
      'microphone_error': '🎤',
      'network_error': '📡',
      'processing_error': '⚙️',
      'timeout_error': '⏱️',
      'permission_error': '🔒',
      'browser_error': '🌐',
      'unknown': '⚠️'
    };
    return icons[errorType] || '⚠️';
  };

  const getNetworkQualityColor = (quality) => {
    switch (quality) {
      case 'excellent': return '#22c55e';
      case 'good': return '#84cc16';
      case 'fair': return '#f59e0b';
      case 'poor': return '#ef4444';
      default: return '#6b7280';
    }
  };

  const getErrorSeverity = (errorType) => {
    const severityMap = {
      'microphone_error': 'high',
      'network_error': 'medium',
      'processing_error': 'medium',
      'timeout_error': 'low',
      'permission_error': 'high',
      'browser_error': 'medium',
      'unknown': 'medium'
    };
    return severityMap[errorType] || 'medium';
  };

  if (!isVisible || !error) return null;

  const currentStep = recoverySteps[recoveryStep];
  const severity = getErrorSeverity(error.type);

  return (
    <div className="error-recovery-overlay" role="dialog" aria-labelledby="error-title" aria-modal="true">
      <div className={`error-recovery ${severity}`} data-error-dialog>
        {/* Header */}
        <div className="error-recovery__header">
          <div className="error-recovery__icon">
            {getErrorIcon(error.type)}
          </div>
          <div className="error-recovery__title-section">
            <h2 id="error-title" className="error-recovery__title">
              Voice System Issue
            </h2>
            <p className="error-recovery__subtitle">
              {error.message || 'An unexpected error occurred with the voice system.'}
            </p>
          </div>
          <button 
            className="error-recovery__close"
            onClick={onDismiss}
            aria-label="Dismiss error dialog"
          >
            ×
          </button>
        </div>

        {/* System Status */}
        <div className="error-recovery__status">
          <div className="status-item">
            <span className="status-label">Network Quality:</span>
            <span 
              className="status-value"
              style={{ color: getNetworkQualityColor(networkQuality) }}
            >
              {networkQuality.charAt(0).toUpperCase() + networkQuality.slice(1)}
            </span>
          </div>
          <div className="status-item">
            <span className="status-label">Error Type:</span>
            <span className="status-value">{error.type?.replace('_', ' ') || 'Unknown'}</span>
          </div>
          <div className="status-item">
            <span className="status-label">Severity:</span>
            <span className={`status-value severity-${severity}`}>
              {severity.charAt(0).toUpperCase() + severity.slice(1)}
            </span>
          </div>
        </div>

        {/* Recovery Steps */}
        <div className="error-recovery__content">
          <div className="recovery-progress">
            <div className="progress-header">
              <h3>Recovery Steps</h3>
              <span className="progress-counter">
                Step {recoveryStep + 1} of {recoverySteps.length}
              </span>
            </div>
            
            <div className="progress-bar">
              <div 
                className="progress-fill"
                style={{ width: `${((recoveryStep + 1) / recoverySteps.length) * 100}%` }}
              ></div>
            </div>
          </div>

          {/* Current Step */}
          <div className="current-step">
            <div className="step-icon">{currentStep.icon}</div>
            <div className="step-content">
              <h4 className="step-title">{currentStep.title}</h4>
              <p className="step-description">{currentStep.description}</p>
              
              <div className="step-actions">
                {currentStep.automated ? (
                  <button 
                    className="step-action primary"
                    onClick={() => handleStepAction(currentStep)}
                    disabled={isRetrying}
                    aria-describedby="step-description"
                  >
                    {isRetrying ? (
                      <>
                        <span className="spinner"></span>
                        Trying...
                      </>
                    ) : (
                      <>
                        {currentStep.icon} Try This Step
                      </>
                    )}
                  </button>
                ) : (
                  <div className="manual-step">
                    <p className="manual-instruction">
                      Please complete this step manually, then click "Done" to continue.
                    </p>
                    <button 
                      className="step-action primary"
                      onClick={() => handleStepAction(currentStep)}
                      disabled={isRetrying}
                    >
                      ✓ Done
                    </button>
                  </div>
                )}
                
                {recoveryStep < recoverySteps.length - 1 && (
                  <button 
                    className="step-action secondary"
                    onClick={() => setRecoveryStep(prev => prev + 1)}
                    disabled={isRetrying}
                  >
                    Skip This Step
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="quick-actions">
            <h4>Quick Actions</h4>
            <div className="action-buttons">
              <button 
                className="quick-action text-fallback"
                onClick={handleSwitchToText}
                aria-label="Switch to text input mode"
              >
                <span className="action-icon">⌨️</span>
                <span className="action-text">Use Text Instead</span>
              </button>
              
              <button 
                className="quick-action retry-all"
                onClick={handleRetry}
                disabled={isRetrying}
                aria-label="Retry voice system"
              >
                <span className="action-icon">🔄</span>
                <span className="action-text">
                  {isRetrying ? 'Retrying...' : 'Retry Voice'}
                </span>
              </button>
              
              <button 
                className="quick-action advanced"
                onClick={() => setShowAdvanced(!showAdvanced)}
                aria-label="Show advanced options"
                aria-expanded={showAdvanced}
              >
                <span className="action-icon">⚙️</span>
                <span className="action-text">Advanced</span>
              </button>
            </div>
          </div>

          {/* Advanced Options */}
          {showAdvanced && (
            <div className="advanced-options">
              <h4>Advanced Options</h4>
              
              <div className="advanced-section">
                <h5>Diagnostic Information</h5>
                <div className="diagnostic-info">
                  <div className="diagnostic-item">
                    <span>Error Code:</span>
                    <code>{error.code || 'N/A'}</code>
                  </div>
                  <div className="diagnostic-item">
                    <span>Timestamp:</span>
                    <code>{new Date().toISOString()}</code>
                  </div>
                  <div className="diagnostic-item">
                    <span>Browser:</span>
                    <code>{navigator.userAgent.split(' ')[0]}</code>
                  </div>
                  <div className="diagnostic-item">
                    <span>Steps Tried:</span>
                    <code>{hasTriedSteps.join(', ') || 'None'}</code>
                  </div>
                </div>
              </div>

              <div className="advanced-section">
                <h5>Report Issue</h5>
                <p>Help us improve by reporting this issue:</p>
                <textarea
                  className="feedback-input"
                  placeholder="Describe what you were doing when this error occurred..."
                  value={userFeedback}
                  onChange={(e) => setUserFeedback(e.target.value)}
                  rows={3}
                  aria-label="Describe the issue you encountered"
                />
                <button 
                  className="report-button"
                  onClick={() => onReportIssue && onReportIssue({
                    error,
                    feedback: userFeedback,
                    steps_tried: hasTriedSteps,
                    network_quality: networkQuality
                  })}
                  disabled={!userFeedback.trim()}
                >
                  📤 Send Report
                </button>
              </div>

              <div className="advanced-section">
                <h5>System Reset</h5>
                <p>Clear all voice system data and start fresh:</p>
                <button 
                  className="reset-button"
                  onClick={() => {
                    localStorage.removeItem('voiceSettings');
                    localStorage.removeItem('voiceAudioCache');
                    localStorage.removeItem('voiceAnalytics');
                    AccessibilityManager.announceToScreenReader('Voice system data cleared.');
                    handleRetry();
                  }}
                >
                  🔄 Reset Voice System
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="error-recovery__footer">
          <div className="footer-info">
            <p>
              <strong>Need help?</strong> Voice issues are usually temporary. 
              Text mode is always available as a reliable alternative.
            </p>
          </div>
          
          <div className="footer-actions">
            <button 
              className="footer-action secondary"
              onClick={onDismiss}
            >
              Dismiss
            </button>
            <button 
              className="footer-action primary"
              onClick={handleSwitchToText}
            >
              Continue with Text
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default VoiceErrorRecovery;