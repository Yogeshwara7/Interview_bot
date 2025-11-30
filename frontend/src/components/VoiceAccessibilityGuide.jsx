import React from 'react';
import './VoiceAccessibilityGuide.css';

const VoiceAccessibilityGuide = ({ isOpen, onClose }) => {
  if (!isOpen) return null;

  return (
    <div className="voice-guide-overlay" role="dialog" aria-labelledby="guide-title" aria-modal="true">
      <div className="voice-guide">
        <div className="voice-guide__header">
          <h2 id="guide-title">Voice Interview Accessibility Guide</h2>
          <button 
            className="voice-guide__close"
            onClick={onClose}
            aria-label="Close accessibility guide"
          >
            ×
          </button>
        </div>

        <div className="voice-guide__content">
          {/* Keyboard Shortcuts Section */}
          <section className="voice-guide__section">
            <h3>Keyboard Shortcuts</h3>
            <div className="shortcuts-grid">
              <div className="shortcut-card">
                <kbd>Space</kbd>
                <div>
                  <strong>Toggle Recording</strong>
                  <p>Start or stop voice recording</p>
                </div>
              </div>
              <div className="shortcut-card">
                <kbd>R</kbd>
                <div>
                  <strong>Replay Question</strong>
                  <p>Replay the current question audio</p>
                </div>
              </div>
              <div className="shortcut-card">
                <kbd>M</kbd>
                <div>
                  <strong>Switch Mode</strong>
                  <p>Cycle between voice, text, and hybrid modes</p>
                </div>
              </div>
              <div className="shortcut-card">
                <kbd>H</kbd>
                <div>
                  <strong>Help</strong>
                  <p>Open accessibility settings</p>
                </div>
              </div>
              <div className="shortcut-card">
                <kbd>Escape</kbd>
                <div>
                  <strong>Stop Recording</strong>
                  <p>Stop voice recording immediately</p>
                </div>
              </div>
              <div className="shortcut-card">
                <kbd>Enter</kbd>
                <div>
                  <strong>Submit Answer</strong>
                  <p>Submit your current answer</p>
                </div>
              </div>
            </div>
          </section>

          {/* Voice Features Section */}
          <section className="voice-guide__section">
            <h3>Voice Interview Features</h3>
            
            <div className="feature-list">
              <div className="feature-item">
                <h4>🎤 Voice Recording</h4>
                <ul>
                  <li>Click the microphone button or press Space to start recording</li>
                  <li>Recording stops automatically after silence or manually</li>
                  <li>Real-time audio level indicator shows input volume</li>
                  <li>Visual and audio feedback for recording state</li>
                </ul>
              </div>

              <div className="feature-item">
                <h4>📝 Live Transcription</h4>
                <ul>
                  <li>Your speech is converted to text in real-time</li>
                  <li>Confidence score shows recognition accuracy</li>
                  <li>Transcript is always visible for verification</li>
                  <li>Text remains editable after voice input</li>
                </ul>
              </div>

              <div className="feature-item">
                <h4>🔄 Question Replay</h4>
                <ul>
                  <li>Replay question audio at any time</li>
                  <li>Adjustable volume control</li>
                  <li>Visual indicators during playback</li>
                  <li>Questions remain visible as text</li>
                </ul>
              </div>

              <div className="feature-item">
                <h4>⚙️ Multiple Input Modes</h4>
                <ul>
                  <li><strong>Voice Only:</strong> Pure voice interaction</li>
                  <li><strong>Text Only:</strong> Traditional typing interface</li>
                  <li><strong>Hybrid:</strong> Combine voice and text input</li>
                  <li>Switch modes at any time during interview</li>
                </ul>
              </div>
            </div>
          </section>

          {/* Accessibility Features Section */}
          <section className="voice-guide__section">
            <h3>Accessibility Features</h3>
            
            <div className="accessibility-features">
              <div className="feature-category">
                <h4>🔍 Visual Accessibility</h4>
                <ul>
                  <li>High contrast mode for better visibility</li>
                  <li>Large text option for easier reading</li>
                  <li>Reduced motion for sensitive users</li>
                  <li>Enhanced visual indicators for all states</li>
                  <li>Clear focus indicators for keyboard navigation</li>
                </ul>
              </div>

              <div className="feature-category">
                <h4>🔊 Audio Accessibility</h4>
                <ul>
                  <li>Screen reader announcements for all actions</li>
                  <li>Audio descriptions of visual elements</li>
                  <li>Adjustable volume controls</li>
                  <li>Multiple voice options for TTS</li>
                  <li>Audio quality optimization tips</li>
                </ul>
              </div>

              <div className="feature-category">
                <h4>⌨️ Navigation Accessibility</h4>
                <ul>
                  <li>Full keyboard navigation support</li>
                  <li>Logical tab order through interface</li>
                  <li>Keyboard shortcuts for all major actions</li>
                  <li>Focus management during voice interactions</li>
                  <li>Skip links for efficient navigation</li>
                </ul>
              </div>

              <div className="feature-category">
                <h4>🛡️ Fallback Options</h4>
                <ul>
                  <li>Automatic fallback to text mode if voice fails</li>
                  <li>Text transcripts always available</li>
                  <li>Manual mode switching at any time</li>
                  <li>Graceful error handling with clear messages</li>
                  <li>Session preservation during technical issues</li>
                </ul>
              </div>
            </div>
          </section>

          {/* Best Practices Section */}
          <section className="voice-guide__section">
            <h3>Best Practices for Voice Interviews</h3>
            
            <div className="best-practices">
              <div className="practice-category">
                <h4>🎯 Audio Quality Tips</h4>
                <ul>
                  <li>Use a quiet environment with minimal background noise</li>
                  <li>Position microphone 6-12 inches from your mouth</li>
                  <li>Speak clearly and at a moderate pace</li>
                  <li>Test audio levels before starting the interview</li>
                  <li>Use headphones to prevent audio feedback</li>
                </ul>
              </div>

              <div className="practice-category">
                <h4>🗣️ Speaking Tips</h4>
                <ul>
                  <li>Pause briefly between sentences</li>
                  <li>Spell out technical terms if not recognized</li>
                  <li>Use the transcript to verify accuracy</li>
                  <li>Edit text after voice input if needed</li>
                  <li>Switch to text mode for complex formatting</li>
                </ul>
              </div>

              <div className="practice-category">
                <h4>🔧 Technical Preparation</h4>
                <ul>
                  <li>Grant microphone permissions when prompted</li>
                  <li>Test voice features before the actual interview</li>
                  <li>Have a backup text input method ready</li>
                  <li>Ensure stable internet connection</li>
                  <li>Close unnecessary applications to reduce system load</li>
                </ul>
              </div>
            </div>
          </section>

          {/* Troubleshooting Section */}
          <section className="voice-guide__section">
            <h3>Troubleshooting</h3>
            
            <div className="troubleshooting">
              <div className="issue-solution">
                <h4>🚫 Microphone Not Working</h4>
                <ul>
                  <li>Check browser permissions for microphone access</li>
                  <li>Verify microphone is connected and working</li>
                  <li>Try refreshing the page and granting permissions again</li>
                  <li>Switch to text mode as a fallback</li>
                </ul>
              </div>

              <div className="issue-solution">
                <h4>🔇 Poor Voice Recognition</h4>
                <ul>
                  <li>Speak more slowly and clearly</li>
                  <li>Reduce background noise</li>
                  <li>Move closer to the microphone</li>
                  <li>Use text mode for technical terms</li>
                  <li>Edit the transcript after voice input</li>
                </ul>
              </div>

              <div className="issue-solution">
                <h4>⚠️ System Errors</h4>
                <ul>
                  <li>The system will automatically fall back to text mode</li>
                  <li>Your progress is saved continuously</li>
                  <li>Try switching modes if one isn't working</li>
                  <li>Contact support if issues persist</li>
                </ul>
              </div>
            </div>
          </section>
        </div>

        <div className="voice-guide__footer">
          <button 
            className="voice-guide__close-btn"
            onClick={onClose}
          >
            Got it, thanks!
          </button>
        </div>
      </div>
    </div>
  );
};

export default VoiceAccessibilityGuide;