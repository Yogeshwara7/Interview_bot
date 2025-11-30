"""
Voice-specific API endpoints for interview system.
"""
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import Response
from pydantic import BaseModel
import base64

from ..services.speech_to_text import stt_service, STTProcessingError
from ..services.text_to_speech import tts_service, TTSGenerationError
from ..services.voice_interview_manager import voice_interview_manager, VoiceResponse
from ..models.voice_models import (
    VoiceConfig, AudioResponse, TranscriptionResult, 
    InteractionType, InterviewMode, VoiceInteractionLog
)
from ..db.store import interview_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice", tags=["voice"])

# Request/Response Models
class ProcessAudioRequest(BaseModel):
    session_id: str
    audio_data: str  # Base64 encoded audio
    language_code: Optional[str] = None

class ProcessAudioResponse(BaseModel):
    transcript: str
    confidence: float
    processing_time: float
    evaluation: Optional[dict] = None
    next_question: Optional[str] = None
    next_question_audio: Optional[str] = None  # Base64 encoded audio

class GenerateQuestionAudioRequest(BaseModel):
    text: str
    voice_config: Optional[VoiceConfig] = None
    session_id: Optional[str] = None

class GenerateQuestionAudioResponse(BaseModel):
    audio_base64: str
    duration_estimate: float
    voice_config: VoiceConfig
    cache_used: bool

class SwitchModeRequest(BaseModel):
    session_id: str
    mode: str  # 'voice' | 'text' | 'hybrid'

class VoiceHealthResponse(BaseModel):
    stt_available: bool
    tts_available: bool
    overall_status: str
    message: str

@router.post("/process-answer", response_model=ProcessAudioResponse)
async def process_voice_answer(request: ProcessAudioRequest):
    """
    Process voice answer from candidate.
    
    This endpoint:
    1. Transcribes the audio to text
    2. Evaluates the answer using existing logic
    3. Generates the next question
    4. Converts the next question to speech
    """
    try:
        # Decode audio data
        try:
            audio_bytes = base64.b64decode(request.audio_data)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid audio data: {str(e)}")
        
        # Validate audio format
        validation = stt_service.validate_audio_format(audio_bytes)
        if not validation["is_valid"]:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid audio format: {'; '.join(validation['recommendations'])}"
            )
        
        # Transcribe audio
        try:
            transcription = await stt_service.transcribe_audio(
                audio_bytes, 
                language_code=request.language_code
            )
        except STTProcessingError as e:
            raise HTTPException(status_code=422, detail=f"Speech recognition failed: {str(e)}")
        
        # Use VoiceInterviewManager for complete processing
        try:
            voice_response = await voice_interview_manager.process_voice_answer(
                session_id=request.session_id,
                audio_data=audio_bytes,
                language_code=request.language_code
            )
            
            if voice_response.error_occurred:
                raise HTTPException(status_code=422, detail=voice_response.error_message)
            
            return ProcessAudioResponse(
                transcript=voice_response.transcript,
                confidence=voice_response.confidence,
                processing_time=voice_response.total_processing_time,
                evaluation=voice_response.evaluation,
                next_question=voice_response.next_question,
                next_question_audio=voice_response.next_question_audio
            )
            
        except Exception as e:
            logger.error(f"Error in voice interview processing: {e}")
            raise HTTPException(status_code=500, detail="Voice interview processing failed")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in process_voice_answer: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/generate-question-audio", response_model=GenerateQuestionAudioResponse)
async def generate_question_audio(request: GenerateQuestionAudioRequest):
    """
    Generate audio for a text question.
    """
    try:
        # Validate text input
        validation = tts_service.validate_text_input(request.text)
        if not validation["is_valid"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid text: {'; '.join(validation['recommendations'])}"
            )
        
        # Generate audio
        try:
            audio_response = await tts_service.synthesize_speech(
                text=request.text,
                voice_config=request.voice_config
            )
            
            # Log voice interaction if session provided
            if request.session_id:
                interview_store.add_voice_interaction(
                    session_id=request.session_id,
                    interaction_type="question",
                    transcript=request.text,
                    confidence=1.0,  # TTS always has perfect "confidence"
                    processing_time=0.0  # Measured in synthesis
                )
            
            return GenerateQuestionAudioResponse(
                audio_base64=audio_response.audio_base64,
                duration_estimate=audio_response.duration,
                voice_config=audio_response.voice_config,
                cache_used=audio_response.cache_key is not None
            )
            
        except TTSGenerationError as e:
            raise HTTPException(status_code=422, detail=f"Speech synthesis failed: {str(e)}")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in generate_question_audio: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/replay-question/{session_id}")
async def replay_question(session_id: str):
    """
    Replay the current question audio for a session.
    """
    try:
        session = interview_store.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        current_question = session.get("current_question")
        if not current_question:
            raise HTTPException(status_code=404, detail="No current question found")
        
        # Generate audio for current question
        try:
            audio_response = await tts_service.synthesize_speech(current_question)
            
            # Log replay interaction
            interview_store.add_voice_interaction(
                session_id=session_id,
                interaction_type="replay",
                transcript=current_question,
                confidence=1.0,
                processing_time=0.0
            )
            
            return {
                "audio_base64": audio_response.audio_base64,
                "text": current_question,
                "duration_estimate": audio_response.duration
            }
            
        except TTSGenerationError as e:
            raise HTTPException(status_code=422, detail=f"Speech synthesis failed: {str(e)}")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in replay_question: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/switch-mode")
async def switch_mode(request: SwitchModeRequest):
    """
    Switch interview mode between voice, text, or hybrid.
    """
    try:
        valid_modes = ["voice", "text", "hybrid"]
        if request.mode not in valid_modes:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid mode. Must be one of: {', '.join(valid_modes)}"
            )
        
        session = interview_store.get_session(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Update session mode
        interview_store.update_session_mode(request.session_id, request.mode)
        
        # Log mode switch
        interview_store.add_voice_interaction(
            session_id=request.session_id,
            interaction_type="mode_switch",
            transcript=f"Switched to {request.mode} mode",
            confidence=1.0,
            processing_time=0.0
        )
        
        return {
            "session_id": request.session_id,
            "new_mode": request.mode,
            "message": f"Successfully switched to {request.mode} mode"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in switch_mode: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/health", response_model=VoiceHealthResponse)
async def voice_health_check():
    """
    Check the health of voice services.
    """
    try:
        from ..core.google_cloud import google_clients
        
        health = google_clients.health_check()
        
        overall_status = "healthy" if health["overall"] else "degraded"
        message = "All voice services operational" if health["overall"] else "Some voice services unavailable - text mode available"
        
        return VoiceHealthResponse(
            stt_available=health["speech_client"],
            tts_available=health["tts_client"],
            overall_status=overall_status,
            message=message
        )
        
    except Exception as e:
        logger.error(f"Voice health check failed: {e}")
        return VoiceHealthResponse(
            stt_available=False,
            tts_available=False,
            overall_status="error",
            message=f"Voice services error: {str(e)}"
        )

@router.get("/voice-options")
async def get_voice_options():
    """
    Get available voice options for TTS.
    """
    try:
        return {
            "voices": tts_service.get_voice_options(),
            "supported_languages": stt_service.get_supported_languages()
        }
    except Exception as e:
        logger.error(f"Error getting voice options: {e}")
        raise HTTPException(status_code=500, detail="Failed to get voice options")

@router.get("/cache-stats")
async def get_cache_stats():
    """
    Get TTS cache statistics (for debugging/monitoring).
    """
    try:
        return tts_service.get_cache_stats()
    except Exception as e:
        logger.error(f"Error getting cache stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get cache statistics")

@router.post("/clear-cache")
async def clear_tts_cache():
    """
    Clear TTS cache (for debugging/maintenance).
    """
    try:
        tts_service.clear_cache()
        return {"message": "TTS cache cleared successfully"}
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear cache")