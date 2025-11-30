import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import RealtimeVoiceManager from '../services/RealtimeVoiceManager';

const RealtimeInterview = () => {
    const { sessionId } = useParams();
    const navigate = useNavigate();

    // Connection state
    const [isConnected, setIsConnected] = useState(false);
    const [isRecording, setIsRecording] = useState(false);
    const [isPlayingAudio, setIsPlayingAudio] = useState(false);
    const [connectionError, setConnectionError] = useState(null);

    // Mic and transmit status
    const [micLevel, setMicLevel] = useState(0);
    const [transmitRate, setTransmitRate] = useState(0);

    // Silence detection state & configuration
    const [silenceInfo, setSilenceInfo] = useState(null); // { type: 'silence'|'noAudio', durationMs, timestamp }
    const [silenceDurationMs, setSilenceDurationMs] = useState(3500);
    const [silenceThreshold, setSilenceThreshold] = useState(0.02);

    // Interview state
    const [currentQuestion, setCurrentQuestion] = useState('');
    const [currentStep, setCurrentStep] = useState(0);
    const [transcript, setTranscript] = useState('');
    const [finalTranscript, setFinalTranscript] = useState('');
    const [evaluation, setEvaluation] = useState(null);
    const [isCompleted, setIsCompleted] = useState(false);

    // Replay functionality
    const [recordedAudioAvailable, setRecordedAudioAvailable] = useState(false);
    const [replayDuration, setReplayDuration] = useState(0);

    // History
    const [conversationHistory, setConversationHistory] = useState([]);

    // Recording is controlled by TTS playback state

    // Refs
    const voiceManagerRef = useRef(null);
    const bottomRef = useRef(null);

    // Initialize real-time voice manager
    useEffect(() => {
        const initializeVoiceManager = async () => {
            try {
                // Check compatibility
                const compatibility = RealtimeVoiceManager.checkCompatibility();
                if (!compatibility.overall) {
                    setConnectionError(`Browser not compatible: ${compatibility.recommendations.join(', ')}`);
                    return;
                }

                // Create voice manager
                const voiceManager = new RealtimeVoiceManager();
                voiceManagerRef.current = voiceManager;

                // Apply initial silence config
                voiceManager.silenceDurationMs = silenceDurationMs;
                voiceManager.silenceThreshold = silenceThreshold;
                console.log('[Pipeline/UI] Initial silence config', { silenceDurationMs, silenceThreshold });

                // Set up event listeners
                voiceManager.addEventListener('onConnectionChange', ({ connected }) => {
                    setIsConnected(connected);
                    console.log('[Pipeline/UI] Connection status changed', { connected });
                    if (connected) {
                        setConnectionError(null);
                        // DO NOT start recording here - wait for TTS to finish
                    }
                });
                // Reflect recording changes from manager
                voiceManager.addEventListener('onRecordingChange', ({ recording }) => {
                    setIsRecording(recording);
                    console.log('[Pipeline/UI] Recording state changed', { recording });
                });
                // Mic level & transmit
                voiceManager.addEventListener('onMicLevel', ({ level }) => setMicLevel(level));
                voiceManager.addEventListener('onTransmit', ({ rate }) => setTransmitRate(rate));

                // Silence detection events
                voiceManager.addEventListener('onSilenceDetected', ({ durationMs }) => {
                    setSilenceInfo({ type: 'silence', durationMs, timestamp: Date.now() });
                    console.log('[Pipeline/UI] Silence detected by client -> stop recording', { durationMs });
                });
                voiceManager.addEventListener('onNoAudio', ({ durationMs }) => {
                    setSilenceInfo({ type: 'noAudio', durationMs, timestamp: Date.now() });
                    console.log('[Pipeline/UI] No audio detected from mic', { durationMs });
                });

                voiceManager.addEventListener('onQuestion', ({ text, step }) => {
                    setCurrentQuestion(text);
                    setCurrentStep(step);
                    setTranscript('');
                    setFinalTranscript('');
                    setEvaluation(null);
                    setSilenceInfo(null);
                    setRecordedAudioAvailable(false); // Clear replay availability for new question
                    setReplayDuration(0);
                    console.log('[Pipeline/UI] Next question displayed', { step, text });

                    // Add to conversation history
                    setConversationHistory(prev => [...prev, {
                        type: 'question',
                        content: text,
                        step: step,
                        timestamp: Date.now()
                    }]);

                    // Recording will start automatically when TTS finishes via onAudioPlayingChange event
                });

                voiceManager.addEventListener('onTranscript', ({ text, isFinal, confidence }) => {
                    if (isFinal) {
                        setFinalTranscript(text);
                        setTranscript('');
                        console.log('[Pipeline/UI] Final transcript received', { text, confidence });

                        // Add to conversation history
                        setConversationHistory(prev => [...prev, {
                            type: 'answer',
                            content: text,
                            confidence: confidence,
                            timestamp: Date.now()
                        }]);
                    } else {
                        setTranscript(text);
                        console.log('[Pipeline/UI] Partial transcript', { text });
                    }
                });

                voiceManager.addEventListener('onEvaluation', ({ feedback, score, strengths, weaknesses }) => {
                    setEvaluation({ feedback, score, strengths, weaknesses });
                    console.log('[Pipeline/UI] Gemini evaluation received', { score, feedback, strengths, weaknesses });

                    // Add to conversation history
                    setConversationHistory(prev => [...prev, {
                        type: 'evaluation',
                        content: feedback,
                        score: score,
                        strengths: strengths,
                        weaknesses: weaknesses,
                        timestamp: Date.now()
                    }]);
                });

                voiceManager.addEventListener('onCompletion', ({ message, totalQuestions, averageScore }) => {
                    setIsCompleted(true);
                    console.log('[Pipeline/UI] Interview completed', { totalQuestions, averageScore });
                    setConversationHistory(prev => [...prev, {
                        type: 'completion',
                        content: message,
                        totalQuestions: totalQuestions,
                        averageScore: averageScore,
                        timestamp: Date.now()
                    }]);

                    // No automatic redirect - user can see the score in the completion message
                });

                voiceManager.addEventListener('onError', ({ message }) => {
                    console.error('[Pipeline/UI] Error', message);
                    setConnectionError(message);
                });

                // Playback indicator - CRITICAL: Start recording ONLY when TTS finishes
                voiceManager.addEventListener('onAudioPlayingChange', ({ playing }) => {
                    setIsPlayingAudio(playing);
                    console.log('[Pipeline/UI] Bot TTS playing state', { playing });
                    
                    if (!playing) {
                        // TTS finished - start recording automatically
                        console.log('[Pipeline/UI] TTS finished -> auto-start recording');
                        voiceManager.startRecording();
                    } else {
                        // TTS started - stop recording immediately
                        console.log('[Pipeline/UI] TTS started -> stop recording');
                        voiceManager.stopRecording();
                    }
                });

                // Recorded audio ready for replay
                voiceManager.addEventListener('onRecordedAudioReady', ({ chunks, duration }) => {
                    setRecordedAudioAvailable(true);
                    setReplayDuration(duration);
                    console.log('[Pipeline/UI] Recorded audio ready for replay', { chunks: chunks.length, duration });
                });

                // Connect to the interview
                const connected = await voiceManager.connect(sessionId);
                if (!connected) {
                    setConnectionError('Failed to connect to interview session');
                }

            } catch (error) {
                console.error('Failed to initialize voice manager:', error);
                setConnectionError(error.message);
            }
        };

        initializeVoiceManager();

        // Cleanup on unmount
        return () => {
            if (voiceManagerRef.current) {
                voiceManagerRef.current.disconnect();
            }
            // Cleanup complete
        };
    }, [sessionId, navigate]);

    // Keep silence config in sync with manager
    useEffect(() => {
        if (voiceManagerRef.current) {
            voiceManagerRef.current.silenceDurationMs = silenceDurationMs;
            voiceManagerRef.current.silenceThreshold = silenceThreshold;
            console.log('[Pipeline/UI] Updated silence config', { silenceDurationMs, silenceThreshold });
        }
    }, [silenceDurationMs, silenceThreshold]);

    // Recording is now handled by onAudioPlayingChange event - no useEffect needed

    // Auto-scroll to bottom
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [conversationHistory, transcript]);

    const startRecording = () => {
        if (voiceManagerRef.current) {
            // Only allow manual start if TTS is not playing
            if (isPlayingAudio) {
                console.log('[Pipeline/UI] Question audio is playing -> cannot start recording manually');
                return;
            }
            const success = voiceManagerRef.current.startRecording();
            console.log('[Pipeline/UI] User triggered startRecording', { success });
            setIsRecording(success);
        }
    };

    const stopRecording = () => {
        if (voiceManagerRef.current) {
            voiceManagerRef.current.stopRecording();
            console.log('[Pipeline/UI] User triggered stopRecording');
            setIsRecording(false);
        }
    };

    const toggleRecording = () => {
        if (isRecording) {
            stopRecording();
        } else {
            startRecording();
        }
    };

    const endInterview = () => {
        if (voiceManagerRef.current) {
            voiceManagerRef.current.stopInterview();
        }
    };

    const replayRecordedAudio = async () => {
        if (voiceManagerRef.current) {
            const success = await voiceManagerRef.current.replayRecordedAudio();
            if (!success) {
                console.error('[Pipeline/UI] Failed to replay recorded audio');
            }
        }
    };

    // Derived mic level styling
    const levelPercent = Math.min(100, Math.round(micLevel * 100));
    const levelColor = levelPercent < 5
        ? 'bg-red-500'
        : levelPercent < 15
            ? 'bg-yellow-400'
            : levelPercent < 40
                ? 'bg-green-400'
                : 'bg-green-500';

    return (
        <div className="container mx-auto max-w-4xl p-4 text-white">
            {/* Header and status */}
            <div className="mb-4 flex items-center justify-between">
                <h2 className="text-xl font-semibold">Real-time Interview</h2>
                <div className="flex items-center gap-4">
                    <div className="flex items-center gap-2">
                        <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400' : 'bg-red-400'}`}></div>
                        <span className="text-xs text-gray-400">{isConnected ? 'Connected' : 'Disconnected'}</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <div className={`w-2 h-2 rounded-full ${isRecording ? 'bg-green-400' : 'bg-gray-400'}`}></div>
                        <span className="text-xs text-gray-400">{isRecording ? 'Recording' : 'Idle'}</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <div className={`w-2 h-2 rounded-full ${transmitRate > 0 ? 'bg-green-400' : 'bg-red-400'}`}></div>
                        <span className="text-xs text-gray-400">Transmit: {transmitRate}/s</span>
                    </div>
                    {!isCompleted && (
                        <button onClick={endInterview} className="px-3 py-1 text-xs rounded bg-red-700 hover:bg-red-600">End</button>
                    )}
                </div>
            </div>

            {/* Error banner */}
            {connectionError && (
                <div className="mb-4 bg-red-900 border border-red-600 rounded p-2 text-sm">
                    {connectionError}
                </div>
            )}

            {/* Silence / No audio status */}
            {silenceInfo && (
                <div className={`mb-4 rounded p-2 text-sm border ${silenceInfo.type === 'silence' ? 'bg-yellow-900 border-yellow-600' : 'bg-gray-900 border-gray-600'}`}>
                    {silenceInfo.type === 'silence' ? (
                        <span>
                            Detected silence for {Math.round(silenceInfo.durationMs)}ms. Stopped listening and processing your answer.
                        </span>
                    ) : (
                        <span>
                            No speech detected for {Math.round(silenceInfo.durationMs)}ms. Please speak clearly near the microphone.
                        </span>
                    )}
                </div>
            )}

            {/* Main content */}
            <div className="space-y-4">
                {/* Question */}
                {currentQuestion && (
                    <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
                        <h3 className="text-blue-200 font-medium mb-2">Question {currentStep}</h3>
                        <p>{currentQuestion}</p>
                    </div>
                )}

                {/* Transcript area - always visible */}
                <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
                    <div className="mb-3">
                        <h4 className="text-green-200 font-medium">Live Transcript</h4>
                    </div>

                    <div className="mb-4">
                        <div className="mb-2">
                            <span className="text-xs text-blue-200">
                                {transcript ? 'Speaking...' : (finalTranscript ? 'You said:' : 'Start speaking to see your words here')}
                            </span>
                        </div>
                        <div className="min-h-[60px] p-3 bg-gray-900 rounded border border-gray-600">
                            <p className="whitespace-pre-wrap text-white">
                                {finalTranscript || transcript || 'Your speech will appear here in real-time...'}
                                {transcript && <span className="animate-pulse text-blue-400">|</span>}
                            </p>
                        </div>
                    </div>

                    {evaluation && (
                        <div className="mt-2 p-3 rounded bg-gray-900 border border-gray-700">
                            <div className="flex items-center justify-between mb-2">
                                <div className="text-sm text-gray-300">Gemini AI Evaluation</div>
                                <div className="flex items-center gap-2">
                                    <span className="text-xs text-gray-400">Score:</span>
                                    <span className={`font-semibold px-2 py-1 rounded text-xs ${
                                        evaluation.score >= 8 ? 'bg-green-600 text-white' :
                                        evaluation.score >= 6 ? 'bg-yellow-600 text-white' :
                                        evaluation.score >= 4 ? 'bg-orange-600 text-white' :
                                        'bg-red-600 text-white'
                                    }`}>
                                        {evaluation.score}/10
                                    </span>
                                </div>
                            </div>
                            
                            <div className="text-xs text-gray-300 mb-2">{evaluation.feedback}</div>
                            
                            {evaluation.strengths && (
                                <div className="mb-1">
                                    <span className="text-xs text-green-400 font-medium">Strengths: </span>
                                    <span className="text-xs text-gray-400">{evaluation.strengths}</span>
                                </div>
                            )}
                            
                            {evaluation.weaknesses && (
                                <div>
                                    <span className="text-xs text-orange-400 font-medium">Areas for improvement: </span>
                                    <span className="text-xs text-gray-400">{evaluation.weaknesses}</span>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Replay button - shows when recorded audio is available */}
                    {recordedAudioAvailable && (
                        <div className="mt-3 flex items-center justify-center">
                            <button
                                onClick={replayRecordedAudio}
                                disabled={isPlayingAudio}
                                className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-lg text-white text-sm font-medium transition-colors"
                            >
                                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z" clipRule="evenodd" />
                                </svg>
                                {isPlayingAudio ? 'Playing...' : `Replay Your Response (${Math.round(replayDuration / 1000)}s)`}
                            </button>
                        </div>
                    )}
                </div>

                <div ref={bottomRef} />
            </div>

            {/* Controls */}
            {!isCompleted && (
                <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
                    <div className="flex items-center justify-center gap-4">
                        {/* Recording button */}
                        <button
                            onClick={toggleRecording}
                            disabled={!isConnected}
                            className={`relative p-4 rounded-full transition-all duration-200 ${isRecording
                                ? 'bg-red-600 hover:bg-red-500 animate-pulse'
                                : 'bg-blue-600 hover:bg-blue-500'
                                } disabled:opacity-50 disabled:cursor-not-allowed`}
                        >
                            <div className={`w-6 h-6 ${isRecording ? 'bg-white' : 'bg-white'} rounded-full`}>
                                {isRecording ? (
                                    <div className="w-full h-full bg-red-600 rounded-sm"></div>
                                ) : (
                                    <div className="w-full h-full bg-blue-600 rounded-full"></div>
                                )}
                            </div>
                            {isRecording && (
                                <div className="absolute inset-0 rounded-full border-2 border-red-300 animate-ping"></div>
                            )}
                        </button>

                        {/* Status text */}
                        <div className="text-center">
                            <p className="text-white font-medium">
                                {isRecording ? 'Listening...' : 'Click to speak'}
                            </p>
                            <p className="text-gray-400 text-sm">
                                {isRecording
                                    ? 'Speak naturally, I\'m listening'
                                    : 'Press the button to answer'
                                }
                            </p>
                        </div>
                    </div>

                    {/* Mic level & transmit status */}
                    <div className="mt-4">
                        <div className="flex items-center gap-4 mb-2">
                            <div className="flex items-center gap-2">
                                <div className={`w-2 h-2 rounded-full ${transmitRate > 0 ? 'bg-green-400' : 'bg-red-400'}`}></div>
                                <span className="text-xs text-gray-400">Transmit: {transmitRate}/s</span>
                            </div>
                        </div>
                        <div className="w-full bg-gray-700 h-2 rounded">
                            <div className={`h-2 rounded ${levelColor}`} style={{ width: `${levelPercent}%` }}></div>
                        </div>
                        <div className="text-xs text-gray-400 mt-1">Mic Level: {levelPercent}%</div>

                        {/* Silence configuration controls */}
                        <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-3">
                            <div className="flex items-center gap-2">
                                <label className="text-xs text-gray-400 w-40">Silence Duration (ms)</label>
                                <input
                                    type="range"
                                    min="2000"
                                    max="5000"
                                    step="250"
                                    value={silenceDurationMs}
                                    onChange={(e) => setSilenceDurationMs(Number(e.target.value))}
                                    className="w-full"
                                />
                                <span className="text-xs text-gray-300 w-16 text-right">{silenceDurationMs}</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <label className="text-xs text-gray-400 w-40">Silence Threshold (RMS)</label>
                                <input
                                    type="range"
                                    min="0.005"
                                    max="0.08"
                                    step="0.005"
                                    value={silenceThreshold}
                                    onChange={(e) => setSilenceThreshold(Number(e.target.value))}
                                    className="w-full"
                                />
                                <span className="text-xs text-gray-300 w-16 text-right">{silenceThreshold.toFixed(3)}</span>
                            </div>
                        </div>
                    </div>

                    {/* Audio status */}
                    {isPlayingAudio && (
                        <div className="mt-4 text-center">
                            <div className="inline-flex items-center gap-2 text-green-400">
                                <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
                                <span className="text-sm">Playing question audio...</span>
                            </div>
                        </div>
                    )}
                </div>
            )}

            {/* Completion message */}
            {isCompleted && (
                <div className="bg-green-900 border border-green-600 rounded-lg p-4 text-center">
                    <h3 className="text-green-200 font-semibold mb-2">Interview Completed!</h3>
                    {conversationHistory.find(h => h.type === 'completion')?.averageScore && (
                        <p className="text-green-200 text-lg font-bold mb-2">
                            Your Final Score: {conversationHistory.find(h => h.type === 'completion')?.averageScore}/10
                        </p>
                    )}
                    <p className="text-green-300 text-sm">
                        Thank you for completing the interview!
                    </p>
                </div>
            )}
        </div>
    );
};

export default RealtimeInterview;