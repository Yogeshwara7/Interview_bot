/**
 * VoiceErrorHandler - Simple error handling for voice features
 */

class VoiceErrorHandler {
  constructor() {
    this.errorHistory = [];
  }

  /**
   * Handle any voice error - simply show system down message
   */
  handleError(errorType, error, context = {}) {
    const errorInfo = {
      type: errorType,
      message: error.message || error,
      timestamp: new Date().toISOString(),
      context,
      recovered: false
    };

    // Add to error history
    this.errorHistory.push(errorInfo);

    // Log error for debugging
    console.error(`Voice Error [${errorType}]:`, error, context);

    // Always return system down message
    return {
      message: 'Voice system is currently down. Please try again later.',
      severity: 'high',
      isSystemDown: true,
      errorInfo
    };
  }

  /**
   * Get error statistics
   */
  getErrorStats() {
    const stats = {
      total: this.errorHistory.length,
      byType: {}
    };

    this.errorHistory.forEach(error => {
      stats.byType[error.type] = (stats.byType[error.type] || 0) + 1;
    });

    return stats;
  }

  /**
   * Clear error history
   */
  clearHistory() {
    this.errorHistory = [];
  }
}

// Export singleton instance
export default new VoiceErrorHandler();