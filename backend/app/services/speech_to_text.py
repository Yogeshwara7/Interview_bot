"""
Speech-to-Text service using Google Cloud Speech API.
"""
import logging
import asyncio
from typing import Optional, Dict, Any, AsyncGenerator, List
from pydantic import BaseModel

# Optional Google Cloud imports
try:
    from google.cloud import speech
    from google.api_core import exceptions as google_exceptions
    GOOGLE_CLOUD_AVAILABLE = True
except ImportError:
    speech = None
    google_exceptions = None
    GOOGLE_CLOUD_AVAILABLE = False

try:
    from ..core.config import settings
    from ..core.google_cloud import google_clients
except ImportError:
    settings = None
    google_clients = None

from ..models.voice_models import TranscriptionResult, AudioQualityMetrics

logger = logging.getLogger(__name__)

class STTProcessingError(Exception):
    """Raised when speech recognition fails."""
    pass

class SpeechToTextService:
    """Service for converting speech to text using Google Cloud Speech API."""
    
    def __init__(self):
        if not GOOGLE_CLOUD_AVAILABLE or not google_clients:
            logger.warning("Google Cloud Speech API not available - STT service will use mock responses")
            self.client = None
            self.config = None
        else:
            self.client = google_clients.speech_client
            self.config = self._create_recognition_config()
    
    def _create_recognition_config(self):
        """Create recognition configuration for STT."""
        if not GOOGLE_CLOUD_AVAILABLE or not speech or not settings:
            return None
            
        return speech.RecognitionConfig(
            encoding=getattr(speech.RecognitionConfig.AudioEncoding, settings.stt_encoding),
            sample_rate_hertz=settings.stt_sample_rate,
            language_code=settings.stt_language_code,
            enable_automatic_punctuation=True,
            enable_word_confidence=True,
            enable_word_time_offsets=False,
            max_alternatives=3,
            # Enhanced for interview context
            use_enhanced=True,
            model="latest_long",
            # Add profanity filter for professional context
            profanity_filter=True,
        )
    
    async def transcribe_audio(self, audio_data: bytes, language_code: Optional[str] = None) -> TranscriptionResult:
        """
        Transcribe audio data to text.
        
        Args:
            audio_data: Raw audio bytes
            language_code: Optional language override
            
        Returns:
            TranscriptionResult with transcript and metadata
            
        Raises:
            STTProcessingError: If transcription fails
        """
        import time
        start_time = time.time()
        
        # Validate audio format first
        validation = self.validate_audio_format(audio_data)
        if not validation["is_valid"]:
            raise STTProcessingError(f"Invalid audio format: {validation['recommendations'][0]}")
        
        # Return mock response if Google Cloud is not available
        if not GOOGLE_CLOUD_AVAILABLE or not self.client:
            logger.info("Using mock STT response - Google Cloud Speech API not available")
            return TranscriptionResult(
                transcript="This is a mock transcription response for interview testing.",
                confidence=0.95,
                language_detected=language_code or "en-US",
                processing_time=0.1,
                audio_quality=AudioQualityMetrics(
                    signal_to_noise_ratio=0.8,
                    clarity_score=0.9,
                    background_noise_level=0.1,
                    recommended_improvements=[
                        "Install Google Cloud Speech API for real transcription",
                        "Ensure clear speech with minimal background noise"
                    ]
                )
            )
        
        try:
            # Update config if language override provided
            config = self.config
            if language_code:
                config = speech.RecognitionConfig(
                    encoding=config.encoding,
                    sample_rate_hertz=config.sample_rate_hertz,
                    language_code=language_code,
                    enable_automatic_punctuation=config.enable_automatic_punctuation,
                    enable_word_confidence=config.enable_word_confidence,
                    max_alternatives=config.max_alternatives,
                    use_enhanced=config.use_enhanced,
                    model=config.model,
                    profanity_filter=config.profanity_filter,
                )
            
            # Create audio object
            audio = speech.RecognitionAudio(content=audio_data)
            
            # Create the recognition request
            request = speech.RecognizeRequest(
                config=config,
                audio=audio
            )
            
            # Perform transcription in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, 
                self.client.recognize,
                request
            )
            
            processing_time = time.time() - start_time
            
            if not response.results:
                raise STTProcessingError("No speech detected in audio")
            
            # Get the best result
            result = response.results[0]
            if not result.alternatives:
                raise STTProcessingError("No transcription alternatives found")
            
            best_alternative = result.alternatives[0]
            
            # Extract alternatives for potential user review
            alternatives = []
            for alt in result.alternatives[1:]:  # Skip the first one (best)
                alternatives.append({
                    "transcript": alt.transcript,
                    "confidence": alt.confidence
                })
            
            # Extract word-level confidence scores if available
            word_confidence_scores = []
            if hasattr(best_alternative, 'words') and best_alternative.words:
                for word_info in best_alternative.words:
                    word_confidence_scores.append({
                        "word": word_info.word,
                        "confidence": word_info.confidence,
                        "start_time": word_info.start_time.total_seconds() if hasattr(word_info, 'start_time') else 0,
                        "end_time": word_info.end_time.total_seconds() if hasattr(word_info, 'end_time') else 0
                    })
            
            return TranscriptionResult(
                transcript=best_alternative.transcript.strip(),
                confidence=best_alternative.confidence,
                processing_time=processing_time,
                language_detected=language_code or settings.stt_language_code,
                alternatives=alternatives,
                word_confidence_scores=word_confidence_scores
            )
            
        except google_exceptions.GoogleAPIError as e:
            logger.error(f"Google API error during transcription: {e}")
            raise STTProcessingError(f"Google API error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during transcription: {e}")
            raise STTProcessingError(f"Transcription failed: {str(e)}")
    
    async def transcribe_streaming(self, audio_stream) -> AsyncGenerator[str, None]:
        """
        Perform streaming transcription (for future real-time implementation).
        
        Args:
            audio_stream: Stream of audio data
            
        Yields:
            Partial transcription results
        """
        # Placeholder for streaming implementation
        # This would be used for real-time transcription during speaking
        raise NotImplementedError("Streaming transcription not yet implemented")
    
    def prepare_streaming_config(self) -> Dict[str, Any]:
        """
        Prepare configuration for streaming transcription.
        
        Returns:
            Dictionary with streaming configuration parameters
        """
        if not GOOGLE_CLOUD_AVAILABLE or not speech:
            return {
                "available": False,
                "reason": "Google Cloud Speech API not available"
            }
        
        streaming_config = {
            "available": True,
            "config": {
                "encoding": settings.stt_encoding,
                "sample_rate_hertz": settings.stt_sample_rate,
                "language_code": settings.stt_language_code,
                "enable_automatic_punctuation": True,
                "interim_results": True,  # Enable partial results
                "single_utterance": False,  # Allow continuous speech
                "max_alternatives": 1,  # Reduce for real-time performance
                "use_enhanced": True
            },
            "streaming_limit_seconds": 305,  # Google's streaming limit
            "chunk_size_bytes": 1024,  # Recommended chunk size
            "recommended_sample_rate": 16000
        }
        
        return streaming_config
    
    def validate_streaming_requirements(self) -> Dict[str, Any]:
        """
        Validate system requirements for streaming transcription.
        
        Returns:
            Dictionary with validation results and requirements
        """
        validation = {
            "meets_requirements": True,
            "issues": [],
            "recommendations": []
        }
        
        # Check Google Cloud availability
        if not GOOGLE_CLOUD_AVAILABLE:
            validation["meets_requirements"] = False
            validation["issues"].append("Google Cloud Speech API not installed")
            validation["recommendations"].append("Install google-cloud-speech package")
        
        # Check configuration
        if not settings or not settings.stt_sample_rate:
            validation["meets_requirements"] = False
            validation["issues"].append("STT configuration not properly set")
            validation["recommendations"].append("Configure STT settings in environment variables")
        
        # Performance recommendations
        validation["recommendations"].extend([
            "Use WebRTC for optimal audio capture",
            "Implement audio buffering for smooth streaming",
            "Consider using WebSocket for real-time communication",
            "Monitor network latency for streaming quality"
        ])
        
        return validation
    
    def validate_audio_format(self, audio_data: bytes) -> Dict[str, Any]:
        """
        Validate audio format and provide recommendations.
        
        Args:
            audio_data: Raw audio bytes
            
        Returns:
            Dictionary with validation results and recommendations
        """
        validation_result = {
            "is_valid": True,
            "size_bytes": len(audio_data),
            "recommendations": []
        }
        
        # Check audio size
        max_size = 10 * 1024 * 1024  # 10MB limit for Google Speech API
        if len(audio_data) > max_size:
            validation_result["is_valid"] = False
            validation_result["recommendations"].append(
                f"Audio file too large ({len(audio_data)} bytes). Maximum size is {max_size} bytes."
            )
        
        # Check minimum size
        min_size = 1024  # 1KB minimum
        if len(audio_data) < min_size:
            validation_result["is_valid"] = False
            validation_result["recommendations"].append(
                f"Audio file too small ({len(audio_data)} bytes). Minimum size is {min_size} bytes."
            )
        
        # Add quality recommendations
        if validation_result["is_valid"]:
            validation_result["recommendations"].extend([
                "Ensure clear speech with minimal background noise",
                "Speak at normal pace for best recognition accuracy",
                "Use a good quality microphone if possible"
            ])
        
        return validation_result
    
    def get_supported_languages(self) -> list:
        """Get list of supported language codes."""
        return [
            "en-US", "en-GB", "en-AU", "en-CA", "en-IN",
            "es-ES", "es-US", "fr-FR", "de-DE", "it-IT",
            "pt-BR", "ru-RU", "ja-JP", "ko-KR", "zh-CN"
        ]
    
    def configure_for_interview_context(self) -> None:
        """Configure STT for technical interview context with enhanced vocabulary."""
        if not GOOGLE_CLOUD_AVAILABLE or not speech or not settings:
            return
            
        # Technical terms commonly used in interviews
        technical_phrases = [
            "algorithm", "data structure", "big O notation", "time complexity",
            "space complexity", "recursion", "iteration", "binary search",
            "hash table", "linked list", "binary tree", "graph traversal",
            "dynamic programming", "greedy algorithm", "sorting algorithm",
            "API", "REST", "microservices", "database", "SQL", "NoSQL",
            "JavaScript", "Python", "Java", "React", "Node.js", "Docker",
            "Kubernetes", "AWS", "cloud computing", "machine learning",
            "artificial intelligence", "neural network", "deep learning"
        ]
        
        # Update recognition config with technical vocabulary
        self.config = speech.RecognitionConfig(
            encoding=getattr(speech.RecognitionConfig.AudioEncoding, settings.stt_encoding),
            sample_rate_hertz=settings.stt_sample_rate,
            language_code=settings.stt_language_code,
            enable_automatic_punctuation=True,
            enable_word_confidence=True,
            enable_word_time_offsets=False,
            max_alternatives=3,
            use_enhanced=True,
            model="latest_long",
            profanity_filter=True,
            # Add speech contexts for better technical term recognition
            speech_contexts=[
                speech.SpeechContext(phrases=technical_phrases, boost=10.0)
            ]
        )
    
    def analyze_transcription_quality(self, result: TranscriptionResult) -> Dict[str, Any]:
        """
        Analyze transcription quality and provide improvement suggestions.
        
        Args:
            result: TranscriptionResult to analyze
            
        Returns:
            Dictionary with quality analysis and suggestions
        """
        analysis = {
            "quality_score": 0.0,
            "confidence_level": "low",
            "suggestions": [],
            "technical_terms_detected": 0
        }
        
        # Analyze confidence score
        if result.confidence >= 0.9:
            analysis["confidence_level"] = "high"
            analysis["quality_score"] = 0.9
        elif result.confidence >= 0.7:
            analysis["confidence_level"] = "medium"
            analysis["quality_score"] = 0.7
            analysis["suggestions"].append("Consider speaking more clearly for better recognition")
        else:
            analysis["confidence_level"] = "low"
            analysis["quality_score"] = 0.5
            analysis["suggestions"].extend([
                "Speak more slowly and clearly",
                "Reduce background noise if possible",
                "Move closer to the microphone"
            ])
        
        # Check for technical terms
        technical_keywords = [
            "algorithm", "data", "structure", "complexity", "function",
            "variable", "array", "object", "class", "method", "API",
            "database", "server", "client", "framework", "library"
        ]
        
        transcript_lower = result.transcript.lower()
        detected_terms = sum(1 for term in technical_keywords if term in transcript_lower)
        analysis["technical_terms_detected"] = detected_terms
        
        if detected_terms > 0:
            analysis["suggestions"].append(f"Good use of technical terminology ({detected_terms} terms detected)")
        
        # Check transcript length and completeness
        if len(result.transcript.strip()) < 10:
            analysis["suggestions"].append("Response seems very short - consider providing more detail")
        elif len(result.transcript.strip()) > 500:
            analysis["suggestions"].append("Response is quite long - consider being more concise")
        
        return analysis
    
    def estimate_audio_quality(self, audio_data: bytes) -> AudioQualityMetrics:
        """
        Estimate audio quality from raw audio data.
        
        Args:
            audio_data: Raw audio bytes
            
        Returns:
            AudioQualityMetrics with estimated quality scores
        """
        # Basic audio quality estimation (simplified)
        # In a real implementation, this would use audio analysis libraries
        
        size_kb = len(audio_data) / 1024
        recommendations = []
        
        # Estimate signal quality based on data size and patterns
        if size_kb < 10:
            clarity_score = 0.6
            recommendations.append("Audio seems short - ensure complete responses")
        elif size_kb > 1000:  # Very large file
            clarity_score = 0.7
            recommendations.append("Large audio file - consider compression")
        else:
            clarity_score = 0.8
        
        # Basic noise level estimation (simplified)
        # Real implementation would analyze frequency spectrum
        background_noise = 0.2 if size_kb > 50 else 0.3
        
        # Signal-to-noise ratio estimation
        snr = max(0.5, min(0.95, clarity_score - background_noise))
        
        if clarity_score < 0.7:
            recommendations.extend([
                "Consider using a better microphone",
                "Reduce background noise",
                "Speak closer to the microphone"
            ])
        
        return AudioQualityMetrics(
            signal_to_noise_ratio=snr,
            clarity_score=clarity_score,
            background_noise_level=background_noise,
            recommended_improvements=recommendations
        )
    
    async def transcribe_with_quality_analysis(
        self, 
        audio_data: bytes, 
        language_code: Optional[str] = None
    ) -> tuple[TranscriptionResult, Dict[str, Any]]:
        """
        Transcribe audio and provide quality analysis.
        
        Args:
            audio_data: Raw audio bytes
            language_code: Optional language override
            
        Returns:
            Tuple of (TranscriptionResult, quality_analysis)
        """
        # Perform transcription
        result = await self.transcribe_audio(audio_data, language_code)
        
        # Add audio quality metrics if not already present
        if not result.audio_quality:
            result.audio_quality = self.estimate_audio_quality(audio_data)
        
        # Analyze transcription quality
        quality_analysis = self.analyze_transcription_quality(result)
        
        return result, quality_analysis
    
    async def transcribe_with_retry(
        self, 
        audio_data: bytes, 
        language_code: Optional[str] = None,
        max_retries: int = 2
    ) -> TranscriptionResult:
        """
        Transcribe audio with automatic retry on failure.
        
        Args:
            audio_data: Raw audio bytes
            language_code: Optional language override
            max_retries: Maximum number of retry attempts
            
        Returns:
            TranscriptionResult with transcript and metadata
            
        Raises:
            STTProcessingError: If all retry attempts fail
        """
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                # Try different configurations on retries
                if attempt == 0:
                    # First attempt: standard configuration
                    return await self.transcribe_audio(audio_data, language_code)
                elif attempt == 1:
                    # Second attempt: try with enhanced model disabled
                    logger.info(f"STT retry attempt {attempt}: trying with basic model")
                    return await self._transcribe_with_basic_config(audio_data, language_code)
                else:
                    # Final attempt: try with different language detection
                    logger.info(f"STT retry attempt {attempt}: trying with auto language detection")
                    return await self._transcribe_with_auto_language(audio_data)
                    
            except STTProcessingError as e:
                last_error = e
                logger.warning(f"STT attempt {attempt + 1} failed: {e}")
                
                # Don't retry on validation errors
                if "Invalid audio format" in str(e):
                    raise e
                
                # Wait before retry (exponential backoff)
                if attempt < max_retries:
                    wait_time = 0.5 * (2 ** attempt)  # 0.5s, 1s, 2s...
                    await asyncio.sleep(wait_time)
        
        # All attempts failed
        raise STTProcessingError(f"STT failed after {max_retries + 1} attempts. Last error: {last_error}")
    
    async def _transcribe_with_basic_config(self, audio_data: bytes, language_code: Optional[str] = None) -> TranscriptionResult:
        """Transcribe with basic configuration (fallback for retry)."""
        if not GOOGLE_CLOUD_AVAILABLE or not self.client:
            return await self.transcribe_audio(audio_data, language_code)
        
        # Create basic config without enhanced features
        basic_config = speech.RecognitionConfig(
            encoding=getattr(speech.RecognitionConfig.AudioEncoding, settings.stt_encoding),
            sample_rate_hertz=settings.stt_sample_rate,
            language_code=language_code or settings.stt_language_code,
            enable_automatic_punctuation=True,
            max_alternatives=1,
            use_enhanced=False,  # Disable enhanced model
            model="default"
        )
        
        import time
        start_time = time.time()
        
        audio = speech.RecognitionAudio(content=audio_data)
        
        # Create the recognition request
        request = speech.RecognizeRequest(
            config=basic_config,
            audio=audio
        )
        
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, self.client.recognize, request)
        
        processing_time = time.time() - start_time
        
        if not response.results or not response.results[0].alternatives:
            raise STTProcessingError("No speech detected with basic configuration")
        
        best_alternative = response.results[0].alternatives[0]
        
        return TranscriptionResult(
            transcript=best_alternative.transcript.strip(),
            confidence=best_alternative.confidence,
            processing_time=processing_time,
            language_detected=language_code or settings.stt_language_code,
            alternatives=[]
        )
    
    async def _transcribe_with_auto_language(self, audio_data: bytes) -> TranscriptionResult:
        """Transcribe with automatic language detection (fallback for retry)."""
        if not GOOGLE_CLOUD_AVAILABLE or not self.client:
            return await self.transcribe_audio(audio_data, "en-US")
        
        # Try with multiple common languages
        languages_to_try = ["en-US", "en-GB", "es-US", "fr-FR", "de-DE"]
        
        for lang in languages_to_try:
            try:
                result = await self._transcribe_with_basic_config(audio_data, lang)
                if result.confidence > 0.6:  # Accept if confidence is reasonable
                    logger.info(f"Auto-detected language: {lang} (confidence: {result.confidence})")
                    return result
            except STTProcessingError:
                continue
        
        # If all languages fail, raise error
        raise STTProcessingError("Could not transcribe audio with any supported language")
    
    def get_processing_recommendations(self, processing_time: float, confidence: float) -> List[str]:
        """
        Get recommendations based on processing performance.
        
        Args:
            processing_time: Time taken for processing in seconds
            confidence: Transcription confidence score
            
        Returns:
            List of recommendations for improvement
        """
        recommendations = []
        
        # Performance recommendations
        if processing_time > 2.0:
            recommendations.append("Processing took longer than expected - check network connection")
        elif processing_time > 1.0:
            recommendations.append("Consider using shorter audio segments for faster processing")
        
        # Quality recommendations
        if confidence < 0.7:
            recommendations.extend([
                "Low confidence detected - speak more clearly",
                "Reduce background noise for better recognition",
                "Consider speaking slower and more distinctly"
            ])
        elif confidence < 0.85:
            recommendations.append("Good recognition - minor improvements in clarity could help")
        
        # General recommendations
        recommendations.extend([
            "Use technical terms clearly for better interview assessment",
            "Pause briefly between sentences for better processing"
        ])
        
        return recommendations

# Global service instance
stt_service = SpeechToTextService()