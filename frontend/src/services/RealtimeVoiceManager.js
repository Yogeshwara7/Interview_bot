/**
 * Real-time Voice Interview Manager
 * Handles WebSocket connection for live voice interviews with streaming STT and TTS
 */

class RealtimeVoiceManager {
    constructor() {
        this.websocket = null;
        this.mediaRecorder = null;
        this.audioContext = null;
        this.isConnected = false;
        this.isRecording = false;
        this.sessionId = null;
        this.listeningBanned = false; // Ban listening while AI speaks

        // Event listeners
        this.eventListeners = {
            onQuestion: null,
            onTranscript: null,
            onEvaluation: null,
            onCompletion: null,
            onError: null,
            onConnectionChange: null,
            // Added events
            onMicLevel: null,
            onRecordingChange: null,
            onTransmit: null,
            // New events for silence logic
            onSilenceDetected: null,
            onNoAudio: null,
            // New playback event
            onAudioPlayingChange: null,
            // Replay functionality
            onRecordedAudioReady: null,
            // Status updates
            onStatus: null
        };

        // Audio playback
        this.currentAudio = null;
        this.audioQueue = [];
        this.isPlayingAudio = false;
        // Barge-in tuning
        this.bargeInEnabled = true;
        this.bargeInMultiplier = 2.5; // more conservative to avoid false triggers
        this.bargeInMinDurationMs = 250; // sustain above threshold
        this.bargeInStartDelayMs = 400; // ignore first moments of playback
        this._bargeInAccumMs = 0;
        this._ttsPlayStartMs = 0;

        // Mic/analyser & transmit status
        this.analyser = null;
        this.micLevelInterval = null;
        this.sentChunkCount = 0;
        this.transmitInterval = null;

        // Silence detection configuration
        this.silenceThreshold = 0.02; // RMS threshold (0..1)
        this.silenceDurationMs = 3500; // duration to consider stopped speaking
        this.lastSpeechTime = 0;
        this.hasDetectedAudio = false;

        // Audio recording buffer for replay functionality
        this.recordedChunks = [];
        this.isRecordingForReplay = false;

        // AudioWorklet for PCM processing
        this.audioWorkletNode = null;
        this.mediaStreamSource = null;

        // Logging configuration
        this.verboseChunkLogging = false; // set true to log every chunk (can be noisy)
    }

    /**
     * Connect to real-time voice interview
     */
    async connect(sessionId) {
        try {
            this.sessionId = sessionId;

            // Initialize audio context
            await this.initializeAudio();

            // Connect WebSocket
            const wsUrl = `ws://localhost:8000/api/realtime/voice-interview/${sessionId}`;
            console.log(`[Pipeline] Opening WebSocket: ${wsUrl}`);
            this.websocket = new WebSocket(wsUrl);

            this.websocket.onopen = () => {
                console.log('[Pipeline] Real-time voice interview connected');
                this.isConnected = true;
                this.triggerEvent('onConnectionChange', { connected: true });
            };

            this.websocket.onmessage = async (event) => {
                if (typeof event.data === 'string') {
                    // JSON message
                    const message = JSON.parse(event.data);
                    console.log('📥 [Pipeline] WebSocket JSON message received:', message);
                    await this.handleMessage(message);
                } else {
                    // Binary audio data (TTS)
                    const size = event.data?.size || event.data?.byteLength || 0;
                    console.log(`🔊 [Pipeline] TTS audio chunk received (${size} bytes) -> playback`);
                    await this.playAudioData(event.data);
                }
            };

            this.websocket.onclose = () => {
                console.log('[Pipeline] Real-time voice interview disconnected');
                this.isConnected = false;
                this.triggerEvent('onConnectionChange', { connected: false });
            };

            this.websocket.onerror = (error) => {
                console.error('[Pipeline] WebSocket error:', error);
                this.triggerEvent('onError', { message: 'Connection error' });
            };

            // Start transmit rate monitor
            if (this.transmitInterval) clearInterval(this.transmitInterval);
            this.transmitInterval = setInterval(() => {
                this.triggerEvent('onTransmit', { rate: this.sentChunkCount });
                console.log(`[Pipeline] Sent ${this.sentChunkCount} audio chunks in the last second`);
                this.sentChunkCount = 0;
            }, 1000);

            return true;

        } catch (error) {
            console.error('[Pipeline] Failed to connect to real-time interview:', error);
            this.triggerEvent('onError', { message: error.message });
            return false;
        }
    }

    /**
     * Initialize audio context and media recorder
     */
    async initializeAudio() {
        try {
            console.log('[Pipeline] Requesting microphone permission...');
            // Request microphone permission
            const stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    sampleRate: 48000,
                    channelCount: 1,
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });
            console.log('[Pipeline] Microphone access granted');

            // Create audio context
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: 16000
            });
            console.log('[Pipeline] AudioContext created (sampleRate=16000 for LINEAR16 PCM)');

            // Create analyser for mic level monitoring
            const source = this.audioContext.createMediaStreamSource(stream);
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 256;
            source.connect(this.analyser);
            console.log('[Pipeline] Mic level monitor started (RMS every 100ms)');

            // Start mic level monitoring (RMS)
            if (this.micLevelInterval) clearInterval(this.micLevelInterval);
            this.micLevelInterval = setInterval(() => {
                if (!this.analyser) return;
                const bufferLength = this.analyser.fftSize;
                const dataArray = new Uint8Array(bufferLength);
                this.analyser.getByteTimeDomainData(dataArray);
                let sum = 0;
                for (let i = 0; i < bufferLength; i++) {
                    const v = (dataArray[i] - 128) / 128; // -1..1
                    sum += v * v;
                }
                const rms = Math.sqrt(sum / bufferLength); // 0..1
                this.triggerEvent('onMicLevel', { level: rms });

                // Barge-in: only trigger when sustained speech is detected while TTS is playing
                if (this.bargeInEnabled && this.isPlayingAudio && !this.isRecording) {
                    const now = Date.now();
                    // Wait a small delay after TTS starts to avoid early false positives
                    if (now - this._ttsPlayStartMs >= this.bargeInStartDelayMs) {
                        if (rms > this.silenceThreshold * this.bargeInMultiplier) {
                            this._bargeInAccumMs += 100; // interval period
                            if (this._bargeInAccumMs >= this.bargeInMinDurationMs) {
                                try {
                                    if (this.currentAudio) {
                                        console.log('[Pipeline] Barge-in sustained -> pausing TTS and starting recording');
                                        this.currentAudio.pause();
                                        this.isPlayingAudio = false;
                                        this.triggerEvent('onAudioPlayingChange', { playing: false });
                                    }
                                    // Start recording immediately
                                    this.startRecording();
                                    // reset accum
                                    this._bargeInAccumMs = 0;
                                } catch (e) {
                                    console.error('[Pipeline] Error handling barge-in:', e);
                                }
                            }
                        } else {
                            // reset if below threshold
                            this._bargeInAccumMs = 0;
                        }
                    }
                }

                // Silence detection when recording
                if (this.isRecording) {
                    const now = Date.now();
                    if (rms > this.silenceThreshold) {
                        this.lastSpeechTime = now;
                        this.hasDetectedAudio = true;
                    } else if (this.lastSpeechTime > 0 && (now - this.lastSpeechTime) >= this.silenceDurationMs) {
                        if (this.hasDetectedAudio) {
                            this.triggerEvent('onSilenceDetected', { durationMs: (now - this.lastSpeechTime) });
                            console.log(`[Pipeline] Silence detected for ${(now - this.lastSpeechTime)}ms (threshold=${this.silenceThreshold}) -> stopping recording`);
                            this.stopRecording();

                            // CRITICAL: Tell backend to process the final answer now
                            if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
                                console.log('[Pipeline] 🎯 Sending final_answer command to backend');
                                this.websocket.send(JSON.stringify({
                                    command: "final_answer"
                                }));
                            }
                        } else {
                            this.triggerEvent('onNoAudio', { durationMs: (now - this.lastSpeechTime) });
                            console.log(`[Pipeline] No audio detected for ${(now - this.lastSpeechTime)}ms (threshold=${this.silenceThreshold})`);
                            // Reset to avoid repeated logs every interval
                            this.lastSpeechTime = now;
                        }
                    }
                }
            }, 100);

            // Create AudioWorklet for PCM processing (Google Cloud compatible)
            await this.audioContext.audioWorklet.addModule('/pcm-processor.js');
            console.log('[Pipeline] PCM AudioWorklet module loaded');

            // Create audio worklet node
            this.audioWorkletNode = new AudioWorkletNode(this.audioContext, 'pcm-processor');
            this.mediaStreamSource = this.audioContext.createMediaStreamSource(stream);

            // Connect audio processing chain
            this.mediaStreamSource.connect(this.audioWorkletNode);
            // Note: We don't connect to destination to avoid feedback

            console.log('[Pipeline] AudioWorklet PCM processor created (16kHz LINEAR16)');

            // Handle PCM data from AudioWorklet
            this.audioWorkletNode.port.onmessage = (event) => {
                if (event.data.type === 'pcm-data' && this.isRecording) {
                    const pcmData = event.data.data; // Int16Array
                    const samplesCount = event.data.samplesCount || pcmData.length;
                    const timestamp = event.data.timestamp || Date.now() / 1000;

                    // Log batched PCM data (should be ~50 chunks/sec now)
                    console.log(`[Pipeline] Batched PCM chunk: ${samplesCount} samples (${(samplesCount / 16000 * 1000).toFixed(1)}ms of audio)`);

                    // Store for replay functionality (convert back to blob for compatibility)
                    const audioBuffer = pcmData.buffer.slice();
                    this.recordedChunks.push(new Blob([audioBuffer], { type: 'audio/pcm' }));

                    // CRITICAL: Only send audio if we're actually recording AND not playing TTS
                    if (!this.isPlayingAudio &&
                        !this.listeningBanned &&
                        this.websocket &&
                        this.websocket.readyState === WebSocket.OPEN) {
                        try {
                            this.websocket.send(audioBuffer);
                            this.sentChunkCount += 1;
                        } catch (error) {
                            console.error('[Pipeline] Error sending PCM chunk:', error);
                        }
                    }
                }
            };

            console.log('[Pipeline] Audio initialized successfully');
            return true;

        } catch (error) {
            console.error('[Pipeline] Failed to initialize audio:', error);
            throw new Error('Microphone access required for voice interview');
        }
    }

    /**
     * Start recording audio
     */
    startRecording() {
        try {
            if (this.listeningBanned) {
                console.log('[Pipeline] Listening is BANNED -> cannot start recording');
                return false;
            }
            if (this.isPlayingAudio) {
                console.log('[Pipeline] TTS is playing -> deferring recording until playback stops');
                return false;
            }
            if (this.audioWorkletNode) {
                // Clear previous recorded chunks
                this.recordedChunks = [];

                // Start PCM recording
                this.isRecording = true;
                this.lastSpeechTime = Date.now();
                this.hasDetectedAudio = false;
                this.triggerEvent('onRecordingChange', { recording: true });
                console.log('[Pipeline] Recording started (real-time LINEAR16 PCM streaming)');
                return true;
            }
            return false;
        } catch (error) {
            console.error('[Pipeline] Failed to start recording:', error);
            this.triggerEvent('onError', { message: 'Failed to start recording' });
            return false;
        }
    }

    /**
     * Stop recording audio
     */
    stopRecording() {
        try {
            if (this.audioWorkletNode && this.isRecording) {
                this.isRecording = false;
                this.triggerEvent('onRecordingChange', { recording: false });

                // If we have recorded chunks, make them available for replay
                if (this.recordedChunks.length > 0 && this.hasDetectedAudio) {
                    console.log(`[Pipeline] Recording stopped - ${this.recordedChunks.length} PCM chunks available for replay`);
                    this.triggerEvent('onRecordedAudioReady', {
                        chunks: this.recordedChunks.slice(), // copy array
                        duration: this.recordedChunks.length * 64 // approximate duration in ms (16kHz chunks)
                    });
                }

                console.log('[Pipeline] PCM recording stopped');
                return true;
            }
            return false;
        } catch (error) {
            console.error('[Pipeline] Failed to stop recording:', error);
            return false;
        }
    }

    /**
     * Ban listening (prevent all recording)
     */
    banListening() {
        console.log('[Pipeline] BANNING listening - no recording allowed');
        this.listeningBanned = true;

        // Stop any current recording
        if (this.isRecording) {
            console.log('[Pipeline] Stopping current recording due to ban');
            this.stopRecording();
        }
    }

    /**
     * Unban listening (allow recording again)
     */
    unbanListening() {
        console.log('[Pipeline] UNBANNING listening - recording allowed again');
        this.listeningBanned = false;
    }

    /**
     * Create WAV header for PCM data
     */
    createWavHeader(dataLength, sampleRate, channels, bitsPerSample) {
        const buffer = new ArrayBuffer(44);
        const view = new DataView(buffer);

        // RIFF header
        view.setUint32(0, 0x52494646, false); // "RIFF"
        view.setUint32(4, 36 + dataLength, true); // file length - 8
        view.setUint32(8, 0x57415645, false); // "WAVE"

        // fmt chunk
        view.setUint32(12, 0x666d7420, false); // "fmt "
        view.setUint32(16, 16, true); // chunk length
        view.setUint16(20, 1, true); // PCM format
        view.setUint16(22, channels, true); // channels
        view.setUint32(24, sampleRate, true); // sample rate
        view.setUint32(28, sampleRate * channels * bitsPerSample / 8, true); // byte rate
        view.setUint16(32, channels * bitsPerSample / 8, true); // block align
        view.setUint16(34, bitsPerSample, true); // bits per sample

        // data chunk
        view.setUint32(36, 0x64617461, false); // "data"
        view.setUint32(40, dataLength, true); // data length

        return buffer;
    }

    /**
     * Replay the last recorded audio
     */
    async replayRecordedAudio() {
        if (this.recordedChunks.length === 0) {
            console.log('[Pipeline] No recorded audio to replay');
            return false;
        }

        try {
            // Convert PCM chunks back to playable audio
            // For now, create a simple WAV file from PCM data
            const pcmData = this.recordedChunks;
            if (pcmData.length === 0) {
                console.log('[Pipeline] No PCM data to replay');
                return false;
            }

            // Combine all PCM chunks
            let totalLength = 0;
            pcmData.forEach(chunk => totalLength += chunk.size);

            const combinedBuffer = new ArrayBuffer(totalLength);
            const combinedView = new Uint8Array(combinedBuffer);
            let offset = 0;

            for (const chunk of pcmData) {
                const chunkBuffer = await chunk.arrayBuffer();
                combinedView.set(new Uint8Array(chunkBuffer), offset);
                offset += chunkBuffer.byteLength;
            }

            // Create a simple WAV header for 16kHz 16-bit mono PCM
            const wavHeader = this.createWavHeader(combinedBuffer.byteLength, 16000, 1, 16);
            const wavBlob = new Blob([wavHeader, combinedBuffer], { type: 'audio/wav' });
            const audioUrl = URL.createObjectURL(wavBlob);

            // Create audio element and play
            const audio = new Audio(audioUrl);

            console.log(`[Pipeline] Playing back recorded PCM audio (${this.recordedChunks.length} chunks, ${totalLength} bytes)`);

            // Set up playback events
            audio.onplay = () => {
                this.isPlayingAudio = true;
                this.triggerEvent('onAudioPlayingChange', { playing: true });
            };

            audio.onended = () => {
                this.isPlayingAudio = false;
                this.triggerEvent('onAudioPlayingChange', { playing: false });
                URL.revokeObjectURL(audioUrl); // Clean up
            };

            audio.onerror = (error) => {
                console.error('[Pipeline] Error playing recorded PCM audio:', error);
                this.isPlayingAudio = false;
                this.triggerEvent('onAudioPlayingChange', { playing: false });
                URL.revokeObjectURL(audioUrl); // Clean up
            };

            await audio.play();
            return true;

        } catch (error) {
            console.error('[Pipeline] Failed to replay recorded PCM audio:', error);
            return false;
        }
    }

    /**
     * Handle incoming WebSocket messages
     */
    async handleMessage(message) {
        try {
            console.log('🔄 [Pipeline] Processing message event:', message.event);
            switch (message.event) {
                case 'question':
                    console.log('❓ [Pipeline] QUESTION EVENT - triggering onQuestion callback', { step: message.step, text: message.text });
                    this.triggerEvent('onQuestion', {
                        text: message.text,
                        step: message.step
                    });
                    console.log('✅ [Pipeline] onQuestion callback triggered');
                    break;

                case 'transcript':
                    if (message.is_final) {
                        console.log('[Pipeline] STT finalized -> awaiting evaluation', { text: message.text, confidence: message.confidence });
                    } else {
                        console.log('[Pipeline] STT streaming (partial)', { text: message.text });
                    }
                    this.triggerEvent('onTranscript', {
                        text: message.text,
                        isFinal: message.is_final,
                        confidence: message.confidence
                    });
                    break;

                case 'evaluation':
                    console.log('[Pipeline] Evaluation received (validation)', { score: message.score, feedback: message.feedback });
                    this.triggerEvent('onEvaluation', {
                        feedback: message.feedback,
                        score: message.score
                    });
                    break;

                case 'completion':
                    console.log('[Pipeline] Interview completed', { message: message.message, total: message.total_questions, averageScore: message.average_score });
                    this.triggerEvent('onCompletion', {
                        message: message.message,
                        totalQuestions: message.total_questions,
                        averageScore: message.average_score || 0
                    });
                    break;

                case 'status':
                    console.log('📊 [Pipeline] STATUS EVENT - system status update:', message.message);
                    this.triggerEvent('onStatus', {
                        message: message.message
                    });
                    break;

                case 'error':
                    console.error('[Pipeline] Server error:', message.message);
                    this.triggerEvent('onError', { message: message.message });
                    break;

                default:
                    console.log('[Pipeline] Unknown message type:', message.event);
            }
        } catch (error) {
            console.error('[Pipeline] Error handling message:', error);
        }
    }

    /**
     * Play audio data from server
     */
    async playAudioData(audioData) {
        try {
            // Stop current audio if playing
            if (this.currentAudio) {
                this.currentAudio.pause();
                this.currentAudio.currentTime = 0;
            }

            // Create blob and audio element
            const blob = new Blob([audioData], { type: 'audio/mpeg' });
            const audioUrl = URL.createObjectURL(blob);

            this.currentAudio = new Audio(audioUrl);

            // Set up audio event handlers
            this.currentAudio.onplay = () => {
                this.isPlayingAudio = true;
                this._ttsPlayStartMs = Date.now();
                this._bargeInAccumMs = 0;
                console.log('[Pipeline] TTS audio started playing - triggering onAudioPlayingChange(true)');
                this.triggerEvent('onAudioPlayingChange', { playing: true });
            };

            this.currentAudio.onended = () => {
                this.isPlayingAudio = false;
                console.log('[Pipeline] TTS audio finished playing - triggering onAudioPlayingChange(false)');
                this.triggerEvent('onAudioPlayingChange', { playing: false });
                URL.revokeObjectURL(audioUrl);
            };

            this.currentAudio.onerror = (error) => {
                console.error('[Pipeline] Audio playback error:', error);
                this.isPlayingAudio = false;
                console.log('[Pipeline] TTS audio error - triggering onAudioPlayingChange(false)');
                this.triggerEvent('onAudioPlayingChange', { playing: false });
                URL.revokeObjectURL(audioUrl);
            };

            // Play the audio
            await this.currentAudio.play();

        } catch (error) {
            console.error('[Pipeline] Failed to play audio:', error);
        }
    }

    /**
     * Send command to server
     */
    sendCommand(command, data = {}) {
        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            console.log('[Pipeline] Sending command', { command, data });
            this.websocket.send(JSON.stringify({
                command: command,
                ...data
            }));
        }
    }

    /**
     * Stop the interview
     */
    stopInterview() {
        this.sendCommand('stop_interview');
    }

    /**
     * Disconnect from the interview
     */
    disconnect() {
        try {
            if (this.websocket) {
                this.websocket.close();
                this.websocket = null;
            }
            if (this.currentAudio) {
                this.currentAudio.pause();
                this.currentAudio = null;
            }
            if (this.audioContext) {
                this.audioContext.close();
                this.audioContext = null;
            }
            this.analyser = null;
            if (this.micLevelInterval) {
                clearInterval(this.micLevelInterval);
                this.micLevelInterval = null;
            }
            if (this.transmitInterval) {
                clearInterval(this.transmitInterval);
                this.transmitInterval = null;
            }
            this.isConnected = false;
            this.isRecording = false;
            this.triggerEvent('onConnectionChange', { connected: false });
            console.log('[Pipeline] Disconnected and cleaned up resources');
        } catch (error) {
            console.error('[Pipeline] Error disconnecting:', error);
        }
    }

    /**
     * Add event listener
     */
    addEventListener(event, callback) {
        if (event in this.eventListeners) {
            this.eventListeners[event] = callback;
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
     * Trigger event
     */
    triggerEvent(eventName, data) {
        const cb = this.eventListeners[eventName];
        if (typeof cb === 'function') {
            try { cb(data); } catch (e) { console.error('[Pipeline] Event handler error:', e); }
        }
    }

    /**
     * Get connection status
     */
    getStatus() {
        return {
            connected: this.isConnected,
            recording: this.isRecording,
            playingAudio: this.isPlayingAudio,
            listeningBanned: this.listeningBanned,
            sessionId: this.sessionId
        };
    }

    /**
     * Check browser compatibility
     */
    static checkCompatibility() {
        const checks = {
            webSocket: typeof WebSocket !== 'undefined',
            mediaRecorder: typeof MediaRecorder !== 'undefined',
            getUserMedia: !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia),
            audioContext: !!(window.AudioContext || window.webkitAudioContext),
            webmOpus: MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        };

        const overall = Object.values(checks).every(check => check);

        return {
            ...checks,
            overall,
            recommendations: overall ? [] : [
                !checks.webSocket && 'WebSocket support required',
                !checks.mediaRecorder && 'MediaRecorder API required',
                !checks.getUserMedia && 'Microphone access required',
                !checks.audioContext && 'Web Audio API required',
                !checks.webmOpus && 'WebM Opus codec support required'
            ].filter(Boolean)
        };
    }
}

export default RealtimeVoiceManager;