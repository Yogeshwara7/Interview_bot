/**
 * AccessibilityManager - Manages accessibility features for voice interviews
 */

class AccessibilityManager {
  constructor() {
    this.preferences = {
      highContrast: false,
      largeText: false,
      reducedMotion: false,
      screenReader: false,
      keyboardNavigation: true,
      audioDescriptions: false,
      visualIndicators: true,
      hapticFeedback: false
    };
    
    this.keyboardShortcuts = new Map();
    this.announcements = [];
    this.focusHistory = [];
    
    this.initializeAccessibility();
  }

  /**
   * Initialize accessibility features
   */
  initializeAccessibility() {
    // Detect system preferences
    this.detectSystemPreferences();
    
    // Set up keyboard shortcuts
    this.setupKeyboardShortcuts();
    
    // Initialize screen reader support
    this.initializeScreenReader();
    
    // Set up focus management
    this.setupFocusManagement();
    
    // Apply initial accessibility settings
    this.applyAccessibilitySettings();
  }

  /**
   * Detect system accessibility preferences
   */
  detectSystemPreferences() {
    // Detect reduced motion preference
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      this.preferences.reducedMotion = true;
    }
    
    // Detect high contrast preference
    if (window.matchMedia('(prefers-contrast: high)').matches) {
      this.preferences.highContrast = true;
    }
    
    // Detect screen reader
    this.preferences.screenReader = this.detectScreenReader();
    
    console.log('Detected accessibility preferences:', this.preferences);
  }

  /**
   * Detect if screen reader is active
   */
  detectScreenReader() {
    // Check for common screen reader indicators
    return !!(window.navigator.userAgent.match(/NVDA|JAWS|VoiceOver|TalkBack/i) ||
             window.speechSynthesis ||
             document.body.getAttribute('aria-hidden') !== null);
  }

  /**
   * Set up keyboard shortcuts for voice controls
   */
  setupKeyboardShortcuts() {
    this.keyboardShortcuts.set('Space', 'toggleRecording');
    this.keyboardShortcuts.set('Enter', 'submitAnswer');
    this.keyboardShortcuts.set('r', 'replayQuestion');
    this.keyboardShortcuts.set('m', 'switchMode');
    this.keyboardShortcuts.set('h', 'showHelp');
    this.keyboardShortcuts.set('Escape', 'stopRecording');
    
    // Add event listener for keyboard shortcuts
    document.addEventListener('keydown', this.handleKeyboardShortcut.bind(this));
  }

  /**
   * Handle keyboard shortcuts
   */
  handleKeyboardShortcut(event) {
    // Only handle shortcuts when not typing in input fields
    if (event.target.tagName === 'INPUT' || event.target.tagName === 'TEXTAREA') {
      return;
    }
    
    const key = event.ctrlKey || event.metaKey ? `Ctrl+${event.key}` : event.key;
    const action = this.keyboardShortcuts.get(key);
    
    if (action && this.shortcutCallbacks.has(action)) {
      event.preventDefault();
      this.shortcutCallbacks.get(action)();
      
      // Announce action to screen readers
      this.announceToScreenReader(`Activated ${action.replace(/([A-Z])/g, ' $1').toLowerCase()}`);
    }
  }

  /**
   * Initialize screen reader support
   */
  initializeScreenReader() {
    this.shortcutCallbacks = new Map();
    
    // Create live region for announcements
    this.createLiveRegion();
    
    // Set up ARIA labels and descriptions
    this.setupAriaLabels();
  }

  /**
   * Create live region for screen reader announcements
   */
  createLiveRegion() {
    const liveRegion = document.createElement('div');
    liveRegion.id = 'voice-announcements';
    liveRegion.setAttribute('aria-live', 'polite');
    liveRegion.setAttribute('aria-atomic', 'true');
    liveRegion.style.position = 'absolute';
    liveRegion.style.left = '-10000px';
    liveRegion.style.width = '1px';
    liveRegion.style.height = '1px';
    liveRegion.style.overflow = 'hidden';
    
    document.body.appendChild(liveRegion);
    this.liveRegion = liveRegion;
  }

  /**
   * Set up ARIA labels for voice controls
   */
  setupAriaLabels() {
    // This will be called when components mount
    const ariaLabels = {
      recordButton: 'Start or stop voice recording. Press Space to toggle.',
      replayButton: 'Replay current question. Press R to activate.',
      modeSwitch: 'Switch between voice, text, and hybrid modes. Press M to cycle.',
      volumeSlider: 'Adjust audio volume for question playback.',
      transcript: 'Voice transcript with confidence score.',
      audioLevel: 'Real-time audio input level indicator.'
    };
    
    this.ariaLabels = ariaLabels;
  }

  /**
   * Announce message to screen readers
   */
  announceToScreenReader(message, priority = 'polite') {
    if (!this.liveRegion) return;
    
    // Clear previous announcement
    this.liveRegion.textContent = '';
    
    // Set priority
    this.liveRegion.setAttribute('aria-live', priority);
    
    // Add new announcement after a brief delay
    setTimeout(() => {
      this.liveRegion.textContent = message;
    }, 100);
    
    // Keep history of announcements
    this.announcements.push({
      message,
      timestamp: new Date().toISOString(),
      priority
    });
    
    // Limit announcement history
    if (this.announcements.length > 50) {
      this.announcements.shift();
    }
  }

  /**
   * Set up focus management
   */
  setupFocusManagement() {
    // Track focus changes
    document.addEventListener('focusin', (event) => {
      this.focusHistory.push({
        element: event.target,
        timestamp: Date.now()
      });
      
      // Limit focus history
      if (this.focusHistory.length > 10) {
        this.focusHistory.shift();
      }
    });
  }

  /**
   * Manage focus for voice interactions
   */
  manageFocusForVoiceState(state) {
    switch (state) {
      case 'recording':
        this.announceToScreenReader('Recording started. Speak your answer now.');
        this.focusRecordingIndicator();
        break;
        
      case 'processing':
        this.announceToScreenReader('Processing your voice answer. Please wait.');
        break;
        
      case 'completed':
        this.announceToScreenReader('Voice answer processed successfully.');
        this.focusNextElement();
        break;
        
      case 'error':
        this.announceToScreenReader('Voice system is currently down. Please try again later.', 'assertive');
        this.focusErrorRecovery();
        break;
    }
  }

  /**
   * Focus recording indicator for screen readers
   */
  focusRecordingIndicator() {
    const indicator = document.querySelector('[data-recording-indicator]');
    if (indicator) {
      indicator.focus();
    }
  }

  /**
   * Focus next logical element
   */
  focusNextElement() {
    const nextButton = document.querySelector('[data-next-action]');
    const textArea = document.querySelector('textarea');
    
    if (nextButton) {
      nextButton.focus();
    } else if (textArea) {
      textArea.focus();
    }
  }

  /**
   * Focus error recovery options
   */
  focusErrorRecovery() {
    const errorDialog = document.querySelector('[data-error-dialog]');
    if (errorDialog) {
      const firstButton = errorDialog.querySelector('button');
      if (firstButton) {
        firstButton.focus();
      }
    }
  }

  /**
   * Apply accessibility settings
   */
  applyAccessibilitySettings() {
    const root = document.documentElement;
    
    // High contrast mode
    if (this.preferences.highContrast) {
      root.classList.add('high-contrast');
    }
    
    // Large text mode
    if (this.preferences.largeText) {
      root.classList.add('large-text');
    }
    
    // Reduced motion
    if (this.preferences.reducedMotion) {
      root.classList.add('reduced-motion');
    }
    
    // Screen reader optimizations
    if (this.preferences.screenReader) {
      root.classList.add('screen-reader-active');
    }
  }

  /**
   * Update accessibility preference
   */
  updatePreference(key, value) {
    if (key in this.preferences) {
      this.preferences[key] = value;
      this.applyAccessibilitySettings();
      
      // Save to localStorage
      localStorage.setItem('voiceAccessibilityPreferences', JSON.stringify(this.preferences));
      
      this.announceToScreenReader(`${key.replace(/([A-Z])/g, ' $1').toLowerCase()} ${value ? 'enabled' : 'disabled'}`);
    }
  }

  /**
   * Load saved preferences
   */
  loadSavedPreferences() {
    try {
      const saved = localStorage.getItem('voiceAccessibilityPreferences');
      if (saved) {
        const preferences = JSON.parse(saved);
        this.preferences = { ...this.preferences, ...preferences };
        this.applyAccessibilitySettings();
      }
    } catch (error) {
      console.error('Failed to load accessibility preferences:', error);
    }
  }

  /**
   * Register keyboard shortcut callback
   */
  registerShortcutCallback(action, callback) {
    this.shortcutCallbacks.set(action, callback);
  }

  /**
   * Get accessibility status for voice controls
   */
  getVoiceAccessibilityStatus() {
    return {
      screenReaderActive: this.preferences.screenReader,
      keyboardNavigationEnabled: this.preferences.keyboardNavigation,
      visualIndicatorsEnabled: this.preferences.visualIndicators,
      audioDescriptionsEnabled: this.preferences.audioDescriptions,
      shortcuts: Array.from(this.keyboardShortcuts.entries())
    };
  }

  /**
   * Provide voice interaction guidance
   */
  provideVoiceGuidance(context) {
    const guidance = {
      'first-time': 'Welcome to voice interview mode. Press Space to start recording, R to replay questions, and M to switch modes.',
      'recording-ready': 'Ready to record. Press Space to start, or use the record button.',
      'recording-active': 'Recording in progress. Press Space or Escape to stop.',
      'processing': 'Processing your answer. Please wait.',
      'error': 'Voice system is currently down. Please try again later.',
      'mode-switch': 'Switched to voice mode. You can now use voice commands or continue with text input.'
    };
    
    const message = guidance[context] || 'Voice controls are available.';
    this.announceToScreenReader(message);
  }

  /**
   * Create accessible voice control descriptions
   */
  createVoiceControlDescriptions() {
    return {
      recordButton: {
        label: 'Record Answer',
        description: 'Click to start or stop recording your voice answer. Keyboard shortcut: Space',
        ariaLabel: 'Record voice answer, press Space key'
      },
      replayButton: {
        label: 'Replay Question',
        description: 'Click to replay the current question audio. Keyboard shortcut: R',
        ariaLabel: 'Replay question audio, press R key'
      },
      modeSwitch: {
        label: 'Switch Mode',
        description: 'Toggle between voice, text, and hybrid input modes. Keyboard shortcut: M',
        ariaLabel: 'Switch input mode, press M key'
      },
      transcript: {
        label: 'Voice Transcript',
        description: 'Shows the text version of your voice answer with confidence score',
        ariaLabel: 'Voice transcript with confidence percentage'
      }
    };
  }

  /**
   * Dispose of resources
   */
  dispose() {
    document.removeEventListener('keydown', this.handleKeyboardShortcut);
    
    if (this.liveRegion && this.liveRegion.parentNode) {
      this.liveRegion.parentNode.removeChild(this.liveRegion);
    }
    
    this.shortcutCallbacks.clear();
    this.announcements = [];
    this.focusHistory = [];
  }
}

// Export singleton instance
export default new AccessibilityManager();