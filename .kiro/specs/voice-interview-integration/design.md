# Voice Interview Integration Design

## Overview

This design document outlines the implementation of real-time voice interaction capabilities for the interview agent. The system will integrate Google's Speech-to-Text, Text-to-Speech, and the existing Gemini LLM to create a natural voice conversation experience while maintaining all existing text-based functionality as fallback.

## Architecture

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                         │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Voice UI      │  │  Audio Manager  │  │  Interview UI   │ │
│  │   Controls      │  │  (Record/Play)  │  │  (Enhanced)     │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │
                        HTTP/WebSocket
                                │
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                         │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Voice API     │  │  Existing APIs  │  │   Audio         │ │
│  │   Endpoints     │  │  (Enhanced)     │  │   Processing    │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   STT Service   │  │  Gemini Engine  │  │   TTS Service   │ │
│  │   (Google)      │  │  (Existing)     │  │   (Google)      │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │
                        Google Cloud APIs
                                │
┌─────────────────────────────────────────────────────────────────┐
│                      Google Cloud Services                      │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Speech-to-Text │  │   Gemini API    │  │  Text-to-Speech │ │
│  │      API        │  │   (Existing)    │  │      API        │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Voice Interaction Flow

```
1. Question Generation
   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
   │   Gemini    │───▶│     TTS     │───▶│   Audio     │
   │  Question   │    │  Synthesis  │    │  Playback   │
   └─────────────┘    └─────────────┘    └─────────────┘

2. Answer Processing
   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
   │   Audio     │───▶│     STT     │───▶│   Gemini    │
   │  Recording  │    │Recognition  │    │ Evaluation  │
   └─────────────┘    └─────────────┘    └─────────────┘
```

## Components and Interfaces

### Frontend Components

#### 1. VoiceInterviewComponent
```typescript
interface VoiceInterviewProps {
  sessionId: string;
  initialQuestion: string;
  onComplete: (result: InterviewResult) => void;
}

interface VoiceState {
  isRecording: boolean;
  isPlaying: boolean;
  isProcessing: boolean;
  currentMode: 'voice' | 'text' | 'hybrid';
  audioLevel: number;
  transcript: string;
}
```

#### 2. AudioManager
```typescript
interface AudioManager {
  startRecording(): Promise<void>;
  stopRecording(): Promise<Blob>;
  playAudio(audioUrl: string): Promise<void>;
  getAudioLevel(): number;
  requestPermissions(): Promise<boolean>;
}
```

#### 3. VoiceControls
```typescript
interface VoiceControlsProps {
  isRecording: boolean;
  isPlaying: boolean;
  onToggleRecording: () => void;
  onReplayQuestion: () => void;
  onSwitchMode: (mode: 'voice' | 'text') => void;
  audioLevel: number;
}
```

### Backend Services

#### 1. Voice API Endpoints
```python
# New voice-specific endpoints
POST /api/voice/process-answer
POST /api/voice/generate-question-audio
GET /api/voice/replay-question/{session_id}
POST /api/voice/switch-mode
```

#### 2. STT Service
```python
class SpeechToTextService:
    def __init__(self):
        self.client = speech.SpeechClient()
        
    async def transcribe_audio(self, audio_data: bytes) -> TranscriptionResult:
        # Convert audio to text using Google STT
        pass
        
    def configure_recognition(self, language: str = "en-US") -> RecognitionConfig:
        # Configure STT settings for interview context
        pass
```

#### 3. TTS Service
```python
class TextToSpeechService:
    def __init__(self):
        self.client = texttospeech.TextToSpeechClient()
        
    async def synthesize_speech(self, text: str, voice_config: VoiceConfig) -> bytes:
        # Convert text to speech using Google TTS
        pass
        
    def get_voice_options(self) -> List[VoiceOption]:
        # Return available voice configurations
        pass
```

#### 4. Enhanced Interview Logic
```python
class VoiceInterviewManager:
    def __init__(self, stt_service: STTService, tts_service: TTSService):
        self.stt = stt_service
        self.tts = tts_service
        
    async def process_voice_answer(self, session_id: str, audio_data: bytes) -> VoiceResponse:
        # Process complete voice interaction cycle
        pass
        
    async def generate_voice_question(self, question_text: str) -> AudioResponse:
        # Generate spoken question
        pass
```

## Data Models

### Voice-Specific Models
```python
class VoiceInteractionLog(BaseModel):
    session_id: str
    timestamp: datetime
    interaction_type: str  # 'question' | 'answer' | 'feedback'
    audio_duration: float
    transcript: str
    confidence_score: float
    processing_time: float

class AudioResponse(BaseModel):
    audio_url: str
    audio_data: Optional[bytes]
    text_content: str
    duration: float
    voice_config: VoiceConfig

class TranscriptionResult(BaseModel):
    transcript: str
    confidence: float
    processing_time: float
    language_detected: str
    
class VoiceConfig(BaseModel):
    voice_name: str  # e.g., "en-US-Neural2-F"
    language_code: str
    speaking_rate: float
    pitch: float
    volume_gain_db: float
```

### Enhanced Existing Models
```python
# Extend existing InterviewSession
class InterviewSession(BaseModel):
    # ... existing fields ...
    voice_enabled: bool = False
    voice_interactions: List[VoiceInteractionLog] = []
    preferred_voice: Optional[VoiceConfig] = None
    audio_quality_metrics: Optional[AudioQualityMetrics] = None

# Extend existing QuestionResponse
class QuestionResponse(BaseModel):
    # ... existing fields ...
    audio_url: Optional[str] = None
    voice_duration: Optional[float] = None
    transcript_confidence: Optional[float] = None
```

## Error Handling

### Error Types and Recovery Strategies

#### 1. Audio Permission Errors
```python
class AudioPermissionError(Exception):
    """Raised when microphone access is denied"""
    recovery_strategy = "fallback_to_text_mode"
```

#### 2. STT Processing Errors
```python
class STTProcessingError(Exception):
    """Raised when speech recognition fails"""
    recovery_strategy = "retry_with_manual_input"
```

#### 3. TTS Generation Errors
```python
class TTSGenerationError(Exception):
    """Raised when speech synthesis fails"""
    recovery_strategy = "display_text_only"
```

#### 4. Network/API Errors
```python
class VoiceAPIError(Exception):
    """Raised when Google Cloud APIs are unavailable"""
    recovery_strategy = "graceful_degradation_to_text"
```

### Error Recovery Flow
```
Error Detected
      │
      ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Log Error │───▶│   Notify    │───▶│  Fallback   │
│             │    │    User     │    │   to Text   │
└─────────────┘    └─────────────┘    └─────────────┘
      │
      ▼
┌─────────────┐
│   Continue  │
│  Interview  │
└─────────────┘
```

## Testing Strategy

### Unit Tests
- STT service accuracy with technical terms
- TTS service voice quality and timing
- Audio processing pipeline reliability
- Error handling and recovery mechanisms

### Integration Tests
- End-to-end voice interaction flow
- Fallback mechanisms between voice and text
- Google Cloud API integration
- Cross-browser audio compatibility

### Performance Tests
- Latency measurements for complete voice cycle
- Concurrent user voice processing
- Audio quality under different network conditions
- Memory usage during extended voice sessions

### User Acceptance Tests
- Voice clarity and naturalness
- Interview flow smoothness
- Accessibility compliance
- Multi-device compatibility

## Security and Privacy Considerations

### Audio Data Handling
- Audio data encrypted in transit
- Temporary audio storage with automatic cleanup
- No permanent audio storage without explicit consent
- Compliance with data protection regulations

### Google Cloud Security
- Service account credentials secured
- API key rotation strategy
- Rate limiting and quota management
- Audit logging for all voice interactions

### Privacy Controls
- Clear consent for microphone access
- Option to disable voice features
- Transcript review and correction capabilities
- Data retention policy for voice interactions

## Performance Optimization

### Latency Optimization
- Audio streaming for real-time processing
- Parallel processing of STT and TTS
- Caching of common TTS responses
- Connection pooling for Google APIs

### Resource Management
- Audio compression for network efficiency
- Memory management for audio buffers
- CPU optimization for audio processing
- Bandwidth adaptation based on connection quality

### Scalability Considerations
- Horizontal scaling of voice processing services
- Load balancing for Google API requests
- Queue management for concurrent voice sessions
- Monitoring and alerting for voice service health

## Implementation Phases

### Phase 1: Core Voice Infrastructure (Week 1)
- Google Cloud API integration
- Basic STT and TTS services
- Audio recording and playback
- Simple voice UI components

### Phase 2: Enhanced Voice Experience (Week 2)
- Advanced voice controls
- Error handling and fallbacks
- Voice quality optimization
- Performance monitoring

### Phase 3: Production Readiness (Week 3)
- Comprehensive testing
- Security hardening
- Performance optimization
- Documentation and deployment

This design provides a comprehensive foundation for implementing voice capabilities while maintaining the existing interview functionality and ensuring a smooth, reliable user experience.