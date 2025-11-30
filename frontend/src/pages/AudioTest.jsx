import React, { useState, useRef, useEffect } from 'react';
import './AudioTest.css';

const AudioTest = () => {
  const [isRecording, setIsRecording] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [error, setError] = useState('');
  const [audioLevel, setAudioLevel] = useState(0);
  
  const mediaRecorderRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const wsRef = useRef(null);
  const animationRef = useRef(null);

  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, []);

  const connectWebSocket = () => {
    const sessionId = `audio_test_${Date.now()}`;
    const wsUrl = `ws://localhost:8000/api/realtime/audio-test/${sessionId}`;
    
    wsRef.current = new WebSocket(wsUrl);
    
    wsRef.current.onopen = () => {
      console.log('WebSocket connected');
      setError('');
    };
    
    wsRef.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        if (data.event === 'transcript') {
          setTranscript(data.text);
          console.log('Transcript:', data.text);
        } else if (data.event === 'error') {
          setError(data.message);
          console.error('WebSocket error:', data.message);
        }
      } catch (e) {
        console.error('Failed to parse WebSocket message:', e);
      }
    };
    
    wsRef.current.onerror = (error) => {
      console.error('WebSocket error:', error);
      setError('WebSocket connection failed');
    };
    
    wsRef.current.onclose = () => {
      console.log('WebSocket disconnected');
    };
  };

  const startRecording = async () => {
    try {
      setError('');
      setTranscript('');
      
      // Connect WebSocket
      connectWebSocket();
      
      // Get microphone access
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          sampleRate: 48000,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true
        } 
      });
      
      // Set up audio level monitoring
      audioContextRef.current = new AudioContext();
      analyserRef.current = audioContextRef.current.createAnalyser();
      const source = audioContextRef.current.createMediaStreamSource(stream);
      source.connect(analyserRef.current);
      
      analyserRef.current.fftSize = 256;
      const bufferLength = analyserRef.current.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);
      
      const updateAudioLevel = () => {
        analyserRef.current.getByteFrequencyData(dataArray);
        const average = dataArray.reduce((a, b) => a + b) / bufferLength;
        setAudioLevel(Math.min(100, (average / 255) * 100));
        
        if (isRecording) {
          animationRef.current = requestAnimationFrame(updateAudioLevel);
        }
      };
      
      updateAudioLevel();
      
      // Set up MediaRecorder
      mediaRecorderRef.current = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus'
      });
      
      mediaRecorderRef.current.ondataavailable = (event) => {
        if (event.data.size > 0 && wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
          // Send audio data to WebSocket
          wsRef.current.send(event.data);
        }
      };
      
      mediaRecorderRef.current.start(100); // Send data every 100ms
      setIsRecording(true);
      setIsListening(true);
      
    } catch (err) {
      console.error('Error starting recording:', err);
      setError(`Failed to start recording: ${err.message}`);
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop());
    }
    
    if (wsRef.current) {
      wsRef.current.close();
    }
    
    if (animationRef.current) {
      cancelAnimationFrame(animationRef.current);
    }
    
    if (audioContextRef.current) {
      audioContextRef.current.close();
    }
    
    setIsRecording(false);
    setIsListening(false);
    setAudioLevel(0);
  };

  const clearTranscript = () => {
    setTranscript('');
    setError('');
  };

  return (
    <div className="audio-test">
      <div className="audio-test-header">
        <h1>Audio Test</h1>
        <p>Test your microphone and speech recognition</p>
      </div>

      <div className="audio-test-controls">
        <button 
          className={`record-button ${isRecording ? 'recording' : ''}`}
          onClick={isRecording ? stopRecording : startRecording}
          disabled={isListening && !isRecording}
        >
          {isRecording ? 'Stop Recording' : 'Start Recording'}
        </button>
        
        <button 
          className="clear-button"
          onClick={clearTranscript}
          disabled={isRecording}
        >
          Clear
        </button>
      </div>

      <div className="audio-level-container">
        <div className="audio-level-label">Audio Level:</div>
        <div className="audio-level-bar">
          <div 
            className="audio-level-fill"
            style={{ width: `${audioLevel}%` }}
          />
        </div>
        <div className="audio-level-value">{Math.round(audioLevel)}%</div>
      </div>

      <div className="status-indicators">
        <div className={`status-indicator ${isRecording ? 'active' : ''}`}>
          <span className="status-dot"></span>
          Recording
        </div>
        <div className={`status-indicator ${wsRef.current?.readyState === WebSocket.OPEN ? 'active' : ''}`}>
          <span className="status-dot"></span>
          Connected
        </div>
      </div>

      {error && (
        <div className="error-message">
          <strong>Error:</strong> {error}
        </div>
      )}

      <div className="transcript-container">
        <h3>What you said:</h3>
        <div className="transcript-box">
          {transcript || (isRecording ? 'Listening...' : 'Click "Start Recording" and speak to test your microphone')}
        </div>
      </div>

      <div className="instructions">
        <h4>Instructions:</h4>
        <ul>
          <li>Click "Start Recording" to begin</li>
          <li>Speak clearly into your microphone</li>
          <li>Your speech will appear in the text box above</li>
          <li>Watch the audio level bar to confirm your mic is working</li>
          <li>Click "Stop Recording" when done</li>
        </ul>
      </div>
    </div>
  );
};

export default AudioTest;