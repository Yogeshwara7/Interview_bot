import React, { useState, useEffect } from 'react';
import './VoiceFallback.css';

const VoiceFallback = ({
  isActive,
  fallbackMode,
  reason,
  onModeChange,
  onRetry,
  onDismiss,
  showRetry = true,
  autoHide = false,
  autoHideDelay = 5000
}) => {
  const [isVisible, setIsVisible] = useState(isActive);
  const [timeLeft, setTimeLeft] = useState(autoHideDelay / 1000);

  useEffect(() => {
    setIsVisible(isActive);
    if (isActive && autoHide) {
      setTimeLeft(autoHideDelay / 1000);
    }
  }, [isActive, autoHide, autoHideDelay]);

  useEffect(() => {
    if (autoHide && isVisible && timeLeft > 0) {
      const timer = setTimeout(() => {
        setTimeLeft(prev => prev - 1);
      }, 1000);
      return () => clearTimeout(timer);
    } else if (autoHide && timeLeft === 0) {
      handleDismiss();
    }
  }, [autoHide, isVisible, timeLeft]);

  const handleDismiss = () => {
    setIsVisible(false);
    if (onDismiss) {
      onDismiss();
    }
  };

  const getFallbackIcon = (mode) => {
    switch (mode) {
      case 'text': return '⌨️';
      case 'hybrid': return '🎤⌨️';
      default: return '⌨️';
    }
  };

  const getFallbackMessage = (mode, reason) => {
    const messages = {
      'permission_denied': `Switched to ${mode} mode - microphone access denied`,
      'stt_failed': `Using ${mode} mode - speech recognition unavailable`,
      'tts_failed': `Using ${mode} mode - audio playback unavailable`,
      'network_error': `Switched to ${mode} mode - network connectivity issues`,
      'service_unavailable': `Using ${mode} mode - voice services temporarily unavailable`,
      'browser_unsupported': `Using ${mode} mode - voice features not supported in this browser`,
      'audio_quality_low': `Switched to ${mode} mode - audio quality too low`,
      'user_preference': `Switched to ${mode} mode as requested`
    };

    return messages[reason] || `Now using ${mode} mode`;
  };

  const getReasonDetails = (reason) => {
    const details = {
      'permission_denied': 'Please enable microphone permissions to use voice features.',
      'stt_failed': 'Speech recognition is having trouble understanding audio input.',
      'tts_failed': 'Audio playback is not working properly.',
      'network_error': 'Your internet connection may be unstable.',
      'service_unavailable': 'Voice processing services are temporarily down.',
      'browser_unsupported': 'Try using Chrome, Firefox, or Safari for voice features.',
      'audio_quality_low': 'Try using a better microphone or reducing background noise.',
      'user_preference': 'You can switch back to voice mode at any time.'
    };

    return details[reason] || '';
  };

  const canRetry = (reason) => {
    const retryableReasons = [
      'permission_denied',
      'stt_failed',
      'tts_failed',
      'network_error',
      'service_unavailable',
      'audio_quality_low'
    ];
    return retryableReasons.includes(reason);
  };

  if (!isVisible) return null;

  return (
    <div className="voice-fallback">
      <div className="voice-fallback__content">
        <div className="voice-fallback__header">
          <span className="voice-fallback__icon">
            {getFallbackIcon(fallbackMode)}
          </span>
          <div className="voice-fallback__message">
            <div className="voice-fallback__title">
              {getFallbackMessage(fallbackMode, reason)}
            </div>
            {getReasonDetails(reason) && (
              <div className="voice-fallback__details">
                {getReasonDetails(reason)}
              </div>
            )}
          </div>
          <button
            className="voice-fallback__close"
            onClick={handleDismiss}
            aria-label="Dismiss notification"
          >
            ✕
          </button>
        </div>

        <div className="voice-fallback__actions">
          {showRetry && canRetry(reason) && onRetry && (
            <button
              className="voice-fallback__action voice-fallback__action--retry"
              onClick={onRetry}
            >
              🔄 Try Voice Again
            </button>
          )}
          
          {onModeChange && (
            <button
              className="voice-fallback__action voice-fallback__action--switch"
              onClick={() => onModeChange('hybrid')}
            >
              🎤⌨️ Use Hybrid Mode
            </button>
          )}

          {fallbackMode !== 'text' && onModeChange && (
            <button
              className="voice-fallback__action voice-fallback__action--text"
              onClick={() => onModeChange('text')}
            >
              ⌨️ Text Only
            </button>
          )}
        </div>

        {autoHide && timeLeft > 0 && (
          <div className="voice-fallback__timer">
            <div className="voice-fallback__timer-bar">
              <div 
                className="voice-fallback__timer-progress"
                style={{ 
                  width: `${(timeLeft / (autoHideDelay / 1000)) * 100}%`,
                  transition: 'width 1s linear'
                }}
              ></div>
            </div>
            <span className="voice-fallback__timer-text">
              Auto-hiding in {timeLeft}s
            </span>
          </div>
        )}
      </div>
    </div>
  );
};

export default VoiceFallback;