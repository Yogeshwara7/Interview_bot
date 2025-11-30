import React, { useState, useEffect, useRef } from 'react';
import AccessibilityManager from '../services/AccessibilityManager';
import AccessibilitySettings from './AccessibilitySettings';
import './VoiceControls.css';

const VoiceControls = ({
  isRecording = false,
  isPlaying = false,
  audioLevel = 0,
  onToggleRecording,
  onReplayQuestion,
  onVolumeChange,
  disabled = false,
  showTranscript = true,
  transcript = '',
  confidence = 0,
  isProcessing = false
}) => {
  const [volume, setVolume] = useState(1.0);
  const [showAccessibilitySettings, setShowAccessibilitySettings] = useState(false);
  const audioLevelRef = useRef(null);
  const recordButtonRef = useRef(null);

  // Update audio level visualization
  useEffect(() => {
    if (audioLevelRef.current) {
      const percentage = Math.min(audioLevel * 100, 100);
      audioLevelRef.current.style.width = `${percentage}%`;
    }
  }, [audioLevel]);

  // Set up accessibility features
  useEffect(() => {
    // Register keyboard shortcuts
    AccessibilityManager.registerShortcutCallback('toggleRecording', () => {
      if (!disabled && !isProcessing && onToggleRecording) {
        onToggleRecording();
      }
    });

    AccessibilityManager.registerShortcutCallback('replayQuestion', () => {
      if (!disabled && !isRecording && onReplayQuestion) {
        onReplayQuestion();
      }
    });

    // Mode switching removed - voice is always default

    AccessibilityManager.registerShortcutCallback('showHelp', () => {
      setShowAccessibilitySettings(true);
    });

    // Provide voice guidance for first-time users
    const hasSeenVoiceMode = localStorage.getItem('hasSeenVoiceMode');
    if (!hasSeenVoiceMode) {
      AccessibilityManager.provideVoiceGuidance('first-time');
      localStorage.setItem('hasSeenVoiceMode', 'true');
    }

    return () => {
      // Cleanup is handled by AccessibilityManager
    };
  }, [disabled, isProcessing, isRecording, onToggleRecording, onReplayQuestion]);

  // Announce state changes to screen readers
  useEffect(() => {
    if (isRecording) {
      AccessibilityManager.manageFocusForVoiceState('recording');
    } else if (isProcessing) {
      AccessibilityManager.manageFocusForVoiceState('processing');
    } else if (transcript) {
      AccessibilityManager.manageFocusForVoiceState('completed');
    }
  }, [isRecording, isProcessing, transcript]);

  const handleVolumeChange = (e) => {
    const newVolume = parseFloat(e.target.value);
    setVolume(newVolume);
    if (onVolumeChange) {
      onVolumeChange(newVolume);
    }
  };

  // Mode switching functions removed - voice is always default

  const getRecordingButtonClass = () => {
    let className = 'voice-controls__record-btn';
    if (isRecording) className += ' voice-controls__record-btn--recording';
    if (disabled) className += ' voice-controls__record-btn--disabled';
    if (isProcessing) className += ' voice-controls__record-btn--processing';
    return className;
  };

  const getConfidenceColor = () => {
    if (confidence >= 0.8) return '#4CAF50'; // Green
    if (confidence >= 0.6) return '#FF9800'; // Orange
    return '#F44336'; // Red
  };

  return (
    <div className="voice-controls">
      {/* Voice Controls - Always shown when component is rendered */}
      <div className="voice-controls__voice-section">
        <div className="voice-controls__header">
          <h3 className="voice-controls__title">Voice Interview</h3>
          <p className="voice-controls__subtitle">Speak your answers naturally</p>
        </div>

        {/* Voice Controls */}
        <div className="voice-controls__controls">
          {/* Recording Controls */}
          <div className="voice-controls__recording">
            <button
              ref={recordButtonRef}
              className={getRecordingButtonClass()}
              onClick={onToggleRecording}
              disabled={disabled || isProcessing}
              title={isRecording ? 'Stop recording' : 'Start recording'}
              aria-label={`${isRecording ? 'Stop' : 'Start'} voice recording. Press Space key to toggle.`}
              aria-pressed={isRecording}
              data-recording-indicator={isRecording}
            >
              <div className="voice-controls__record-icon">
                {isProcessing ? (
                  <div className="voice-controls__spinner"></div>
                ) : isRecording ? (
                  <div className="voice-controls__stop-icon"></div>
                ) : (
                  <div className="voice-controls__mic-icon">MIC</div>
                )}
              </div>
              <span className="voice-controls__record-label">
                {isProcessing ? 'Processing...' : isRecording ? 'Stop' : 'Record'}
              </span>
            </button>

            {/* Audio Level Indicator */}
            {isRecording && (
              <div className="voice-controls__audio-level" role="progressbar" aria-label="Audio input level">
                <div className="voice-controls__audio-level-bg">
                  <div
                    ref={audioLevelRef}
                    className="voice-controls__audio-level-bar"
                    aria-valuenow={Math.round(audioLevel * 100)}
                    aria-valuemin="0"
                    aria-valuemax="100"
                  ></div>
                </div>
                <span className="voice-controls__audio-level-label">
                  Audio Level: {Math.round(audioLevel * 100)}%
                </span>
              </div>
            )}
          </div>

          {/* Playback Controls */}
          <div className="voice-controls__playback">
            <button
              className="voice-controls__replay-btn"
              onClick={onReplayQuestion}
              disabled={disabled || isRecording}
              title="Replay current question"
              aria-label="Replay current question audio. Press R key to activate."
            >
              <span className="voice-controls__replay-icon" aria-hidden="true">↻</span>
              Replay Question
            </button>

            {/* Volume Control */}
            <div className="voice-controls__volume">
              <label className="voice-controls__volume-label">
                <span className="voice-controls__volume-icon" aria-hidden="true">VOL</span>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.1"
                  value={volume}
                  onChange={handleVolumeChange}
                  className="voice-controls__volume-slider"
                  disabled={disabled}
                  aria-label={`Audio volume: ${Math.round(volume * 100)} percent`}
                  aria-valuemin="0"
                  aria-valuemax="100"
                  aria-valuenow={Math.round(volume * 100)}
                />
                <span className="voice-controls__volume-value" aria-hidden="true">
                  {Math.round(volume * 100)}%
                </span>
              </label>
            </div>
          </div>

          {/* Status Indicators */}
          <div className="voice-controls__status">
            {isPlaying && (
              <div className="voice-controls__status-item voice-controls__status-item--playing">
                <span className="voice-controls__status-icon">PLAY</span>
                Playing audio...
              </div>
            )}

            {isRecording && (
              <div className="voice-controls__status-item voice-controls__status-item--recording">
                <span className="voice-controls__status-icon voice-controls__status-icon--pulse">REC</span>
                Recording...
              </div>
            )}

            {isProcessing && (
              <div className="voice-controls__status-item voice-controls__status-item--processing">
                <span className="voice-controls__status-icon">PROC</span>
                Processing speech...
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Transcript Display */}
      {showTranscript && transcript && (
        <div className="voice-controls__transcript" role="region" aria-label="Voice transcript">
          <div className="voice-controls__transcript-header">
            <span className="voice-controls__transcript-label">Transcript:</span>
            {confidence > 0 && (
              <span
                className="voice-controls__confidence"
                style={{ color: getConfidenceColor() }}
                title={`Confidence: ${Math.round(confidence * 100)}%`}
                aria-label={`Voice recognition confidence: ${Math.round(confidence * 100)} percent`}
              >
                {Math.round(confidence * 100)}% confident
              </span>
            )}
          </div>
          <div
            className="voice-controls__transcript-text"
            aria-live="polite"
            aria-atomic="true"
          >
            {transcript}
          </div>
        </div>
      )}

      {/* Help Text */}
      <div className="voice-controls__help">
        <p className="voice-controls__help-text">
          Click the microphone to start recording your answer.
          Recording will stop automatically after a few seconds of silence.
          <br />
          <strong>Keyboard shortcuts:</strong> Space to record, R to replay, H for help.
        </p>

        <div className="voice-controls__accessibility">
          <button
            className="voice-controls__accessibility-btn"
            onClick={() => setShowAccessibilitySettings(true)}
            aria-label="Open accessibility settings. Press H key to activate."
            title="Accessibility Settings"
          >
            <span aria-hidden="true">A11Y</span>
            Accessibility
          </button>
        </div>
      </div>

      {/* Accessibility Settings Modal */}
      <AccessibilitySettings
        isOpen={showAccessibilitySettings}
        onClose={() => setShowAccessibilitySettings(false)}
      />
    </div>
  );
};

export default VoiceControls;