import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import RealtimeVoiceManager from '../services/RealtimeVoiceManager';

export default function Interview() {
    const { sessionId } = useParams();
    const navigate = useNavigate();

    // Interview flow state
    const [interviewStarted, setInterviewStarted] = useState(false);
    const [hasGreeted, setHasGreeted] = useState(false);

    // Existing state
    const [history, setHistory] = useState([]);
    const [currentQuestion, setCurrentQuestion] = useState("");
    const [answer, setAnswer] = useState("");
    const [loading, setLoading] = useState(false);
    const bottomRef = useRef(null);

    // Voice-related state
    const [micLevel, setMicLevel] = useState(0);
    const [isRecording, setIsRecording] = useState(false);
    const [isPlayingAudio, setIsPlayingAudio] = useState(false);
    const [transcript, setTranscript] = useState(null);
    const [allUserSpeech, setAllUserSpeech] = useState([]); // Track all user speech for debugging
    const [autoStartPending, setAutoStartPending] = useState(false);
    const [status, setStatus] = useState('idle'); // idle, bot_speaking, listening, processing, banned
    const [listeningBanned, setListeningBanned] = useState(false); // Ban listening while AI speaks
    const [connected, setConnected] = useState(false);
    const [banner, setBanner] = useState(null);
    const [voiceSystemDown, setVoiceSystemDown] = useState(false);
    const [voiceError, setVoiceError] = useState(null);

    const manager = useRef(null);

    const startRecording = useCallback(async () => {
        if (!manager.current) return;

        // Check if listening is banned (AI is speaking)
        if (listeningBanned) {
            console.log('[Pipeline/UI] Recording blocked - listening is banned while AI is speaking');
            setBanner({
                message: 'Please wait for the AI to finish speaking before answering.',
                type: 'info'
            });
            return false;
        }

        const result = await manager.current.startRecording();
        return result;
    }, [listeningBanned]);

    // Initialize voice manager
    useEffect(() => {
        if (manager.current) return;

        manager.current = new RealtimeVoiceManager();

        // Event Handlers
        manager.current.onConnectionChange = ({ connected }) => {
            setConnected(connected);
        };

        manager.current.onAudioPlayingChange = ({ playing }) => {
            console.log('[Pipeline/UI] Bot TTS playing state changed:', { playing, autoStartPending });
            setIsPlayingAudio(playing);

            if (playing) {
                // AI started speaking - BAN all listening
                setStatus('bot_speaking');
                setListeningBanned(true);
                manager.current?.banListening(); // Ban at RealtimeVoiceManager level
                console.log('[Pipeline/UI] TTS started playing - LISTENING BANNED');
            } else {
                // AI finished speaking - UNBAN listening
                setListeningBanned(false);
                manager.current?.unbanListening(); // Unban at RealtimeVoiceManager level
                console.log('[Pipeline/UI] TTS finished playing - LISTENING UNBANNED');

                // If auto-start was pending, fire it now
                setAutoStartPending(pending => {
                    if (pending) {
                        console.log('[Pipeline/UI] TTS finished, auto-starting recording now!');
                        // Small delay to ensure TTS is fully stopped and ban is lifted
                        setTimeout(() => {
                            startRecording();
                        }, 300);
                        return false; // consume the pending state
                    } else {
                        console.log('[Pipeline/UI] TTS finished but no auto-start pending');
                    }
                    return false;
                });
                setStatus('idle');
            }
        };

        manager.current.onRecordingChange = ({ recording }) => {
            console.log('[Pipeline/UI] Recording state changed', { recording });
            setIsRecording(recording);

            if (recording) {
                setStatus('listening');
            } else {
                setStatus(prevStatus => prevStatus === 'listening' ? 'idle' : prevStatus);
            }
        };

        manager.current.onMicLevel = ({ level }) => {
            setMicLevel(level);
        };

        manager.current.onTranscript = (data) => {
            console.log('🎤 [Pipeline/UI] USER SPEECH DETECTED:', data);
            
            // Always show current transcript
            setTranscript({
                text: data.text,
                type: data.isFinal ? 'final' : 'partial'
            });

            if (!data.isFinal) {
                // Partial transcript - show it
                setStatus('listening');
            } else {
                // Final transcript - add to history and wait for next question
                console.log('✅ [Pipeline/UI] FINAL transcript received:', data.text);
                setStatus('processing');
                
                if (data.text.trim()) {
                    setHistory(prev => [...prev, {
                        type: 'answer',
                        content: data.text,
                        timestamp: Date.now()
                    }]);
                }
            }

                    // Add timeout to detect if backend is stuck
                    setTimeout(() => {
                        setStatus(currentStatus => {
                            if (currentStatus === 'processing') {
                                console.warn('⚠️ [Pipeline/UI] Backend processing timeout - showing error');
                                setVoiceError('The system is taking longer than expected to process your answer. Please try again.');
                                return 'idle';
                            }
                            return currentStatus;
                        });
                    }, 15000); // 15 second timeout
                }
            }
        };

        manager.current.onSilenceDetected = (data) => {
            console.log('[Pipeline/UI] Silence detected by client -> stop recording', data);
            setBanner({
                message: `Detected silence for ${data.durationMs}ms. Stopped listening and processing your answer.`,
                type: 'info'
            });
        };

        // Interview flow event handlers
        manager.current.onQuestion = (data) => {
            console.log('🎯 [Pipeline/UI] NEW QUESTION RECEIVED!', data);
            console.log('🎯 [Pipeline/UI] Question text:', data.text);
            console.log('🎯 [Pipeline/UI] Question step:', data.step);
            
            setCurrentQuestion(data.text);
            setHasGreeted(true);

            // Immediately ban listening when question arrives (before TTS starts)
            setListeningBanned(true);
            manager.current?.banListening(); // Ban at RealtimeVoiceManager level
            setStatus('bot_speaking'); // Prepare for TTS
            console.log('🚫 [Pipeline/UI] Question received - LISTENING IMMEDIATELY BANNED');

            // Add question to history
            setHistory(prev => {
                const newHistory = [...prev, {
                    type: 'question',
                    content: data.text,
                    timestamp: Date.now()
                }];
                console.log('📝 [Pipeline/UI] Added question to history, total items:', newHistory.length);
                return newHistory;
            });

            // Set auto-start pending - recording will start when TTS finishes
            setAutoStartPending(true);
            console.log('⏳ [Pipeline/UI] Auto-start pending set, will start recording after TTS finishes');

            // Fallback: if TTS doesn't work or takes too long, unban and auto-start after 8 seconds
            setTimeout(() => {
                setAutoStartPending(pending => {
                    if (pending && !isPlayingAudio && !isRecording) {
                        console.log('⚠️ [Pipeline/UI] FALLBACK: Unbanning listening and auto-starting recording after timeout');
                        setListeningBanned(false);
                        manager.current?.unbanListening();
                        startRecording();
                        return false;
                    }
                    return pending;
                });
            }, 8000);
        };

        manager.current.onEvaluation = (data) => {
            console.log('[Pipeline/UI] Evaluation received', data);

            // Add evaluation to history
            setHistory(prev => [...prev, {
                type: 'feedback',
                content: data.feedback,
                score: data.score,
                timestamp: Date.now()
            }]);
        };

        manager.current.onCompletion = (data) => {
            console.log('[Pipeline/UI] Interview completed', data);

            // Add completion message to history
            setHistory(prev => [...prev, {
                type: 'completion',
                content: data.message,
                timestamp: Date.now()
            }]);

            // Navigate to results after a delay
            setTimeout(() => {
                navigate(`/result/${sessionId}`);
            }, 3000);
        };

        manager.current.onError = (data) => {
            console.error('[Pipeline/UI] Error from RealtimeVoiceManager', data);
            setVoiceError(data.message);
        };

        // Cleanup on unmount
        return () => {
            if (manager.current) {
                manager.current.disconnect();
            }
        };
    }, [startRecording]);

    // Auto-scroll effect
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [history, currentQuestion]);

    const handleMicClick = () => {
        if (isRecording) {
            manager.current?.stopRecording();
        } else {
            startRecording();
        }
    };

    const startInterview = async () => {
        try {
            setLoading(true);

            // Connect to the real-time voice interview
            const connected = await manager.current?.connect(sessionId);

            if (connected) {
                setInterviewStarted(true);
                console.log('[Pipeline/UI] Successfully connected to voice interview');
            } else {
                setVoiceError('Failed to connect to voice interview system');
                setVoiceSystemDown(true);
                setInterviewStarted(true); // Allow text-based fallback
            }
        } catch (error) {
            console.error('[Pipeline/UI] Error starting interview:', error);
            setVoiceError(error.message || 'Failed to start voice interview');
            setVoiceSystemDown(true);
            setInterviewStarted(true); // Allow text-based fallback
        } finally {
            setLoading(false);
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!answer.trim() || loading) return;

        try {
            setLoading(true);

            // Add user's answer to history
            setHistory(prev => [...prev, {
                type: 'answer',
                content: answer,
                timestamp: Date.now()
            }]);

            // Clear the input
            const userAnswer = answer;
            setAnswer("");

            // In fallback mode, we'd need to call the regular API
            // For now, just simulate the flow
            console.log('[Pipeline/UI] Text answer submitted:', userAnswer);

            // TODO: Implement text-based interview flow
            // This would involve calling the regular interview API endpoints

        } catch (error) {
            console.error('[Pipeline/UI] Error submitting text answer:', error);
            setVoiceError('Failed to submit answer');
        } finally {
            setLoading(false);
        }
    };

    // Pre-interview setup screen
    if (!interviewStarted) {
        return (
            <div className="flex flex-col h-screen max-w-4xl mx-auto p-4">
                <header className="py-4 border-b border-gray-700 mb-4">
                    <h2 className="text-xl font-semibold text-blue-400">AI Voice Interview</h2>
                </header>

                <div className="flex-1 flex items-center justify-center">
                    <div className="max-w-2xl text-center space-y-6">
                        <h1 className="text-3xl font-bold text-white mb-8">Ready to Begin Your Interview?</h1>

                        <div className="bg-gray-800 rounded-lg p-6 text-left space-y-4">
                            <h3 className="text-lg font-semibold text-blue-300 mb-4">Natural Voice Conversation:</h3>
                            <ul className="space-y-3 text-gray-300">
                                <li className="flex items-start">
                                    <span className="text-blue-400 mr-3">🎙️</span>
                                    <span>This is a <strong>fully automatic voice conversation</strong> - just like talking to a real interviewer</span>
                                </li>
                                <li className="flex items-start">
                                    <span className="text-blue-400 mr-3">🤖</span>
                                    <span>The AI will speak questions aloud and automatically listen for your responses</span>
                                </li>
                                <li className="flex items-start">
                                    <span className="text-blue-400 mr-3">⏱️</span>
                                    <span>Speak naturally - the system detects when you're done talking (after 3 seconds of silence)</span>
                                </li>
                                <li className="flex items-start">
                                    <span className="text-blue-400 mr-3">🔄</span>
                                    <span>No buttons to click - the conversation flows automatically like a real interview</span>
                                </li>
                                <li className="flex items-start">
                                    <span className="text-blue-400 mr-3">🎯</span>
                                    <span>Make sure you're in a quiet environment with a good microphone</span>
                                </li>
                                <li className="flex items-start">
                                    <span className="text-blue-400 mr-3">💬</span>
                                    <span>Text input is available as backup if voice fails</span>
                                </li>
                            </ul>
                        </div>

                        {voiceSystemDown && (
                            <div className="bg-yellow-900 border border-yellow-600 rounded-lg p-4">
                                <p className="text-yellow-200">
                                    Voice system is currently unavailable. You can still proceed with text-based answers.
                                </p>
                            </div>
                        )}

                        <div className="flex items-center justify-center gap-4">
                            {!voiceSystemDown && connected && (
                                <div className="flex items-center gap-2 text-green-400">
                                    <div className="w-2 h-2 rounded-full bg-green-400"></div>
                                    <span className="text-sm">Voice Ready</span>
                                </div>
                            )}
                        </div>

                        <div className="flex gap-4 justify-center">
                            <button
                                onClick={startInterview}
                                disabled={loading}
                                className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-semibold py-4 px-8 rounded-lg text-lg transition-colors"
                            >
                                {loading ? 'Starting Interview...' : 'Start Standard Interview'}
                            </button>


                        </div>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="flex flex-col h-screen max-w-4xl mx-auto p-4">
            <header className="py-4 border-b border-gray-700 mb-4 flex justify-between items-center">
                <h2 className="text-xl font-semibold text-blue-400">Live Interview Session</h2>
                <div className="flex items-center gap-4">
                    {!voiceSystemDown && connected && (
                        <div className="flex items-center gap-2">
                            <div className={`w-2 h-2 rounded-full ${connected ? 'bg-green-400' : 'bg-red-400'}`}></div>
                            <span className="text-xs text-gray-400">Voice {connected ? 'Active' : 'Unavailable'}</span>
                        </div>
                    )}
                    <span className="text-sm text-gray-500">ID: {sessionId.slice(0, 8)}...</span>
                </div>
            </header>

            {/* Voice Error Display */}
            {voiceError && (
                <div className="mb-4 p-3 bg-yellow-900 border border-yellow-600 rounded-lg">
                    <div className="flex items-center gap-2">
                        <span className="text-yellow-400">⚠️</span>
                        <span className="text-yellow-200 text-sm">{voiceError}</span>
                        <button
                            onClick={() => setVoiceError(null)}
                            className="ml-auto text-yellow-400 hover:text-yellow-300"
                        >
                            ✕
                        </button>
                    </div>
                </div>
            )}

            {/* Banner Display */}
            {banner && (
                <div className={`mb-4 p-3 rounded-lg border ${banner.type === 'info'
                    ? 'bg-blue-900 border-blue-600'
                    : 'bg-yellow-900 border-yellow-600'
                    }`}>
                    <div className="flex items-center gap-2">
                        <span className={banner.type === 'info' ? 'text-blue-400' : 'text-yellow-400'}>
                            {banner.type === 'info' ? 'ℹ️' : '⚠️'}
                        </span>
                        <span className={`text-sm ${banner.type === 'info' ? 'text-blue-200' : 'text-yellow-200'
                            }`}>
                            {banner.message}
                        </span>
                        <button
                            onClick={() => setBanner(null)}
                            className={`ml-auto ${banner.type === 'info'
                                ? 'text-blue-400 hover:text-blue-300'
                                : 'text-yellow-400 hover:text-yellow-300'
                                }`}
                        >
                            ✕
                        </button>
                    </div>
                </div>
            )}

            {/* Debug Status Panel */}
            <div className="mb-4 p-3 bg-gray-900 rounded-lg border border-gray-600">
                <div className="grid grid-cols-2 gap-4 text-xs">
                    <div>
                        <span className="text-gray-400">Connection:</span>
                        <span className={`ml-2 font-semibold ${connected ? 'text-green-400' : 'text-red-400'}`}>
                            {connected ? '🟢 Connected' : '🔴 Disconnected'}
                        </span>
                    </div>
                    <div>
                        <span className="text-gray-400">Recording:</span>
                        <span className={`ml-2 font-semibold ${isRecording ? 'text-red-400' : 'text-gray-400'}`}>
                            {isRecording ? '🎙️ Recording' : '⏸️ Stopped'}
                        </span>
                    </div>
                    <div>
                        <span className="text-gray-400">Status:</span>
                        <span className="ml-2 font-semibold text-blue-400">{status}</span>
                    </div>
                    <div>
                        <span className="text-gray-400">Speech Count:</span>
                        <span className="ml-2 font-semibold text-green-400">{allUserSpeech.length}</span>
                    </div>
                </div>
            </div>

            {/* Status Display */}
            <div className="text-center mb-4">
                {listeningBanned && <p className="text-sm text-red-400 animate-pulse">🚫 Listening BANNED - AI is speaking (please wait)</p>}
                {!listeningBanned && status === 'listening' && <p className="text-sm text-green-400 animate-pulse">🎙️ Listening for your answer...</p>}
                {!listeningBanned && status === 'processing' && <p className="text-sm text-yellow-400 animate-pulse">⚙️ Processing your answer...</p>}
                {!listeningBanned && status === 'idle' && autoStartPending && <p className="text-sm text-blue-400 animate-pulse">⏳ Will start listening after AI finishes speaking...</p>}
                {!listeningBanned && status === 'idle' && !autoStartPending && !isRecording && <p className="text-sm text-gray-400">🎯 Press the microphone button to answer</p>}
            </div>

            {/* Simplified Mic Button and Transcript */}
            <div className="mb-4 p-4 bg-gray-800 rounded-lg">
                <div className="flex items-center justify-center">
                    <button
                        onClick={handleMicClick}
                        disabled={listeningBanned}
                        className={`p-4 rounded-full transition-colors ${listeningBanned
                            ? 'bg-red-600 cursor-not-allowed opacity-50'
                            : isRecording
                                ? 'bg-red-500 hover:bg-red-400'
                                : 'bg-blue-500 hover:bg-blue-400'
                            }`}
                    >
                        {/* Mic Icon */}
                        <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                        </svg>
                    </button>
                </div>

                {/* Audio level indicator when recording */}
                {isRecording && (
                    <div className="w-full bg-gray-600 h-1 mt-4 rounded-full">
                        <div className="bg-green-400 h-1 rounded-full transition-all duration-100" style={{ width: `${micLevel * 100}%` }}></div>
                    </div>
                )}

                {/* Listening banned indicator */}
                {listeningBanned && (
                    <div className="mt-3 p-2 bg-red-900 rounded border-l-4 border-red-400">
                        <p className="text-red-200 text-sm text-center">� Lis tening BANNED - AI is speaking</p>
                    </div>
                )}

                {/* TTS playing indicator */}
                {isPlayingAudio && !listeningBanned && (
                    <div className="mt-3 p-2 bg-blue-900 rounded border-l-4 border-blue-400">
                        <p className="text-blue-200 text-sm text-center">🔊 AI is speaking...</p>
                    </div>
                )}

                {/* Current Transcript display */}
                {transcript && (
                    <div className="mt-3 p-3 bg-gray-700 rounded border-l-4 border-blue-400">
                        <div className="flex justify-between items-start mb-1">
                            <span className="text-xs font-semibold text-blue-300">
                                {transcript.type === 'partial' ? '🎤 Speaking...' : '✅ Final'}
                            </span>
                            <span className="text-xs text-gray-400">
                                {new Date().toLocaleTimeString()}
                            </span>
                        </div>
                        <p className="text-gray-200 text-sm">{transcript.text}</p>
                        {transcript.type === 'partial' && (
                            <span className="text-xs text-gray-400 italic">• still listening...</span>
                        )}
                    </div>
                )}

                {/* All User Speech Debug Panel */}
                {allUserSpeech.length > 0 && (
                    <div className="mt-3 p-3 bg-gray-900 rounded border-l-4 border-green-400">
                        <div className="flex justify-between items-center mb-2">
                            <span className="text-xs font-semibold text-green-300">
                                🔍 Speech Debug Log ({allUserSpeech.length})
                            </span>
                            <button 
                                onClick={() => setAllUserSpeech([])}
                                className="text-xs text-gray-400 hover:text-gray-300"
                            >
                                Clear
                            </button>
                        </div>
                        <div className="max-h-32 overflow-y-auto space-y-1">
                            {allUserSpeech.slice(-5).map((speech, idx) => (
                                <div key={idx} className="text-xs">
                                    <span className={`font-mono ${speech.isFinal ? 'text-green-300' : 'text-yellow-300'}`}>
                                        {speech.isFinal ? '[FINAL]' : '[PARTIAL]'}
                                    </span>
                                    <span className="text-gray-300 ml-2">{speech.text}</span>
                                    {speech.confidence && (
                                        <span className="text-gray-500 ml-2">
                                            ({Math.round(speech.confidence * 100)}%)
                                        </span>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>
                )}
            </div>

            {/* System Down Notice */}
            {voiceSystemDown && (
                <div className="bg-red-900 border border-red-600 rounded-lg p-4 mb-4">
                    <div className="flex items-center">
                        <div className="text-red-400 mr-3">⚠️</div>
                        <div>
                            <h3 className="text-red-200 font-semibold">Voice System Currently Down</h3>
                            <p className="text-red-300 text-sm mt-1">
                                Voice features are temporarily unavailable. Please use the text input below to continue your interview.
                            </p>
                        </div>
                    </div>
                </div>
            )}

            <div className="flex-1 overflow-y-auto space-y-6 mb-4 pr-2 custom-scrollbar">
                {history.map((item, idx) => (
                    <div key={idx} className={`flex ${item.type === 'answer' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[80%] p-4 rounded-2xl ${item.type === 'answer'
                            ? 'bg-blue-600 text-white rounded-br-none'
                            : item.type === 'feedback'
                                ? 'bg-green-800 text-green-100 rounded-bl-none border border-green-600'
                                : item.type === 'completion'
                                    ? 'bg-purple-800 text-purple-100 rounded-bl-none border border-purple-600'
                                    : item.type === 'greeting'
                                        ? 'bg-purple-800 text-purple-100 rounded-bl-none border border-purple-600'
                                        : 'bg-gray-800 text-gray-200 rounded-bl-none border border-gray-700'
                            }`}>
                            {item.type === 'feedback' && (
                                <div className="mb-2">
                                    <span className="text-xs font-semibold text-green-300">
                                        Score: {item.score}/10
                                    </span>
                                </div>
                            )}
                            {item.type === 'completion' && (
                                <div className="mb-2">
                                    <span className="text-xs font-semibold text-purple-300">
                                        Interview Complete
                                    </span>
                                </div>
                            )}
                            {item.type === 'greeting' && (
                                <div className="mb-2">
                                    <span className="text-xs font-semibold text-purple-300">
                                        AI Interviewer
                                    </span>
                                </div>
                            )}
                            <p className="whitespace-pre-wrap">{item.content}</p>
                        </div>
                    </div>
                ))}

                {/* Current Question (if not loading next and has greeted) */}
                {!loading && hasGreeted && currentQuestion && (
                    <div className="flex justify-start">
                        <div className="max-w-[80%] p-4 rounded-2xl bg-gray-800 text-gray-200 rounded-bl-none border border-gray-700 animate-fade-in">
                            <div className="mb-2">
                                <span className="text-xs font-semibold text-blue-300">Question</span>
                            </div>
                            <p className="whitespace-pre-wrap">{currentQuestion}</p>
                        </div>
                    </div>
                )}

                {loading && (
                    <div className="flex justify-start">
                        <div className="p-4 rounded-2xl bg-gray-800 border border-gray-700">
                            <div className="flex items-center space-x-2">
                                <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce"></div>
                                <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce delay-75"></div>
                                <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce delay-150"></div>
                                <span className="text-gray-400 text-sm ml-2">AI is thinking...</span>
                            </div>
                        </div>
                    </div>
                )}
                <div ref={bottomRef} />
            </div>

            {/* Text Input Form - Backup option */}
            {(voiceSystemDown) && (
                <form onSubmit={handleSubmit} className="mt-auto">
                    <div className="relative">
                        <textarea
                            value={answer}
                            onChange={(e) => setAnswer(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === 'Enter' && !e.shiftKey) {
                                    e.preventDefault();
                                    handleSubmit(e);
                                }
                            }}
                            placeholder={"Type your answer here..."}
                            className="w-full bg-gray-800 text-white p-4 pr-12 rounded-xl border border-gray-700 focus:ring-2 focus:ring-blue-500 outline-none resize-none h-32"
                            disabled={loading}
                        />
                        <button
                            type="submit"
                            disabled={loading || !answer.trim()}
                            className="absolute bottom-4 right-4 p-2 bg-blue-600 rounded-lg hover:bg-blue-500 disabled:opacity-50 transition-colors"
                        >
                            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                            </svg>
                        </button>
                    </div>
                    <p className="text-xs text-gray-500 mt-2 text-center">
                        Press Enter to submit, Shift+Enter for new line.
                    </p>
                </form>
            )}
        </div>
    );
}
