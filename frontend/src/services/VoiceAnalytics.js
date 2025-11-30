/**
 * VoiceAnalytics - Tracks and analyzes voice interaction metrics
 */

class VoiceAnalytics {
  constructor() {
    this.sessionId = null;
    this.interactions = [];
    this.metrics = {
      totalRecordings: 0,
      totalRecordingTime: 0,
      averageConfidence: 0,
      modeUsage: {
        voice: 0,
        text: 0,
        hybrid: 0
      },
      errorCount: 0,
      fallbackCount: 0,
      replayCount: 0,
      qualityMetrics: {
        audioLevels: [],
        recognitionAccuracy: [],
        processingTimes: []
      }
    };
    
    this.currentInteraction = null;
    this.startTime = null;
  }

  /**
   * Initialize analytics for a new session
   */
  initializeSession(sessionId, candidateId) {
    this.sessionId = sessionId;
    this.candidateId = candidateId;
    this.startTime = Date.now();
    
    // Load existing metrics if available
    this.loadSessionMetrics();
    
    console.log('Voice analytics initialized for session:', sessionId);
  }

  /**
   * Start tracking a new voice interaction
   */
  startInteraction(questionId, mode = 'voice') {
    this.currentInteraction = {
      id: this.generateInteractionId(),
      questionId,
      mode,
      startTime: Date.now(),
      endTime: null,
      duration: 0,
      recordingDuration: 0,
      transcript: '',
      confidence: 0,
      audioQuality: {
        averageLevel: 0,
        peakLevel: 0,
        noiseLevel: 0
      },
      processingTime: 0,
      errorOccurred: false,
      errorType: null,
      fallbackUsed: false,
      replayCount: 0,
      editCount: 0,
      finalAnswer: ''
    };
    
    // Update mode usage
    this.metrics.modeUsage[mode]++;
    
    console.log('Started voice interaction:', this.currentInteraction.id);
  }

  /**
   * Track recording start
   */
  trackRecordingStart() {
    if (!this.currentInteraction) return;
    
    this.currentInteraction.recordingStartTime = Date.now();
    this.metrics.totalRecordings++;
    
    console.log('Recording started for interaction:', this.currentInteraction.id);
  }

  /**
   * Track recording end
   */
  trackRecordingEnd() {
    if (!this.currentInteraction || !this.currentInteraction.recordingStartTime) return;
    
    const recordingDuration = Date.now() - this.currentInteraction.recordingStartTime;
    this.currentInteraction.recordingDuration = recordingDuration;
    this.metrics.totalRecordingTime += recordingDuration;
    
    console.log('Recording ended, duration:', recordingDuration + 'ms');
  }

  /**
   * Track audio level during recording
   */
  trackAudioLevel(level) {
    if (!this.currentInteraction) return;
    
    if (!this.currentInteraction.audioLevels) {
      this.currentInteraction.audioLevels = [];
    }
    
    this.currentInteraction.audioLevels.push({
      level,
      timestamp: Date.now()
    });
    
    // Update quality metrics
    this.metrics.qualityMetrics.audioLevels.push(level);
    
    // Update interaction audio quality
    const levels = this.currentInteraction.audioLevels.map(l => l.level);
    this.currentInteraction.audioQuality.averageLevel = levels.reduce((a, b) => a + b, 0) / levels.length;
    this.currentInteraction.audioQuality.peakLevel = Math.max(...levels);
  }

  /**
   * Track transcription result
   */
  trackTranscription(transcript, confidence, processingTime) {
    if (!this.currentInteraction) return;
    
    this.currentInteraction.transcript = transcript;
    this.currentInteraction.confidence = confidence;
    this.currentInteraction.processingTime = processingTime;
    
    // Update global metrics
    this.metrics.qualityMetrics.recognitionAccuracy.push(confidence);
    this.metrics.qualityMetrics.processingTimes.push(processingTime);
    
    // Calculate average confidence
    const confidenceScores = this.metrics.qualityMetrics.recognitionAccuracy;
    this.metrics.averageConfidence = confidenceScores.reduce((a, b) => a + b, 0) / confidenceScores.length;
    
    console.log('Transcription tracked:', { transcript: transcript.substring(0, 50), confidence, processingTime });
  }

  /**
   * Track voice error
   */
  trackError(errorType, errorMessage, context = {}) {
    if (!this.currentInteraction) return;
    
    this.currentInteraction.errorOccurred = true;
    this.currentInteraction.errorType = errorType;
    this.currentInteraction.errorMessage = errorMessage;
    this.currentInteraction.errorContext = context;
    
    this.metrics.errorCount++;
    
    console.log('Voice error tracked:', { errorType, errorMessage });
  }

  /**
   * Track fallback to text mode\n   */\n  trackFallback(reason) {\n    if (!this.currentInteraction) return;\n    \n    this.currentInteraction.fallbackUsed = true;\n    this.currentInteraction.fallbackReason = reason;\n    \n    this.metrics.fallbackCount++;\n    \n    console.log('Fallback tracked:', reason);\n  }\n\n  /**\n   * Track question replay\n   */\n  trackReplay() {\n    if (!this.currentInteraction) return;\n    \n    this.currentInteraction.replayCount++;\n    this.metrics.replayCount++;\n    \n    console.log('Question replay tracked');\n  }\n\n  /**\n   * Track transcript editing\n   */\n  trackEdit(originalText, editedText) {\n    if (!this.currentInteraction) return;\n    \n    this.currentInteraction.editCount++;\n    this.currentInteraction.originalTranscript = originalText;\n    this.currentInteraction.editedTranscript = editedText;\n    \n    // Calculate edit distance for accuracy metrics\n    const editDistance = this.calculateEditDistance(originalText, editedText);\n    this.currentInteraction.editDistance = editDistance;\n    \n    console.log('Transcript edit tracked:', { editDistance, editCount: this.currentInteraction.editCount });\n  }\n\n  /**\n   * Track mode switch\n   */\n  trackModeSwitch(fromMode, toMode, reason = 'user_choice') {\n    const switchEvent = {\n      timestamp: Date.now(),\n      fromMode,\n      toMode,\n      reason,\n      interactionId: this.currentInteraction?.id\n    };\n    \n    if (!this.metrics.modeSwitches) {\n      this.metrics.modeSwitches = [];\n    }\n    \n    this.metrics.modeSwitches.push(switchEvent);\n    \n    console.log('Mode switch tracked:', switchEvent);\n  }\n\n  /**\n   * End current interaction\n   */\n  endInteraction(finalAnswer) {\n    if (!this.currentInteraction) return;\n    \n    this.currentInteraction.endTime = Date.now();\n    this.currentInteraction.duration = this.currentInteraction.endTime - this.currentInteraction.startTime;\n    this.currentInteraction.finalAnswer = finalAnswer;\n    \n    // Calculate interaction quality score\n    this.currentInteraction.qualityScore = this.calculateQualityScore(this.currentInteraction);\n    \n    // Add to interactions history\n    this.interactions.push({ ...this.currentInteraction });\n    \n    console.log('Interaction ended:', {\n      id: this.currentInteraction.id,\n      duration: this.currentInteraction.duration,\n      qualityScore: this.currentInteraction.qualityScore\n    });\n    \n    // Save metrics\n    this.saveSessionMetrics();\n    \n    this.currentInteraction = null;\n  }\n\n  /**\n   * Calculate quality score for an interaction\n   */\n  calculateQualityScore(interaction) {\n    let score = 0;\n    let factors = 0;\n    \n    // Confidence score (40% weight)\n    if (interaction.confidence > 0) {\n      score += interaction.confidence * 0.4;\n      factors += 0.4;\n    }\n    \n    // Audio quality (20% weight)\n    if (interaction.audioQuality.averageLevel > 0) {\n      const audioScore = Math.min(interaction.audioQuality.averageLevel * 2, 1); // Normalize to 0-1\n      score += audioScore * 0.2;\n      factors += 0.2;\n    }\n    \n    // Processing time (20% weight) - faster is better\n    if (interaction.processingTime > 0) {\n      const timeScore = Math.max(0, 1 - (interaction.processingTime / 5000)); // 5s = 0 score\n      score += timeScore * 0.2;\n      factors += 0.2;\n    }\n    \n    // Error penalty (10% weight)\n    if (!interaction.errorOccurred) {\n      score += 0.1;\n      factors += 0.1;\n    }\n    \n    // Edit penalty (10% weight) - fewer edits is better\n    const editScore = Math.max(0, 1 - (interaction.editCount * 0.2));\n    score += editScore * 0.1;\n    factors += 0.1;\n    \n    return factors > 0 ? score / factors : 0;\n  }\n\n  /**\n   * Calculate edit distance between two strings\n   */\n  calculateEditDistance(str1, str2) {\n    const matrix = [];\n    \n    for (let i = 0; i <= str2.length; i++) {\n      matrix[i] = [i];\n    }\n    \n    for (let j = 0; j <= str1.length; j++) {\n      matrix[0][j] = j;\n    }\n    \n    for (let i = 1; i <= str2.length; i++) {\n      for (let j = 1; j <= str1.length; j++) {\n        if (str2.charAt(i - 1) === str1.charAt(j - 1)) {\n          matrix[i][j] = matrix[i - 1][j - 1];\n        } else {\n          matrix[i][j] = Math.min(\n            matrix[i - 1][j - 1] + 1,\n            matrix[i][j - 1] + 1,\n            matrix[i - 1][j] + 1\n          );\n        }\n      }\n    }\n    \n    return matrix[str2.length][str1.length];\n  }\n\n  /**\n   * Generate unique interaction ID\n   */\n  generateInteractionId() {\n    return `voice_${this.sessionId}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;\n  }\n\n  /**\n   * Get comprehensive analytics report\n   */\n  getAnalyticsReport() {\n    const totalInteractions = this.interactions.length;\n    const completedInteractions = this.interactions.filter(i => i.endTime).length;\n    \n    return {\n      session: {\n        id: this.sessionId,\n        candidateId: this.candidateId,\n        startTime: this.startTime,\n        duration: Date.now() - this.startTime,\n        totalInteractions,\n        completedInteractions\n      },\n      \n      usage: {\n        totalRecordings: this.metrics.totalRecordings,\n        totalRecordingTime: this.metrics.totalRecordingTime,\n        averageRecordingTime: this.metrics.totalRecordings > 0 ? \n          this.metrics.totalRecordingTime / this.metrics.totalRecordings : 0,\n        modeUsage: { ...this.metrics.modeUsage },\n        modeSwitches: this.metrics.modeSwitches || []\n      },\n      \n      quality: {\n        averageConfidence: this.metrics.averageConfidence,\n        averageQualityScore: this.calculateAverageQualityScore(),\n        audioQuality: this.getAudioQualityStats(),\n        recognitionAccuracy: this.getRecognitionStats(),\n        processingPerformance: this.getProcessingStats()\n      },\n      \n      reliability: {\n        errorRate: totalInteractions > 0 ? this.metrics.errorCount / totalInteractions : 0,\n        fallbackRate: totalInteractions > 0 ? this.metrics.fallbackCount / totalInteractions : 0,\n        successRate: this.calculateSuccessRate(),\n        errorBreakdown: this.getErrorBreakdown()\n      },\n      \n      engagement: {\n        replayCount: this.metrics.replayCount,\n        averageReplaysPerQuestion: totalInteractions > 0 ? \n          this.metrics.replayCount / totalInteractions : 0,\n        editRate: this.calculateEditRate(),\n        averageEditsPerInteraction: this.calculateAverageEdits()\n      },\n      \n      interactions: this.interactions.map(i => ({\n        id: i.id,\n        questionId: i.questionId,\n        mode: i.mode,\n        duration: i.duration,\n        confidence: i.confidence,\n        qualityScore: i.qualityScore,\n        errorOccurred: i.errorOccurred,\n        fallbackUsed: i.fallbackUsed\n      }))\n    };\n  }\n\n  /**\n   * Calculate average quality score\n   */\n  calculateAverageQualityScore() {\n    const scores = this.interactions\n      .filter(i => i.qualityScore !== undefined)\n      .map(i => i.qualityScore);\n    \n    return scores.length > 0 ? scores.reduce((a, b) => a + b, 0) / scores.length : 0;\n  }\n\n  /**\n   * Get audio quality statistics\n   */\n  getAudioQualityStats() {\n    const levels = this.metrics.qualityMetrics.audioLevels;\n    \n    if (levels.length === 0) {\n      return { average: 0, peak: 0, consistency: 0 };\n    }\n    \n    const average = levels.reduce((a, b) => a + b, 0) / levels.length;\n    const peak = Math.max(...levels);\n    \n    // Calculate consistency (lower standard deviation = higher consistency)\n    const variance = levels.reduce((acc, level) => acc + Math.pow(level - average, 2), 0) / levels.length;\n    const consistency = Math.max(0, 1 - Math.sqrt(variance));\n    \n    return { average, peak, consistency };\n  }\n\n  /**\n   * Get recognition accuracy statistics\n   */\n  getRecognitionStats() {\n    const accuracies = this.metrics.qualityMetrics.recognitionAccuracy;\n    \n    if (accuracies.length === 0) {\n      return { average: 0, distribution: {} };\n    }\n    \n    const average = accuracies.reduce((a, b) => a + b, 0) / accuracies.length;\n    \n    // Distribution by confidence ranges\n    const distribution = {\n      high: accuracies.filter(a => a >= 0.8).length,\n      medium: accuracies.filter(a => a >= 0.6 && a < 0.8).length,\n      low: accuracies.filter(a => a < 0.6).length\n    };\n    \n    return { average, distribution };\n  }\n\n  /**\n   * Get processing performance statistics\n   */\n  getProcessingStats() {\n    const times = this.metrics.qualityMetrics.processingTimes;\n    \n    if (times.length === 0) {\n      return { average: 0, p95: 0, p99: 0 };\n    }\n    \n    const sorted = [...times].sort((a, b) => a - b);\n    const average = times.reduce((a, b) => a + b, 0) / times.length;\n    const p95 = sorted[Math.floor(sorted.length * 0.95)];\n    const p99 = sorted[Math.floor(sorted.length * 0.99)];\n    \n    return { average, p95, p99 };\n  }\n\n  /**\n   * Calculate success rate\n   */\n  calculateSuccessRate() {\n    const totalInteractions = this.interactions.length;\n    if (totalInteractions === 0) return 0;\n    \n    const successfulInteractions = this.interactions.filter(i => \n      !i.errorOccurred && i.confidence > 0.5\n    ).length;\n    \n    return successfulInteractions / totalInteractions;\n  }\n\n  /**\n   * Get error breakdown\n   */\n  getErrorBreakdown() {\n    const errors = this.interactions\n      .filter(i => i.errorOccurred)\n      .reduce((acc, i) => {\n        const type = i.errorType || 'unknown';\n        acc[type] = (acc[type] || 0) + 1;\n        return acc;\n      }, {});\n    \n    return errors;\n  }\n\n  /**\n   * Calculate edit rate\n   */\n  calculateEditRate() {\n    const totalInteractions = this.interactions.length;\n    if (totalInteractions === 0) return 0;\n    \n    const editedInteractions = this.interactions.filter(i => i.editCount > 0).length;\n    return editedInteractions / totalInteractions;\n  }\n\n  /**\n   * Calculate average edits per interaction\n   */\n  calculateAverageEdits() {\n    const totalInteractions = this.interactions.length;\n    if (totalInteractions === 0) return 0;\n    \n    const totalEdits = this.interactions.reduce((sum, i) => sum + (i.editCount || 0), 0);\n    return totalEdits / totalInteractions;\n  }\n\n  /**\n   * Save metrics to localStorage\n   */\n  saveSessionMetrics() {\n    try {\n      const data = {\n        sessionId: this.sessionId,\n        metrics: this.metrics,\n        interactions: this.interactions,\n        timestamp: Date.now()\n      };\n      \n      localStorage.setItem(`voiceAnalytics_${this.sessionId}`, JSON.stringify(data));\n    } catch (error) {\n      console.error('Failed to save voice analytics:', error);\n    }\n  }\n\n  /**\n   * Load metrics from localStorage\n   */\n  loadSessionMetrics() {\n    try {\n      const data = localStorage.getItem(`voiceAnalytics_${this.sessionId}`);\n      if (data) {\n        const parsed = JSON.parse(data);\n        this.metrics = { ...this.metrics, ...parsed.metrics };\n        this.interactions = parsed.interactions || [];\n      }\n    } catch (error) {\n      console.error('Failed to load voice analytics:', error);\n    }\n  }\n\n  /**\n   * Export analytics data\n   */\n  exportData() {\n    return {\n      report: this.getAnalyticsReport(),\n      rawData: {\n        metrics: this.metrics,\n        interactions: this.interactions\n      },\n      exportTime: new Date().toISOString()\n    };\n  }\n\n  /**\n   * Clear session data\n   */\n  clearSession() {\n    try {\n      localStorage.removeItem(`voiceAnalytics_${this.sessionId}`);\n    } catch (error) {\n      console.error('Failed to clear voice analytics:', error);\n    }\n    \n    this.interactions = [];\n    this.metrics = {\n      totalRecordings: 0,\n      totalRecordingTime: 0,\n      averageConfidence: 0,\n      modeUsage: { voice: 0, text: 0, hybrid: 0 },\n      errorCount: 0,\n      fallbackCount: 0,\n      replayCount: 0,\n      qualityMetrics: {\n        audioLevels: [],\n        recognitionAccuracy: [],\n        processingTimes: []\n      }\n    };\n    this.currentInteraction = null;\n  }\n}\n\n// Export singleton instance\nexport default new VoiceAnalytics();"