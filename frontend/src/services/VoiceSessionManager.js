/**
 * VoiceSessionManager - Manages voice interview session state and persistence
 */

import VoiceAnalytics from './VoiceAnalytics';
import AccessibilityManager from './AccessibilityManager';
import NetworkQualityDetector from './NetworkQualityDetector';

class VoiceSessionManager {
  constructor() {
    this.currentSession = null;
    this.sessionHistory = [];
    this.voiceState = {
      isActive: false,
      currentMode: 'text',
      isRecording: false,
      isProcessing: false,
      lastInteraction: null,
      errorCount: 0,
      fallbackCount: 0
    };
    
    this.persistenceKey = 'voiceSessionData';
    this.stateChangeCallbacks = new Set();
    this.autoSaveInterval = null;
    
    this.initializeSessionManager();
  }

  /**
   * Initialize session manager
   */
  initializeSessionManager() {
    // Load persisted session data
    this.loadPersistedData();
    
    // Set up auto-save
    this.startAutoSave();
    
    // Handle page unload
    window.addEventListener('beforeunload', this.handlePageUnload.bind(this));
    
    // Handle visibility change (tab switching)
    document.addEventListener('visibilitychange', this.handleVisibilityChange.bind(this));
    
    console.log('Voice session manager initialized');
  }

  /**
   * Start a new voice session
   */
  async startSession(sessionId, candidateId, interviewConfig = {}) {
    try {
      // End any existing session
      if (this.currentSession) {
        await this.endSession();
      }

      // Create new session
      this.currentSession = {
        sessionId,
        candidateId,
        startTime: Date.now(),
        endTime: null,
        interviewConfig,
        voiceInteractions: [],
        modeHistory: [],
        errorHistory: [],
        currentQuestion: null,
        progress: {
          questionsAnswered: 0,
          totalQuestions: interviewConfig.totalQuestions || 10,
          voiceAnswers: 0,
          textAnswers: 0,
          hybridAnswers: 0
        },
        settings: {
          preferredMode: 'text',
          audioQuality: 'medium',
          autoFallback: true,
          saveTranscripts: true
        },
        metadata: {
          userAgent: navigator.userAgent,
          networkQuality: NetworkQualityDetector.getQuality(),
          accessibilityFeatures: AccessibilityManager.getVoiceAccessibilityStatus()
        }
      };

      // Initialize voice analytics
      VoiceAnalytics.initializeSession(sessionId, candidateId);
      
      // Start network monitoring
      NetworkQualityDetector.startMonitoring();
      
      // Reset voice state
      this.voiceState = {
        isActive: true,
        currentMode: this.currentSession.settings.preferredMode,
        isRecording: false,
        isProcessing: false,
        lastInteraction: null,
        errorCount: 0,
        fallbackCount: 0
      };

      // Save session
      this.persistSessionData();
      
      // Notify callbacks
      this.notifyStateChange('session_started', this.currentSession);
      
      console.log('Voice session started:', sessionId);
      
      return this.currentSession;
      
    } catch (error) {
      console.error('Failed to start voice session:', error);
      throw error;
    }
  }

  /**
   * End current session
   */
  async endSession() {
    if (!this.currentSession) return;

    try {
      // Update session end time
      this.currentSession.endTime = Date.now();
      
      // Calculate session duration
      const duration = this.currentSession.endTime - this.currentSession.startTime;
      this.currentSession.duration = duration;
      
      // Finalize analytics
      VoiceAnalytics.clearSession();
      
      // Stop network monitoring
      NetworkQualityDetector.stopMonitoring();
      
      // Add to session history
      this.sessionHistory.push({ ...this.currentSession });
      
      // Reset voice state
      this.voiceState.isActive = false;
      
      // Save final state
      this.persistSessionData();
      
      // Notify callbacks
      this.notifyStateChange('session_ended', this.currentSession);
      
      console.log('Voice session ended:', this.currentSession.sessionId);
      
      // Clear current session
      const endedSession = this.currentSession;
      this.currentSession = null;
      
      return endedSession;
      
    } catch (error) {
      console.error('Failed to end voice session:', error);
      throw error;
    }
  }

  /**
   * Switch voice mode
   */
  switchMode(newMode, reason = 'user_choice') {
    if (!this.currentSession) return;

    const previousMode = this.voiceState.currentMode;
    
    // Update voice state
    this.voiceState.currentMode = newMode;
    
    // Record mode change
    const modeChange = {
      timestamp: Date.now(),
      fromMode: previousMode,
      toMode: newMode,
      reason,
      questionId: this.currentSession.currentQuestion?.id
    };
    
    this.currentSession.modeHistory.push(modeChange);
    
    // Update session settings
    this.currentSession.settings.preferredMode = newMode;
    
    // Track analytics
    VoiceAnalytics.trackModeSwitch(previousMode, newMode, reason);
    
    // Persist changes
    this.persistSessionData();
    
    // Notify callbacks
    this.notifyStateChange('mode_changed', {
      previousMode,
      newMode,
      reason
    });
    
    console.log('Voice mode switched:', { previousMode, newMode, reason });
  }

  /**
   * Start voice interaction
   */
  startVoiceInteraction(questionId, questionText) {
    if (!this.currentSession) return null;

    const interaction = {
      id: this.generateInteractionId(),
      questionId,
      questionText,
      startTime: Date.now(),
      endTime: null,
      mode: this.voiceState.currentMode,
      transcript: '',
      confidence: 0,
      audioData: null,
      processingTime: 0,
      errorOccurred: false,
      fallbackUsed: false,
      editCount: 0,
      finalAnswer: ''
    };

    // Update current question
    this.currentSession.currentQuestion = {
      id: questionId,
      text: questionText,
      startTime: Date.now()
    };

    // Update voice state
    this.voiceState.lastInteraction = interaction;
    
    // Start analytics tracking
    VoiceAnalytics.startInteraction(questionId, this.voiceState.currentMode);
    
    console.log('Voice interaction started:', interaction.id);
    
    return interaction;
  }

  /**
   * End voice interaction
   */
  endVoiceInteraction(interactionId, finalAnswer, transcript = '', confidence = 0) {
    if (!this.currentSession || !this.voiceState.lastInteraction) return;

    const interaction = this.voiceState.lastInteraction;
    
    if (interaction.id !== interactionId) {
      console.warn('Interaction ID mismatch');
      return;
    }

    // Update interaction
    interaction.endTime = Date.now();
    interaction.duration = interaction.endTime - interaction.startTime;
    interaction.transcript = transcript;
    interaction.confidence = confidence;
    interaction.finalAnswer = finalAnswer;

    // Add to session interactions
    this.currentSession.voiceInteractions.push({ ...interaction });
    
    // Update progress
    this.currentSession.progress.questionsAnswered++;
    
    switch (interaction.mode) {
      case 'voice':
        this.currentSession.progress.voiceAnswers++;
        break;
      case 'text':
        this.currentSession.progress.textAnswers++;
        break;
      case 'hybrid':
        this.currentSession.progress.hybridAnswers++;
        break;
    }

    // End analytics tracking
    VoiceAnalytics.endInteraction(finalAnswer);
    
    // Clear current interaction
    this.voiceState.lastInteraction = null;
    this.currentSession.currentQuestion = null;
    
    // Persist changes
    this.persistSessionData();
    
    // Notify callbacks
    this.notifyStateChange('interaction_completed', interaction);
    
    console.log('Voice interaction ended:', interaction.id);
    
    return interaction;
  }

  /**
   * Handle voice error
   */
  handleVoiceError(error, context = {}) {
    if (!this.currentSession) return;

    const errorRecord = {
      timestamp: Date.now(),
      type: error.type || 'unknown',
      message: error.message || 'Unknown error',
      context,
      questionId: this.currentSession.currentQuestion?.id,
      interactionId: this.voiceState.lastInteraction?.id,
      networkQuality: NetworkQualityDetector.getQuality()
    };

    // Add to error history
    this.currentSession.errorHistory.push(errorRecord);
    
    // Update voice state
    this.voiceState.errorCount++;
    
    // Track analytics
    VoiceAnalytics.trackError(error.type, error.message, context);
    
    // Check for auto-fallback
    if (this.shouldAutoFallback()) {
      this.handleAutoFallback('error_threshold_exceeded');
    }
    
    // Persist changes
    this.persistSessionData();
    
    // Notify callbacks
    this.notifyStateChange('error_occurred', errorRecord);
    
    console.log('Voice error handled:', errorRecord);
  }

  /**
   * Handle fallback to text mode
   */
  handleFallback(reason = 'user_choice') {
    if (!this.currentSession) return;

    // Update voice state
    this.voiceState.fallbackCount++;
    
    // Track analytics
    VoiceAnalytics.trackFallback(reason);
    
    // Switch to text mode
    this.switchMode('text', reason);
    
    console.log('Fallback to text mode:', reason);
  }

  /**
   * Check if auto-fallback should occur
   */
  shouldAutoFallback() {
    if (!this.currentSession || !this.currentSession.settings.autoFallback) {
      return false;
    }

    // Fallback if too many errors
    if (this.voiceState.errorCount >= 3) {
      return true;
    }

    // Fallback if network quality is poor
    const networkQuality = NetworkQualityDetector.getQuality();
    if (networkQuality.quality === 'poor') {
      return true;
    }

    return false;
  }

  /**
   * Handle auto-fallback
   */
  handleAutoFallback(reason) {
    console.log('Auto-fallback triggered:', reason);
    
    // Announce to screen readers
    AccessibilityManager.announceToScreenReader(
      'Voice system automatically switched to text mode due to technical issues.',
      'assertive'
    );
    
    this.handleFallback(reason);
  }

  /**
   * Update session settings
   */
  updateSettings(newSettings) {
    if (!this.currentSession) return;

    this.currentSession.settings = {
      ...this.currentSession.settings,
      ...newSettings
    };

    // Persist changes
    this.persistSessionData();
    
    // Notify callbacks
    this.notifyStateChange('settings_updated', this.currentSession.settings);
    
    console.log('Session settings updated:', newSettings);
  }

  /**
   * Get current session state
   */
  getSessionState() {
    return {
      session: this.currentSession,
      voiceState: { ...this.voiceState },
      networkQuality: NetworkQualityDetector.getQuality(),
      analytics: VoiceAnalytics.getAnalyticsReport()
    };
  }

  /**
   * Get session progress
   */
  getProgress() {
    if (!this.currentSession) return null;

    const progress = this.currentSession.progress;
    const total = progress.questionsAnswered;
    
    return {
      ...progress,
      completionPercentage: total > 0 ? (progress.questionsAnswered / progress.totalQuestions) * 100 : 0,
      voiceUsagePercentage: total > 0 ? (progress.voiceAnswers / total) * 100 : 0,
      errorRate: this.voiceState.errorCount / Math.max(1, total),
      fallbackRate: this.voiceState.fallbackCount / Math.max(1, total)
    };
  }

  /**
   * Recover session from failure
   */
  async recoverSession(sessionId) {
    try {
      // Load persisted data
      this.loadPersistedData();
      
      // Find session in history or current
      let sessionToRecover = null;
      
      if (this.currentSession && this.currentSession.sessionId === sessionId) {
        sessionToRecover = this.currentSession;
      } else {
        sessionToRecover = this.sessionHistory.find(s => s.sessionId === sessionId);
      }
      
      if (!sessionToRecover) {
        throw new Error('Session not found for recovery');
      }
      
      // Restore session state
      this.currentSession = { ...sessionToRecover };
      this.currentSession.recovered = true;
      this.currentSession.recoveryTime = Date.now();
      
      // Restore voice state
      this.voiceState.isActive = true;
      this.voiceState.currentMode = this.currentSession.settings.preferredMode;
      
      // Reinitialize services
      VoiceAnalytics.initializeSession(sessionId, this.currentSession.candidateId);
      NetworkQualityDetector.startMonitoring();
      
      // Notify callbacks
      this.notifyStateChange('session_recovered', this.currentSession);
      
      console.log('Session recovered successfully:', sessionId);
      
      return this.currentSession;
      
    } catch (error) {
      console.error('Failed to recover session:', error);
      throw error;
    }
  }

  /**
   * Generate unique interaction ID
   */
  generateInteractionId() {
    return `interaction_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * Persist session data to localStorage
   */
  persistSessionData() {
    try {
      const dataToSave = {
        currentSession: this.currentSession,
        sessionHistory: this.sessionHistory.slice(-10), // Keep last 10 sessions
        voiceState: this.voiceState,
        timestamp: Date.now()
      };
      
      localStorage.setItem(this.persistenceKey, JSON.stringify(dataToSave));
    } catch (error) {
      console.error('Failed to persist session data:', error);
    }
  }

  /**
   * Load persisted session data
   */
  loadPersistedData() {
    try {
      const savedData = localStorage.getItem(this.persistenceKey);
      if (savedData) {
        const parsed = JSON.parse(savedData);
        
        // Only restore if data is recent (within 24 hours)
        const dataAge = Date.now() - parsed.timestamp;
        if (dataAge < 24 * 60 * 60 * 1000) {
          this.currentSession = parsed.currentSession;
          this.sessionHistory = parsed.sessionHistory || [];
          this.voiceState = { ...this.voiceState, ...parsed.voiceState };
          
          console.log('Session data loaded from persistence');
        } else {
          console.log('Persisted session data too old, starting fresh');
          this.clearPersistedData();
        }
      }
    } catch (error) {
      console.error('Failed to load persisted session data:', error);
      this.clearPersistedData();
    }
  }

  /**
   * Clear persisted session data
   */
  clearPersistedData() {
    try {
      localStorage.removeItem(this.persistenceKey);
      console.log('Persisted session data cleared');
    } catch (error) {
      console.error('Failed to clear persisted session data:', error);
    }
  }

  /**
   * Start auto-save interval
   */
  startAutoSave(interval = 30000) {
    if (this.autoSaveInterval) {
      clearInterval(this.autoSaveInterval);
    }
    
    this.autoSaveInterval = setInterval(() => {
      if (this.currentSession) {
        this.persistSessionData();
      }
    }, interval);
  }

  /**
   * Handle page unload
   */
  handlePageUnload() {
    // Save current state
    this.persistSessionData();
    
    // End session gracefully
    if (this.currentSession) {
      this.endSession().catch(console.error);
    }
  }

  /**
   * Handle visibility change (tab switching)
   */
  handleVisibilityChange() {
    if (document.hidden) {
      // Tab became hidden - pause voice features
      this.voiceState.isRecording = false;
      this.persistSessionData();
    } else {
      // Tab became visible - resume if needed
      if (this.currentSession) {
        // Check if session is still valid
        const sessionAge = Date.now() - this.currentSession.startTime;
        if (sessionAge > 4 * 60 * 60 * 1000) { // 4 hours
          console.log('Session too old, ending automatically');
          this.endSession().catch(console.error);
        }
      }
    }
  }

  /**
   * Register state change callback
   */
  onStateChange(callback) {
    this.stateChangeCallbacks.add(callback);
    
    // Return unsubscribe function
    return () => {
      this.stateChangeCallbacks.delete(callback);
    };
  }

  /**
   * Notify state change callbacks
   */
  notifyStateChange(eventType, data) {
    this.stateChangeCallbacks.forEach(callback => {
      try {
        callback(eventType, data);
      } catch (error) {
        console.error('Error in state change callback:', error);
      }
    });
  }

  /**
   * Export session data
   */
  exportSessionData() {
    return {
      currentSession: this.currentSession,
      sessionHistory: this.sessionHistory,
      voiceState: this.voiceState,
      analytics: VoiceAnalytics.exportData(),
      networkQuality: NetworkQualityDetector.exportQualityData(),
      exportTime: Date.now()
    };
  }

  /**
   * Get session statistics
   */
  getSessionStatistics() {
    if (!this.currentSession) return null;

    const session = this.currentSession;
    const interactions = session.voiceInteractions;
    
    return {
      sessionDuration: Date.now() - session.startTime,
      totalInteractions: interactions.length,
      averageInteractionDuration: interactions.length > 0 
        ? interactions.reduce((sum, i) => sum + (i.duration || 0), 0) / interactions.length 
        : 0,
      averageConfidence: interactions.length > 0
        ? interactions.reduce((sum, i) => sum + (i.confidence || 0), 0) / interactions.length
        : 0,
      modeUsage: {
        voice: session.progress.voiceAnswers,
        text: session.progress.textAnswers,
        hybrid: session.progress.hybridAnswers
      },
      errorRate: this.voiceState.errorCount / Math.max(1, interactions.length),
      fallbackRate: this.voiceState.fallbackCount / Math.max(1, interactions.length),
      networkQuality: NetworkQualityDetector.getQuality()
    };
  }

  /**
   * Dispose of resources
   */
  dispose() {
    // End current session
    if (this.currentSession) {
      this.endSession().catch(console.error);
    }
    
    // Clear intervals
    if (this.autoSaveInterval) {
      clearInterval(this.autoSaveInterval);
    }
    
    // Remove event listeners
    window.removeEventListener('beforeunload', this.handlePageUnload);
    document.removeEventListener('visibilitychange', this.handleVisibilityChange);
    
    // Clear callbacks
    this.stateChangeCallbacks.clear();
    
    // Stop services
    NetworkQualityDetector.stopMonitoring();
    
    console.log('Voice session manager disposed');
  }
}

// Export singleton instance
export default new VoiceSessionManager();