"""
Voice-specific data models for the interview system.
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum

class InteractionType(str, Enum):
    """Types of voice interactions."""
    QUESTION = "question"
    ANSWER = "answer"
    FEEDBACK = "feedback"
    REPLAY = "replay"
    MODE_SWITCH = "mode_switch"
    ERROR_RECOVERY = "error_recovery"
    COMPLETE_CYCLE = "complete_cycle"

class InterviewMode(str, Enum):
    """Interview interaction modes."""
    VOICE = "voice"
    TEXT = "text"
    HYBRID = "hybrid"

class VoiceInteractionLog(BaseModel):
    """Log entry for voice interactions."""
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    interaction_type: InteractionType
    audio_duration: Optional[float] = None
    transcript: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    processing_time: float = Field(ge=0.0)
    
    # Additional metadata
    language_detected: Optional[str] = None
    voice_name_used: Optional[str] = None
    cache_hit: Optional[bool] = None
    error_message: Optional[str] = None
    
    class Config:
        use_enum_values = True

class AudioQualityMetrics(BaseModel):
    """Metrics for audio quality assessment."""
    signal_to_noise_ratio: Optional[float] = None
    audio_level: Optional[float] = None
    clarity_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    background_noise_level: Optional[float] = None
    recommended_improvements: List[str] = []
    
    @validator('clarity_score')
    def validate_clarity_score(cls, v):
        if v is not None and (v < 0.0 or v > 1.0):
            raise ValueError('Clarity score must be between 0.0 and 1.0')
        return v

class VoiceConfig(BaseModel):
    """Configuration for TTS voice synthesis."""
    voice_name: str = "en-US-Neural2-F"
    language_code: str = "en-US"
    speaking_rate: float = Field(1.0, ge=0.25, le=4.0)
    pitch: float = Field(0.0, ge=-20.0, le=20.0)
    volume_gain_db: float = Field(0.0, ge=-96.0, le=16.0)
    
    @validator('speaking_rate')
    def validate_speaking_rate(cls, v):
        if not 0.25 <= v <= 4.0:
            raise ValueError('Speaking rate must be between 0.25 and 4.0')
        return v
    
    @validator('pitch')
    def validate_pitch(cls, v):
        if not -20.0 <= v <= 20.0:
            raise ValueError('Pitch must be between -20.0 and 20.0')
        return v
    
    @validator('volume_gain_db')
    def validate_volume_gain(cls, v):
        if not -96.0 <= v <= 16.0:
            raise ValueError('Volume gain must be between -96.0 and 16.0 dB')
        return v

class AudioResponse(BaseModel):
    """Response containing synthesized audio."""
    audio_url: Optional[str] = None
    audio_data: Optional[bytes] = None
    audio_base64: Optional[str] = None
    text_content: str
    duration: float = Field(ge=0.0)
    voice_config: VoiceConfig
    cache_key: Optional[str] = None
    generation_time: float = Field(ge=0.0)
    
    class Config:
        arbitrary_types_allowed = True

class TranscriptionResult(BaseModel):
    """Result of speech transcription."""
    transcript: str
    confidence: float = Field(ge=0.0, le=1.0)
    processing_time: float = Field(ge=0.0)
    language_detected: str
    alternatives: List[Dict[str, Any]] = []
    
    # Audio analysis
    audio_quality: Optional[AudioQualityMetrics] = None
    word_confidence_scores: List[Dict[str, float]] = []
    
    @validator('confidence')
    def validate_confidence(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('Confidence must be between 0.0 and 1.0')
        return v

class VoiceSessionMetrics(BaseModel):
    """Aggregated metrics for a voice interview session."""
    session_id: str
    total_interactions: int = 0
    total_voice_time: float = 0.0
    total_processing_time: float = 0.0
    average_confidence: float = 0.0
    
    # Interaction breakdown
    questions_asked: int = 0
    answers_given: int = 0
    replays_requested: int = 0
    mode_switches: int = 0
    errors_encountered: int = 0
    
    # Quality metrics
    average_audio_quality: Optional[float] = None
    cache_hit_rate: float = 0.0
    
    # Performance metrics
    average_stt_time: float = 0.0
    average_tts_time: float = 0.0
    average_evaluation_time: float = 0.0
    
    # User experience
    user_satisfaction_indicators: Dict[str, Any] = {}

class EnhancedInterviewSession(BaseModel):
    """Extended interview session with voice capabilities."""
    # Base session fields
    id: str
    job_id: str
    candidate_name: str
    candidate_email: str
    role: str
    job_description: str
    status: str = "active"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Interview content
    history: List[Dict[str, Any]] = []
    current_question: Optional[str] = None
    current_difficulty: str = "medium"
    
    # Voice-specific fields
    voice_enabled: bool = False
    interview_mode: InterviewMode = InterviewMode.TEXT
    voice_interactions: List[VoiceInteractionLog] = []
    preferred_voice: Optional[VoiceConfig] = None
    audio_quality_metrics: Optional[AudioQualityMetrics] = None
    voice_session_metrics: Optional[VoiceSessionMetrics] = None
    
    # Voice settings
    language_preference: str = "en-US"
    accessibility_settings: Dict[str, Any] = {}
    
    class Config:
        use_enum_values = True

class VoiceErrorLog(BaseModel):
    """Log entry for voice processing errors."""
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    error_type: str  # 'stt', 'tts', 'evaluation', 'generation', 'network'
    error_message: str
    error_details: Optional[Dict[str, Any]] = None
    
    # Context
    interaction_context: Optional[Dict[str, Any]] = None
    recovery_action: Optional[str] = None
    user_impact: str = "low"  # 'low', 'medium', 'high'
    
    # Resolution
    resolved: bool = False
    resolution_time: Optional[datetime] = None
    resolution_method: Optional[str] = None

class VoiceAnalytics(BaseModel):
    """Analytics data for voice interview performance."""
    session_id: str
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Performance metrics
    total_latency_ms: float
    stt_latency_ms: float
    tts_latency_ms: float
    evaluation_latency_ms: float
    
    # Quality metrics
    average_transcription_confidence: float
    audio_quality_score: Optional[float] = None
    
    # Usage patterns
    voice_usage_percentage: float  # % of interview conducted via voice
    mode_switches: int
    error_rate: float
    
    # User behavior
    replay_requests: int
    manual_corrections: int
    fallback_to_text_count: int
    
    # Technical metrics
    cache_efficiency: float
    bandwidth_usage_mb: float
    processing_efficiency_score: float

class VoiceCapabilities(BaseModel):
    """System voice capabilities and limitations."""
    stt_available: bool = True
    tts_available: bool = True
    supported_languages: List[str] = []
    available_voices: List[Dict[str, Any]] = []
    
    # Limitations
    max_audio_duration_seconds: int = 300
    max_text_length_chars: int = 5000
    supported_audio_formats: List[str] = ["webm", "mp3", "wav"]
    
    # Performance characteristics
    typical_stt_latency_ms: float = 600
    typical_tts_latency_ms: float = 400
    typical_end_to_end_latency_ms: float = 1500
    
    # Quality settings
    recommended_sample_rate: int = 16000
    recommended_bit_rate: int = 128000

class VoicePreferences(BaseModel):
    """User preferences for voice interactions."""
    session_id: str
    
    # Voice settings
    preferred_voice_name: str = "en-US-Neural2-F"
    speaking_rate: float = Field(1.0, ge=0.25, le=4.0)
    volume_preference: float = Field(1.0, ge=0.1, le=2.0)
    
    # Interaction preferences
    auto_play_questions: bool = True
    show_transcripts: bool = True
    confirm_transcriptions: bool = False
    
    # Accessibility
    hearing_assistance: bool = False
    speech_assistance: bool = False
    visual_indicators: bool = True
    
    # Quality settings
    audio_quality_preference: str = "balanced"  # 'speed', 'balanced', 'quality'
    noise_cancellation: bool = True

# Utility functions for model operations
def create_voice_interaction_log(
    session_id: str,
    interaction_type: InteractionType,
    transcript: str,
    confidence: float,
    processing_time: float,
    **kwargs
) -> VoiceInteractionLog:
    """Create a voice interaction log entry."""
    return VoiceInteractionLog(
        session_id=session_id,
        interaction_type=interaction_type,
        transcript=transcript,
        confidence_score=confidence,
        processing_time=processing_time,
        **kwargs
    )

def calculate_session_metrics(interactions: List[VoiceInteractionLog]) -> VoiceSessionMetrics:
    """Calculate aggregated metrics from voice interactions."""
    if not interactions:
        return VoiceSessionMetrics(session_id="", total_interactions=0)
    
    session_id = interactions[0].session_id
    total_interactions = len(interactions)
    
    # Calculate aggregates
    total_processing_time = sum(i.processing_time for i in interactions)
    total_voice_time = sum(i.audio_duration or 0 for i in interactions)
    confidences = [i.confidence_score for i in interactions if i.confidence_score > 0]
    average_confidence = sum(confidences) / len(confidences) if confidences else 0.0
    
    # Count interaction types
    questions_asked = len([i for i in interactions if i.interaction_type == InteractionType.QUESTION])
    answers_given = len([i for i in interactions if i.interaction_type == InteractionType.ANSWER])
    replays_requested = len([i for i in interactions if i.interaction_type == InteractionType.REPLAY])
    mode_switches = len([i for i in interactions if i.interaction_type == InteractionType.MODE_SWITCH])
    errors_encountered = len([i for i in interactions if i.error_message is not None])
    
    # Calculate cache hit rate
    cache_hits = len([i for i in interactions if i.cache_hit is True])
    cache_hit_rate = cache_hits / total_interactions if total_interactions > 0 else 0.0
    
    return VoiceSessionMetrics(
        session_id=session_id,
        total_interactions=total_interactions,
        total_voice_time=total_voice_time,
        total_processing_time=total_processing_time,
        average_confidence=average_confidence,
        questions_asked=questions_asked,
        answers_given=answers_given,
        replays_requested=replays_requested,
        mode_switches=mode_switches,
        errors_encountered=errors_encountered,
        cache_hit_rate=cache_hit_rate
    )