/**
 * NetworkQualityDetector - Monitors network quality for voice services
 */

class NetworkQualityDetector {
  constructor() {
    this.quality = 'unknown';
    this.metrics = {
      latency: 0,
      bandwidth: 0,
      packetLoss: 0,
      jitter: 0
    };
    
    this.callbacks = new Set();
    this.isMonitoring = false;
    this.monitoringInterval = null;
    
    this.initializeDetection();
  }

  /**
   * Initialize network quality detection
   */
  initializeDetection() {
    // Check for Network Information API support
    if ('connection' in navigator) {
      this.connection = navigator.connection;
      this.connection.addEventListener('change', this.handleConnectionChange.bind(this));
      this.updateFromConnectionAPI();
    }

    // Perform initial quality test
    this.performQualityTest();
  }

  /**
   * Handle connection change events
   */
  handleConnectionChange() {
    this.updateFromConnectionAPI();
    this.performQualityTest();
    this.notifyCallbacks();
  }

  /**
   * Update quality from Connection API
   */
  updateFromConnectionAPI() {
    if (!this.connection) return;

    const effectiveType = this.connection.effectiveType;
    const downlink = this.connection.downlink;
    const rtt = this.connection.rtt;

    // Update metrics
    this.metrics.latency = rtt || 0;
    this.metrics.bandwidth = downlink || 0;

    // Determine quality based on connection type
    switch (effectiveType) {
      case '4g':
        this.quality = downlink > 10 ? 'excellent' : 'good';
        break;
      case '3g':
        this.quality = 'fair';
        break;
      case '2g':
      case 'slow-2g':
        this.quality = 'poor';
        break;
      default:
        this.quality = 'unknown';
    }

    console.log('Network quality updated from Connection API:', {
      quality: this.quality,
      effectiveType,
      downlink,
      rtt
    });
  }

  /**
   * Perform active network quality test
   */
  async performQualityTest() {
    try {
      const startTime = performance.now();
      
      // Test with a small image request
      const testUrl = '/api/health'; // Use existing health endpoint
      const response = await fetch(testUrl, {
        method: 'GET',
        cache: 'no-cache'
      });

      const endTime = performance.now();
      const latency = endTime - startTime;

      if (response.ok) {
        this.metrics.latency = latency;
        
        // Determine quality based on latency
        if (latency < 100) {
          this.quality = 'excellent';
        } else if (latency < 300) {
          this.quality = 'good';
        } else if (latency < 1000) {
          this.quality = 'fair';
        } else {
          this.quality = 'poor';
        }
      } else {
        this.quality = 'poor';
      }

      console.log('Network quality test completed:', {
        quality: this.quality,
        latency: latency.toFixed(2) + 'ms'
      });

    } catch (error) {
      console.error('Network quality test failed:', error);
      this.quality = 'poor';
      this.metrics.latency = 9999;
    }
  }

  /**
   * Start continuous monitoring
   */
  startMonitoring(interval = 30000) {
    if (this.isMonitoring) return;

    this.isMonitoring = true;
    this.monitoringInterval = setInterval(() => {
      this.performQualityTest().then(() => {
        this.notifyCallbacks();
      });
    }, interval);

    console.log('Network quality monitoring started');
  }

  /**
   * Stop continuous monitoring
   */
  stopMonitoring() {
    if (!this.isMonitoring) return;

    this.isMonitoring = false;
    if (this.monitoringInterval) {
      clearInterval(this.monitoringInterval);
      this.monitoringInterval = null;
    }

    console.log('Network quality monitoring stopped');
  }

  /**
   * Get current network quality
   */
  getQuality() {
    return {
      quality: this.quality,
      metrics: { ...this.metrics },
      timestamp: Date.now()
    };
  }

  /**
   * Check if quality is sufficient for voice
   */
  isVoiceQualitySufficient() {
    return ['excellent', 'good'].includes(this.quality);
  }

  /**
   * Get recommended voice settings based on quality
   */
  getRecommendedVoiceSettings() {
    switch (this.quality) {
      case 'excellent':
        return {
          audioQuality: 'high',
          compressionLevel: 'low',
          bufferSize: 4096,
          sampleRate: 44100
        };
      
      case 'good':
        return {
          audioQuality: 'medium',
          compressionLevel: 'medium',
          bufferSize: 2048,
          sampleRate: 22050
        };
      
      case 'fair':
        return {
          audioQuality: 'low',
          compressionLevel: 'high',
          bufferSize: 1024,
          sampleRate: 16000
        };
      
      case 'poor':
      default:
        return {
          audioQuality: 'lowest',
          compressionLevel: 'maximum',
          bufferSize: 512,
          sampleRate: 8000,
          recommendTextMode: true
        };
    }
  }

  /**
   * Get quality-specific error messages
   */
  getQualityMessage() {
    const messages = {
      excellent: 'Network quality is excellent. Voice features should work perfectly.',
      good: 'Network quality is good. Voice features should work well.',
      fair: 'Network quality is fair. Voice features may experience some delays.',
      poor: 'Network quality is poor. Consider using text mode for better reliability.',
      unknown: 'Network quality is unknown. Voice features may be unreliable.'
    };

    return messages[this.quality] || messages.unknown;
  }

  /**
   * Get troubleshooting suggestions based on quality
   */
  getTroubleshootingSuggestions() {
    const suggestions = {
      excellent: [
        'Your network is performing optimally',
        'All voice features should work smoothly'
      ],
      
      good: [
        'Your network is performing well',
        'Voice features should work with minimal delays'
      ],
      
      fair: [
        'Try moving closer to your WiFi router',
        'Close other applications using internet',
        'Consider switching to a wired connection'
      ],
      
      poor: [
        'Check your internet connection',
        'Try restarting your router',
        'Close bandwidth-heavy applications',
        'Consider using text mode instead',
        'Switch to a more stable network if available'
      ],
      
      unknown: [
        'Check your internet connection',
        'Try refreshing the page',
        'Ensure you have a stable network connection'
      ]
    };

    return suggestions[this.quality] || suggestions.unknown;
  }

  /**
   * Register callback for quality changes
   */
  onQualityChange(callback) {
    this.callbacks.add(callback);
    
    // Return unsubscribe function
    return () => {
      this.callbacks.delete(callback);
    };
  }

  /**
   * Notify all registered callbacks
   */
  notifyCallbacks() {
    const qualityData = this.getQuality();
    this.callbacks.forEach(callback => {
      try {
        callback(qualityData);
      } catch (error) {
        console.error('Error in network quality callback:', error);
      }
    });
  }

  /**
   * Test voice service connectivity
   */
  async testVoiceServiceConnectivity() {
    try {
      const startTime = performance.now();
      
      // Test STT service
      const sttResponse = await fetch('/api/voice/test-stt', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ test: true })
      });

      const sttTime = performance.now() - startTime;

      // Test TTS service
      const ttsStartTime = performance.now();
      const ttsResponse = await fetch('/api/voice/test-tts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: 'test', test: true })
      });

      const ttsTime = performance.now() - ttsStartTime;

      return {
        stt: {
          available: sttResponse.ok,
          latency: sttTime,
          status: sttResponse.status
        },
        tts: {
          available: ttsResponse.ok,
          latency: ttsTime,
          status: ttsResponse.status
        },
        overall: sttResponse.ok && ttsResponse.ok
      };

    } catch (error) {
      console.error('Voice service connectivity test failed:', error);
      return {
        stt: { available: false, latency: 9999, error: error.message },
        tts: { available: false, latency: 9999, error: error.message },
        overall: false
      };
    }
  }

  /**
   * Get adaptive quality recommendations
   */
  getAdaptiveRecommendations() {
    const quality = this.getQuality();
    const settings = this.getRecommendedVoiceSettings();
    const message = this.getQualityMessage();
    const suggestions = this.getTroubleshootingSuggestions();

    return {
      quality: quality.quality,
      metrics: quality.metrics,
      settings,
      message,
      suggestions,
      shouldUseVoice: this.isVoiceQualitySufficient(),
      timestamp: quality.timestamp
    };
  }

  /**
   * Export quality data for analytics
   */
  exportQualityData() {
    return {
      current_quality: this.quality,
      metrics: { ...this.metrics },
      connection_info: this.connection ? {
        effective_type: this.connection.effectiveType,
        downlink: this.connection.downlink,
        rtt: this.connection.rtt,
        save_data: this.connection.saveData
      } : null,
      timestamp: Date.now(),
      user_agent: navigator.userAgent
    };
  }

  /**
   * Dispose of resources
   */
  dispose() {
    this.stopMonitoring();
    
    if (this.connection) {
      this.connection.removeEventListener('change', this.handleConnectionChange);
    }
    
    this.callbacks.clear();
  }
}

// Export singleton instance
export default new NetworkQualityDetector();