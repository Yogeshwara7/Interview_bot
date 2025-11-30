/**
 * AudioManager - Handles Web Audio API operations for voice interviews
 */

class AudioManager {
  constructor() {
    this.mediaRecorder = null;
    this.audioStream = null;
    this.audioContext = null;
    this.analyser = null;
    this.audioChunks = [];
    this.isRecording = false;
    this.isPlaying = false;
    this.currentAudio = null;
    this.audioLevel = 0;
    this.permissionsGranted = false;
    
    // Configuration
    this.config = {
      sampleRate: 16000,
      channels: 1,
      mimeType: 'audio/webm;codecs=opus',
      audioBitsPerSecond: 128000,
      maxRecordingTime: 300000, // 5 minutes
      silenceThreshold: 0.01,
      silenceTimeout: 3000 // 3 seconds of silence to auto-stop
    };
    
    // Event listeners
    this.eventListeners = {
      onRecordingStart: null,
      onRecordingStop: null,
      onAudioLevel: null,
      onPlaybackStart: null,
      onPlaybackEnd: null,
      onError: null,
      onPermissionGranted: null,
      onPermissionDenied: null
    };
    
    // Silence detection
    this.silenceTimer = null;
    this.lastSoundTime = Date.now();
    
    this.initializeAudioContext();
  }

  /**
   * Initialize Web Audio API context
   */
  async initializeAudioContext() {
    try {
      this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
      console.log('AudioContext initialized');
    } catch (error) {
      console.error('Failed to initialize AudioContext:', error);
      this.triggerError('AudioContext initialization failed');
    }
  }

  /**
   * Request microphone permissions
   */
  async requestPermissions() {
    try {
      console.log('Requesting microphone permissions...');
      
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: this.config.sampleRate,
          channelCount: this.config.channels,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });
      
      this.permissionsGranted = true;
      console.log('Microphone permissions granted');
      
      if (this.eventListeners.onPermissionGranted) {
        this.eventListeners.onPermissionGranted();
      }
      
      // Stop the test stream
      stream.getTracks().forEach(track => track.stop());
      
      return true;
    } catch (error) {
      console.error('Microphone permission denied:', error);
      this.permissionsGranted = false;
      
      if (this.eventListeners.onPermissionDenied) {
        this.eventListeners.onPermissionDenied(error);
      }
      
      return false;
    }
  }

  /**
   * Start audio recording
   */
  async startRecording() {
    try {
      if (this.isRecording) {
        console.warn('Already recording');
        return false;
      }

      if (!this.permissionsGranted) {
        const granted = await this.requestPermissions();
        if (!granted) {
          throw new Error('Microphone permissions required');
        }
      }

      console.log('Starting audio recording...');

      // Get audio stream
      this.audioStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: this.config.sampleRate,
          channelCount: this.config.channels,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });

      // Set up audio analysis for level monitoring
      await this.setupAudioAnalysis();

      // Set up MediaRecorder
      const mimeType = this.getSupportedMimeType();
      this.mediaRecorder = new MediaRecorder(this.audioStream, {
        mimeType: mimeType,
        audioBitsPerSecond: this.config.audioBitsPerSecond
      });

      this.audioChunks = [];

      // MediaRecorder event handlers
      this.mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          this.audioChunks.push(event.data);
        }
      };

      this.mediaRecorder.onstop = () => {
        console.log('Recording stopped');
        this.isRecording = false;
        this.stopAudioAnalysis();
        
        if (this.eventListeners.onRecordingStop) {
          const audioBlob = new Blob(this.audioChunks, { type: mimeType });
          this.eventListeners.onRecordingStop(audioBlob);
        }
      };

      this.mediaRecorder.onerror = (error) => {
        console.error('MediaRecorder error:', error);
        this.triggerError('Recording failed');
      };

      // Start recording
      this.mediaRecorder.start(100); // Collect data every 100ms
      this.isRecording = true;
      this.lastSoundTime = Date.now();

      // Set up auto-stop timer
      this.setupAutoStop();

      if (this.eventListeners.onRecordingStart) {
        this.eventListeners.onRecordingStart();
      }

      console.log('Recording started successfully');
      return true;

    } catch (error) {
      console.error('Failed to start recording:', error);
      this.triggerError(`Recording start failed: ${error.message}`);
      return false;
    }
  }

  /**
   * Stop audio recording
   */
  async stopRecording() {
    try {
      if (!this.isRecording || !this.mediaRecorder) {
        console.warn('Not currently recording');
        return null;
      }

      console.log('Stopping recording...');

      // Clear timers
      if (this.silenceTimer) {
        clearTimeout(this.silenceTimer);
        this.silenceTimer = null;
      }

      // Stop MediaRecorder
      this.mediaRecorder.stop();

      // Stop audio stream
      if (this.audioStream) {
        this.audioStream.getTracks().forEach(track => track.stop());
        this.audioStream = null;
      }

      // Return promise that resolves when recording is complete
      return new Promise((resolve) => {
        const originalOnStop = this.eventListeners.onRecordingStop;
        this.eventListeners.onRecordingStop = (audioBlob) => {
          // Restore original handler
          this.eventListeners.onRecordingStop = originalOnStop;
          
          // Call original handler if it exists
          if (originalOnStop) {
            originalOnStop(audioBlob);
          }
          
          resolve(audioBlob);
        };
      });

    } catch (error) {
      console.error('Failed to stop recording:', error);
      this.triggerError(`Recording stop failed: ${error.message}`);
      return null;
    }
  }

  /**
   * Play audio from URL or base64 data
   */
  async playAudio(audioData, options = {}) {
    try {
      // Stop any current audio gracefully
      if (this.currentAudio && this.isPlaying) {
        this.currentAudio.pause();
        this.currentAudio.currentTime = 0;
        this.isPlaying = false;
      }

      console.log('Starting audio playback...');

      let audioUrl;
      
      if (typeof audioData === 'string') {
        if (audioData.startsWith('data:') || audioData.startsWith('http')) {
          audioUrl = audioData;
        } else {
          // Assume base64
          audioUrl = `data:audio/mp3;base64,${audioData}`;
        }
      } else if (audioData instanceof Blob) {
        audioUrl = URL.createObjectURL(audioData);
      } else {
        throw new Error('Invalid audio data format');
      }

      // Create new audio element
      const audio = new Audio(audioUrl);
      
      // Set up promise-based playback
      return new Promise((resolve, reject) => {
        // Audio event handlers
        audio.onloadstart = () => {
          console.log('Audio loading started');
        };

        audio.oncanplay = () => {
          console.log('Audio can start playing');
        };

        audio.onplay = () => {
          this.isPlaying = true;
          this.currentAudio = audio;
          console.log('Audio playback started');
          if (this.eventListeners.onPlaybackStart) {
            this.eventListeners.onPlaybackStart();
          }
        };

        audio.onended = () => {
          this.isPlaying = false;
          if (this.eventListeners.onPlaybackEnd) {
            this.eventListeners.onPlaybackEnd();
          }
          this.cleanup();
          resolve(true);
        };

        audio.onerror = (error) => {
          console.error('Audio playback error:', error);
          this.isPlaying = false;
          this.cleanup();
          // Don't trigger error for AbortError (interruption)
          if (error.target && error.target.error && error.target.error.name === 'AbortError') {
            console.log('Audio playback was interrupted (normal behavior)');
            resolve(false);
          } else {
            this.triggerError('Audio playback failed');
            reject(new Error('Audio playback failed'));
          }
        };

        // Set volume if specified
        if (options.volume !== undefined) {
          audio.volume = Math.max(0, Math.min(1, options.volume));
        }

        // Start playback
        audio.play().then(() => {
          // Playback started successfully
        }).catch((error) => {
          if (error.name === 'AbortError') {
            console.log('Audio play was aborted (normal behavior)');
            resolve(false);
          } else {
            console.error('Failed to start audio playback:', error);
            reject(error);
          }
        });
      });

    } catch (error) {
      console.error('Failed to play audio:', error);
      this.triggerError(`Audio playback failed: ${error.message}`);
      return false;
    }
  }

  /**
   * Stop current audio playback
   */
  async stopAudio() {
    if (this.currentAudio && this.isPlaying) {
      console.log('Stopping audio playback');
      this.currentAudio.pause();
      this.currentAudio.currentTime = 0;
      this.isPlaying = false;
      
      if (this.eventListeners.onPlaybackEnd) {
        this.eventListeners.onPlaybackEnd();
      }
      
      this.cleanup();
    }
  }

  /**
   * Get current audio level (0-1)
   */
  getAudioLevel() {
    return this.audioLevel;
  }

  /**
   * Set up audio analysis for level monitoring
   */
  async setupAudioAnalysis() {
    try {
      if (!this.audioContext || !this.audioStream) {
        return;
      }

      // Create analyser node
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 256;
      this.analyser.smoothingTimeConstant = 0.8;

      // Connect audio stream to analyser
      const source = this.audioContext.createMediaStreamSource(this.audioStream);
      source.connect(this.analyser);

      // Start monitoring audio levels
      this.monitorAudioLevel();

    } catch (error) {
      console.error('Failed to setup audio analysis:', error);
    }
  }

  /**
   * Monitor audio levels and detect silence
   */
  monitorAudioLevel() {
    if (!this.analyser || !this.isRecording) {
      return;
    }

    const bufferLength = this.analyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);
    
    const updateLevel = () => {
      if (!this.isRecording) {
        return;
      }

      this.analyser.getByteFrequencyData(dataArray);
      
      // Calculate RMS (Root Mean Square) for audio level
      let sum = 0;
      for (let i = 0; i < bufferLength; i++) {
        sum += dataArray[i] * dataArray[i];
      }
      const rms = Math.sqrt(sum / bufferLength);
      this.audioLevel = rms / 255; // Normalize to 0-1

      // Trigger audio level callback
      if (this.eventListeners.onAudioLevel) {
        this.eventListeners.onAudioLevel(this.audioLevel);
      }

      // Silence detection
      if (this.audioLevel > this.config.silenceThreshold) {
        this.lastSoundTime = Date.now();
        
        // Clear silence timer if sound detected
        if (this.silenceTimer) {
          clearTimeout(this.silenceTimer);
          this.silenceTimer = null;
        }
      } else {
        // Start silence timer if not already running
        if (!this.silenceTimer) {
          this.silenceTimer = setTimeout(() => {
            console.log('Silence detected, auto-stopping recording');
            this.stopRecording();
          }, this.config.silenceTimeout);
        }
      }

      // Continue monitoring
      requestAnimationFrame(updateLevel);
    };

    updateLevel();
  }

  /**
   * Stop audio analysis
   */
  stopAudioAnalysis() {
    if (this.analyser) {
      this.analyser.disconnect();
      this.analyser = null;
    }
    this.audioLevel = 0;
  }

  /**
   * Set up auto-stop timer for maximum recording time
   */
  setupAutoStop() {
    setTimeout(() => {
      if (this.isRecording) {
        console.log('Maximum recording time reached, auto-stopping');
        this.stopRecording();
      }
    }, this.config.maxRecordingTime);
  }

  /**
   * Get supported MIME type for recording
   */
  getSupportedMimeType() {
    const types = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/mp4',
      'audio/ogg;codecs=opus'
    ];

    for (const type of types) {
      if (MediaRecorder.isTypeSupported(type)) {
        console.log(`Using MIME type: ${type}`);
        return type;
      }
    }

    console.warn('No supported MIME type found, using default');
    return 'audio/webm';
  }

  /**
   * Convert audio blob to base64
   */
  async blobToBase64(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const base64 = reader.result.split(',')[1]; // Remove data:audio/webm;base64, prefix
        resolve(base64);
      };
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }

  /**
   * Check browser compatibility
   */
  static checkCompatibility() {
    const compatibility = {
      mediaRecorder: typeof MediaRecorder !== 'undefined',
      getUserMedia: !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia),
      audioContext: !!(window.AudioContext || window.webkitAudioContext),
      webAudio: true
    };

    compatibility.overall = Object.values(compatibility).every(Boolean);

    return compatibility;
  }

  /**
   * Configure for conversation mode with optimized settings
   */
  setConversationMode(enabled = true) {
    if (enabled) {
      // Optimize for natural conversation
      this.config.silenceTimeout = 3000; // 3 seconds for natural pauses
      this.config.silenceThreshold = 0.015; // Slightly higher threshold for cleaner detection
      console.log('AudioManager configured for conversation mode');
    } else {
      // Manual mode settings
      this.config.silenceTimeout = 5000; // Longer timeout for manual mode
      this.config.silenceThreshold = 0.01; // Lower threshold for manual control
      console.log('AudioManager configured for manual mode');
    }
  }

  /**
   * Set event listener
   */
  addEventListener(event, callback) {
    if (this.eventListeners.hasOwnProperty(`on${event.charAt(0).toUpperCase() + event.slice(1)}`)) {
      this.eventListeners[`on${event.charAt(0).toUpperCase() + event.slice(1)}`] = callback;
    }
  }

  /**
   * Remove event listener
   */
  removeEventListener(event) {
    if (this.eventListeners.hasOwnProperty(`on${event.charAt(0).toUpperCase() + event.slice(1)}`)) {
      this.eventListeners[`on${event.charAt(0).toUpperCase() + event.slice(1)}`] = null;
    }
  }

  /**
   * Trigger error event
   */
  triggerError(message) {
    if (this.eventListeners.onError) {
      this.eventListeners.onError(new Error(message));
    }
  }

  /**
   * Clean up resources
   */
  cleanup() {
    if (this.currentAudio) {
      this.currentAudio.src = '';
      this.currentAudio = null;
    }
  }

  /**
   * Dispose of all resources
   */
  dispose() {
    // Stop any ongoing operations
    if (this.isRecording) {
      this.stopRecording();
    }
    if (this.isPlaying) {
      this.stopAudio();
    }

    // Clean up audio context
    if (this.audioContext && this.audioContext.state !== 'closed') {
      this.audioContext.close();
    }

    // Clear timers
    if (this.silenceTimer) {
      clearTimeout(this.silenceTimer);
    }

    // Reset state
    this.mediaRecorder = null;
    this.audioStream = null;
    this.audioContext = null;
    this.analyser = null;
    this.audioChunks = [];
    this.isRecording = false;
    this.isPlaying = false;
    this.currentAudio = null;
    this.audioLevel = 0;
    this.permissionsGranted = false;

    console.log('AudioManager disposed');
  }
}

export default AudioManager;