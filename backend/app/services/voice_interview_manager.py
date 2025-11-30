"""
Voice Interview Manager - Orchestrates complete voice interaction cycles.
"""
import logging
import asyncio
from typing import Dict, Any, Optional
from pydantic import BaseModel

from .speech_to_text import stt_service, TranscriptionResult, STTProcessingError
from .text_to_speech import tts_service, VoiceConfig, AudioResponse, TTSGenerationError
from .evaluator import evaluate_answer
from .question_gen import generate_question
from ..db.store import interview_store

logger = logging.getLogger(__name__)

class VoiceResponse(BaseModel):
    """Complete voice interaction response."""
    # Transcription results
    transcript: str
    confidence: float
    transcription_time: float
    
    # Evaluation results
    evaluation: Dict[str, Any]
    evaluation_time: float
    
    # Next question (if interview continues)
    next_question: Optional[str] = None
    next_question_audio: Optional[str] = None  # Base64 encoded
    question_generation_time: float = 0.0
    tts_generation_time: float = 0.0
    
    # Overall metrics
    total_processing_time: float
    interview_complete: bool = False
    error_occurred: bool = False
    error_message: Optional[str] = None

class VoiceQuestionResponse(BaseModel):
    """Response for voice question generation."""
    question_text: str
    audio_base64: str
    duration_estimate: float
    voice_config: VoiceConfig
    generation_time: float
    cache_used: bool

class VoiceInterviewError(Exception):
    """Raised when voice interview processing fails."""
    pass

class VoiceInterviewManager:
    """
    Manages complete voice interview interactions.
    
    This service orchestrates the full cycle:
    1. Audio transcription (STT)
    2. Answer evaluation (Gemini)
    3. Next question generation (Gemini)
    4. Question audio synthesis (TTS)
    """
    
    def __init__(self):
        self.stt = stt_service
        self.tts = tts_service
        # Using evaluate_answer function directly
        # Using generate_question function directly
        self.store = interview_store
    
    async def process_voice_answer(
        self, 
        session_id: str, 
        audio_data: bytes,
        language_code: Optional[str] = None,
        voice_config: Optional[VoiceConfig] = None
    ) -> VoiceResponse:
        """
        Process complete voice answer cycle.
        
        Args:
            session_id: Interview session ID
            audio_data: Raw audio bytes from candidate
            language_code: Optional language override for STT
            voice_config: Optional voice configuration for TTS
            
        Returns:
            VoiceResponse with complete interaction results
            
        Raises:
            VoiceInterviewError: If processing fails
        """
        import time
        start_time = time.time()
        
        response = VoiceResponse(
            transcript="",
            confidence=0.0,
            transcription_time=0.0,
            evaluation={},
            evaluation_time=0.0,
            total_processing_time=0.0
        )
        
        try:
            # Get session data
            session = self.store.get_session(session_id)
            if not session:
                raise VoiceInterviewError(f"Session {session_id} not found")
            
            # Step 1: Transcribe audio
            logger.info(f"Starting STT for session {session_id}")
            stt_start = time.time()
            
            try:
                transcription = await self.stt.transcribe_audio(audio_data, language_code)
                response.transcript = transcription.transcript
                response.confidence = transcription.confidence
                response.transcription_time = time.time() - stt_start
                
                logger.info(f"STT completed: '{transcription.transcript[:50]}...' (confidence: {transcription.confidence:.2f})")
                
            except STTProcessingError as e:
                response.error_occurred = True
                response.error_message = f"Speech recognition failed: {str(e)}"
                response.total_processing_time = time.time() - start_time
                return response
            
            # Step 2: Evaluate answer
            logger.info(f"Starting evaluation for session {session_id}")
            eval_start = time.time()
            
            try:
                current_question = session.get("current_question", "")
                job_role = session.get("role", "")
                context = {
                    "job_description": session.get("job_description", ""),
                    "history": session.get("history", []),
                    "current_difficulty": session.get("current_difficulty", "medium")
                }
                
                evaluation = evaluate_answer(
                    question=current_question,
                    answer=transcription.transcript,
                    job_role=job_role,
                    context=context
                )
                
                response.evaluation = evaluation
                response.evaluation_time = time.time() - eval_start
                
                logger.info(f"Evaluation completed: score={evaluation.get('score', 'N/A')}")
                
            except Exception as e:
                logger.error(f"Evaluation failed: {e}")
                response.error_occurred = True
                response.error_message = f"Answer evaluation failed: {str(e)}"
                response.total_processing_time = time.time() - start_time
                return response
            
            # Step 3: Generate next question (if interview continues)
            if evaluation.get("continue_interview", True) and not evaluation.get("interview_complete", False):
                logger.info(f"Generating next question for session {session_id}")
                question_start = time.time()
                
                try:
                    # Update context with current answer
                    updated_history = session.get("history", [])
                    updated_history.append({
                        "question": current_question,
                        "answer": transcription.transcript,
                        "evaluation": evaluation,
                        "timestamp": time.time()
                    })
                    
                    next_question = generate_question(
                        role=job_role,
                        history=updated_history,
                        difficulty=context.get("current_difficulty", "medium"),
                        job_description=context.get("job_description", "")
                    )
                    
                    response.next_question = next_question
                    response.question_generation_time = time.time() - question_start
                    
                    logger.info(f"Next question generated: '{next_question[:50]}...'")
                    
                    # Step 4: Convert question to speech
                    if next_question:
                        logger.info(f"Starting TTS for next question")
                        tts_start = time.time()
                        
                        try:
                            audio_response = await self.tts.synthesize_speech(
                                text=next_question,
                                voice_config=voice_config
                            )
                            
                            response.next_question_audio = audio_response.audio_base64
                            response.tts_generation_time = time.time() - tts_start
                            
                            logger.info(f"TTS completed: {audio_response.duration:.1f}s duration")
                            
                        except TTSGenerationError as e:
                            logger.warning(f"TTS failed, continuing without audio: {e}")
                            # Don't fail the entire process for TTS errors
                            # The frontend can fall back to text-only mode
                    
                    # Update session with new question and history
                    self.store.update_session(session_id, {
                        "current_question": next_question,
                        "history": updated_history
                    })
                    
                except Exception as e:
                    logger.error(f"Question generation failed: {e}")
                    # Don't fail for question generation errors - interview can continue
                    response.error_message = f"Question generation failed: {str(e)}"
            
            else:
                # Interview is complete
                response.interview_complete = True
                logger.info(f"Interview completed for session {session_id}")
                
                # Update session status
                self.store.update_session(session_id, {
                    "status": "completed",
                    "completion_time": time.time()
                })
            
            # Log voice interaction
            self.store.add_voice_interaction(
                session_id=session_id,
                interaction_type="complete_cycle",
                transcript=transcription.transcript,
                confidence=transcription.confidence,
                processing_time=response.transcription_time
            )
            
            response.total_processing_time = time.time() - start_time
            logger.info(f"Voice interaction completed in {response.total_processing_time:.2f}s")
            
            return response
            
        except Exception as e:
            logger.error(f"Unexpected error in voice processing: {e}")
            response.error_occurred = True
            response.error_message = f"Voice processing failed: {str(e)}"
            response.total_processing_time = time.time() - start_time
            return response
    
    async def generate_voice_question(
        self,
        session_id: str,
        question_text: Optional[str] = None,
        voice_config: Optional[VoiceConfig] = None
    ) -> VoiceQuestionResponse:
        """
        Generate voice question for a session.
        
        Args:
            session_id: Interview session ID
            question_text: Optional question text (generates new if None)
            voice_config: Optional voice configuration
            
        Returns:
            VoiceQuestionResponse with audio and metadata
            
        Raises:
            VoiceInterviewError: If generation fails
        """
        import time
        start_time = time.time()
        
        try:
            # Get or generate question text
            if question_text is None:
                session = self.store.get_session(session_id)
                if not session:
                    raise VoiceInterviewError(f"Session {session_id} not found")
                
                # Generate new question
                job_role = session.get("role", "")
                history = session.get("history", [])
                previous_questions = [item["question"] for item in history]
                
                question_text = generate_question(
                    role=job_role,
                    history=history,
                    difficulty=session.get("current_difficulty", "medium"),
                    job_description=session.get("job_description", "")
                )
            
            # Generate audio
            audio_response = await self.tts.synthesize_speech(
                text=question_text,
                voice_config=voice_config
            )
            
            generation_time = time.time() - start_time
            
            # Update session with new question
            self.store.update_session(session_id, {
                "current_question": question_text
            })
            
            # Log voice interaction
            self.store.add_voice_interaction(
                session_id=session_id,
                interaction_type="question_generation",
                transcript=question_text,
                confidence=1.0,  # Generated text has perfect "confidence"
                processing_time=generation_time
            )
            
            return VoiceQuestionResponse(
                question_text=question_text,
                audio_base64=audio_response.audio_base64,
                duration_estimate=audio_response.duration,
                voice_config=audio_response.voice_config,
                generation_time=generation_time,
                cache_used=audio_response.cache_key is not None
            )
            
        except Exception as e:
            logger.error(f"Voice question generation failed: {e}")
            raise VoiceInterviewError(f"Voice question generation failed: {str(e)}")
    
    async def handle_voice_error_recovery(
        self,
        session_id: str,
        error_type: str,
        fallback_text: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Handle voice processing errors with graceful fallback.
        
        Args:
            session_id: Interview session ID
            error_type: Type of error ('stt', 'tts', 'evaluation', 'generation')
            fallback_text: Optional fallback text for processing
            
        Returns:
            Recovery response with fallback options
        """
        try:
            session = self.store.get_session(session_id)
            if not session:
                return {"error": "Session not found"}
            
            recovery_response = {
                "session_id": session_id,
                "error_type": error_type,
                "recovery_options": [],
                "fallback_mode": "text"
            }
            
            if error_type == "stt":
                recovery_response["recovery_options"] = [
                    "Switch to text input mode",
                    "Try recording again with better audio quality",
                    "Check microphone permissions"
                ]
                
            elif error_type == "tts":
                recovery_response["recovery_options"] = [
                    "Continue with text-only questions",
                    "Try different voice settings",
                    "Check network connection"
                ]
                
            elif error_type == "evaluation":
                recovery_response["recovery_options"] = [
                    "Retry with manual text input",
                    "Continue interview with simplified evaluation",
                    "Contact support if issue persists"
                ]
                
            elif error_type == "generation":
                recovery_response["recovery_options"] = [
                    "Use predefined questions",
                    "Manual interviewer intervention",
                    "Restart interview session"
                ]
            
            # Log error recovery
            self.store.add_voice_interaction(
                session_id=session_id,
                interaction_type="error_recovery",
                transcript=f"Error recovery for {error_type}",
                confidence=0.0,
                processing_time=0.0
            )
            
            return recovery_response
            
        except Exception as e:
            logger.error(f"Error recovery handling failed: {e}")
            return {
                "error": "Error recovery failed",
                "message": str(e),
                "fallback_mode": "text"
            }

# Global service instance
voice_interview_manager = VoiceInterviewManager()