"""
Text-to-Speech service using Google Cloud Text-to-Speech API.
"""
import logging
import asyncio
import base64
import hashlib
from typing import Optional, Dict, Any, List
from pydantic import BaseModel

# Optional Google Cloud imports
try:
    from google.cloud import texttospeech
    from google.api_core import exceptions as google_exceptions
    GOOGLE_CLOUD_AVAILABLE = True
except ImportError:
    texttospeech = None
    google_exceptions = None
    GOOGLE_CLOUD_AVAILABLE = False

try:
    from ..core.config import settings
    from ..core.google_cloud import google_clients
except ImportError:
    settings = None
    google_clients = None

from ..models.voice_models import VoiceConfig, AudioResponse

logger = logging.getLogger(__name__)

class TTSGenerationError(Exception):
    """Raised when speech synthesis fails."""
    pass

def sanitize_text_for_tts(text: str) -> str:
    """
    Sanitize text for TTS by removing markdown formatting and code symbols.
    
    This prevents TTS from speaking formatting characters that would confuse STT.
    """
    import re
    
    # Remove code blocks (```code```)
    text = re.sub(r'```[\s\S]*?```', '', text)
    
    # Remove inline code (`code`)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    
    # Remove markdown headers (## Header)
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    
    # Remove markdown bold/italic (**bold**, *italic*)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    
    # Remove markdown links [text](url)
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    
    # Remove common code symbols that sound weird when spoken
    replacements = {
        '`': '',
        '```': '',
        '===': ' equals ',
        '!==': ' not equals ',
        '==': ' equals ',
        '!=': ' not equals ',
        '<=': ' less than or equal to ',
        '>=': ' greater than or equal to ',
        '&&': ' and ',
        '||': ' or ',
        '++': ' increment ',
        '--': ' decrement ',
        '=>': ' arrow ',
        '->': ' arrow ',
        '::': ' double colon ',
        '...': ' dot dot dot ',
        '<>': ' angle brackets ',
        '[]': ' square brackets ',
        '{}': ' curly brackets ',
        '()': ' parentheses ',
        '#include': 'include',
        '#import': 'import',
        '#define': 'define',
        'const ': 'constant ',
        'var ': 'variable ',
        'let ': 'let ',
        'function ': 'function ',
        'class ': 'class ',
        'interface ': 'interface ',
        'typeof ': 'type of ',
        'instanceof ': 'instance of ',
    }
    
    for symbol, replacement in replacements.items():
        text = text.replace(symbol, replacement)
    
    # Remove extra whitespace and clean up
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    # Remove any remaining problematic characters
    text = re.sub(r'[`#*_~\[\]{}]', '', text)
    
    # Ensure it ends with proper punctuation for natural speech
    if text and not text[-1] in '.!?':
        text += '?'
    
    return text

class TextToSpeechService:
    """Service for converting text to speech using Google Cloud TTS API."""
    
    def __init__(self):
        if not GOOGLE_CLOUD_AVAILABLE or not google_clients:
            logger.warning("Google Cloud TTS API not available - TTS service will use mock responses")
            self.client = None
            self.default_voice_config = VoiceConfig()  # Use default values
        else:
            self.client = google_clients.tts_client
            self.default_voice_config = VoiceConfig(
                voice_name=settings.tts_voice_name,
                language_code=settings.tts_language_code,
                speaking_rate=settings.tts_speaking_rate,
                pitch=settings.tts_pitch,
                volume_gain_db=settings.tts_volume_gain_db
            )
        # Simple in-memory cache for repeated questions
        self._audio_cache: Dict[str, AudioResponse] = {}
    
    def _create_cache_key(self, text: str, voice_config: VoiceConfig) -> str:
        """Create cache key for audio content."""
        content = f"{text}_{voice_config.voice_name}_{voice_config.speaking_rate}_{voice_config.pitch}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _estimate_duration(self, text: str, speaking_rate: float) -> float:
        """Estimate audio duration based on text length and speaking rate."""
        # Rough estimation: average speaking rate is ~150 words per minute
        words = len(text.split())
        base_duration = (words / 150) * 60  # seconds
        return base_duration / speaking_rate
    
    async def synthesize_speech(
        self, 
        text: str, 
        voice_config: Optional[VoiceConfig] = None,
        use_cache: bool = True
    ) -> AudioResponse:
        """
        Convert text to speech.
        
        Args:
            text: Text to convert to speech
            voice_config: Voice configuration (uses default if None)
            use_cache: Whether to use cached audio for repeated text
            
        Returns:
            AudioResponse with synthesized audio
            
        Raises:
            TTSGenerationError: If synthesis fails
        """
        if not text or not text.strip():
            raise TTSGenerationError("Text cannot be empty")
        
        # Sanitize text for TTS to prevent STT confusion
        original_text = text
        text = sanitize_text_for_tts(text)
        
        if text != original_text:
            logger.info(f"🧹 Text sanitized for TTS: '{original_text[:50]}...' → '{text[:50]}...'")
        
        import time
        start_time = time.time()
        
        # Use default config if none provided
        if voice_config is None:
            voice_config = self.default_voice_config
        
        # Check cache first
        cache_key = self._create_cache_key(text, voice_config)
        if use_cache and cache_key in self._audio_cache:
            logger.info(f"Using cached audio for text: {text[:50]}...")
            cached_response = self._audio_cache[cache_key]
            cached_response.cache_key = cache_key
            return cached_response
        
        # Return mock response if Google Cloud is not available
        if not GOOGLE_CLOUD_AVAILABLE or not self.client:
            logger.info("Using mock TTS response - Google Cloud TTS API not available")
            mock_audio_data = b"mock_audio_data_for_" + text[:20].encode('utf-8', errors='ignore')
            
            audio_response = AudioResponse(
                audio_data=mock_audio_data,
                audio_base64=base64.b64encode(mock_audio_data).decode('utf-8'),
                text_content=text,
                duration=self._estimate_duration(text, voice_config.speaking_rate),
                voice_config=voice_config,
                cache_key=cache_key,
                generation_time=time.time() - start_time
            )
            
            # Cache the mock response
            if use_cache:
                self._audio_cache[cache_key] = audio_response
            
            return audio_response
        
        try:
            # Configure synthesis input
            synthesis_input = texttospeech.SynthesisInput(text=text)
            
            # Configure voice
            voice = texttospeech.VoiceSelectionParams(
                language_code=voice_config.language_code,
                name=voice_config.voice_name
            )
            
            # Configure audio
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
                speaking_rate=voice_config.speaking_rate,
                pitch=voice_config.pitch,
                volume_gain_db=voice_config.volume_gain_db,
                # Optimize for interview context
                effects_profile_id=["telephony-class-application"]
            )
            
            # Create the synthesis request
            request = texttospeech.SynthesizeSpeechRequest(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config
            )
            
            # Perform synthesis in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                self.client.synthesize_speech,
                request
            )
            
            generation_time = time.time() - start_time
            
            # Create response object
            audio_response = AudioResponse(
                audio_data=response.audio_content,
                audio_base64=base64.b64encode(response.audio_content).decode('utf-8'),
                text_content=text,
                duration=self._estimate_duration(text, voice_config.speaking_rate),
                voice_config=voice_config,
                cache_key=cache_key,
                generation_time=generation_time
            )
            
            # Cache the response
            if use_cache:
                self._audio_cache[cache_key] = audio_response
                logger.info(f"Cached audio for text: {text[:50]}...")
            
            return audio_response
            
        except google_exceptions.GoogleAPIError as e:
            logger.error(f"Google API error during TTS synthesis: {e}")
            raise TTSGenerationError(f"Google API error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during TTS synthesis: {e}")
            raise TTSGenerationError(f"Speech synthesis failed: {str(e)}")
    
    def get_voice_options(self) -> List[Dict[str, Any]]:
        """
        Get available voice options for the interview system.
        
        Returns:
            List of voice configurations suitable for interviews
        """
        return [
            {
                "name": "en-US-Neural2-F",
                "display_name": "Female Voice (US)",
                "language_code": "en-US",
                "gender": "FEMALE",
                "description": "Natural female voice, professional tone"
            },
            {
                "name": "en-US-Neural2-D",
                "display_name": "Male Voice (US)",
                "language_code": "en-US", 
                "gender": "MALE",
                "description": "Natural male voice, professional tone"
            },
            {
                "name": "en-GB-Neural2-A",
                "display_name": "Female Voice (UK)",
                "language_code": "en-GB",
                "gender": "FEMALE",
                "description": "British accent, professional tone"
            },
            {
                "name": "en-GB-Neural2-B",
                "display_name": "Male Voice (UK)",
                "language_code": "en-GB",
                "gender": "MALE",
                "description": "British accent, professional tone"
            }
        ]
    
    def create_voice_config(
        self,
        voice_name: str,
        speaking_rate: float = 1.0,
        pitch: float = 0.0,
        volume_gain_db: float = 0.0
    ) -> VoiceConfig:
        """
        Create a voice configuration.
        
        Args:
            voice_name: Name of the voice (e.g., "en-US-Neural2-F")
            speaking_rate: Speaking rate (0.25 to 4.0)
            pitch: Pitch adjustment (-20.0 to 20.0)
            volume_gain_db: Volume gain (-96.0 to 16.0)
            
        Returns:
            VoiceConfig object
        """
        # Extract language code from voice name
        language_code = "-".join(voice_name.split("-")[:2])
        
        return VoiceConfig(
            voice_name=voice_name,
            language_code=language_code,
            speaking_rate=max(0.25, min(4.0, speaking_rate)),
            pitch=max(-20.0, min(20.0, pitch)),
            volume_gain_db=max(-96.0, min(16.0, volume_gain_db))
        )
    
    def validate_text_input(self, text: str) -> Dict[str, Any]:
        """
        Validate text input for TTS synthesis.
        
        Args:
            text: Text to validate
            
        Returns:
            Dictionary with validation results and recommendations
        """
        validation_result = {
            "is_valid": True,
            "character_count": len(text),
            "word_count": len(text.split()),
            "recommendations": []
        }
        
        # Check text length limits
        max_chars = 5000  # Google TTS limit
        if len(text) > max_chars:
            validation_result["is_valid"] = False
            validation_result["recommendations"].append(
                f"Text too long ({len(text)} characters). Maximum is {max_chars} characters."
            )
        
        # Check minimum length
        if len(text.strip()) < 1:
            validation_result["is_valid"] = False
            validation_result["recommendations"].append("Text cannot be empty.")
        
        # Check for optimal interview question length
        word_count = len(text.split())
        if word_count > 50:
            validation_result["recommendations"].append(
                f"Question is quite long ({word_count} words). Consider breaking into shorter segments."
            )
        elif word_count < 5:
            validation_result["recommendations"].append(
                f"Question is very short ({word_count} words). Ensure it's complete."
            )
        
        # Add quality recommendations
        if validation_result["is_valid"]:
            validation_result["recommendations"].extend([
                "Use clear, professional language",
                "Avoid excessive punctuation that might affect speech rhythm",
                "Consider pauses with commas for natural speech flow"
            ])
        
        return validation_result
    
    def clear_cache(self):
        """Clear the audio cache."""
        self._audio_cache.clear()
        logger.info("TTS audio cache cleared")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_size = sum(len(response.audio_data) for response in self._audio_cache.values())
        return {
            "cached_items": len(self._audio_cache),
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2)
        }
    
    async def synthesize_interview_question(
        self, 
        question_text: str, 
        voice_config: Optional[VoiceConfig] = None,
        add_pauses: bool = True
    ) -> AudioResponse:
        """
        Synthesize interview question with optimized speech patterns.
        
        Args:
            question_text: The interview question text
            voice_config: Voice configuration (uses default if None)
            add_pauses: Whether to add natural pauses for better comprehension
            
        Returns:
            AudioResponse with synthesized question audio
        """
        # Optimize text for interview context
        optimized_text = self._optimize_question_text(question_text, add_pauses)
        
        # Use slightly slower speaking rate for questions to ensure clarity
        if voice_config is None:
            voice_config = self.default_voice_config
        
        # Create interview-optimized voice config
        interview_config = VoiceConfig(
            voice_name=voice_config.voice_name,
            language_code=voice_config.language_code,
            speaking_rate=max(0.8, voice_config.speaking_rate * 0.9),  # Slightly slower
            pitch=voice_config.pitch,
            volume_gain_db=voice_config.volume_gain_db
        )
        
        return await self.synthesize_speech(optimized_text, interview_config)
    
    def _optimize_question_text(self, text: str, add_pauses: bool = True) -> str:
        """
        Optimize question text for natural conversational speech synthesis.
        
        Args:
            text: Original question text
            add_pauses: Whether to add natural pauses
            
        Returns:
            Optimized text for natural conversation TTS
        """
        optimized = text.strip()
        
        if add_pauses:
            # Add conversational intros to make it feel more human
            if not any(optimized.lower().startswith(starter.lower()) for starter in [
                "hi", "hello", "great", "excellent", "now", "let's", "so", "alright", "okay"
            ]):
                # Add a natural conversation starter
                conversation_starters = [
                    "Alright, ",
                    "Great! Now, ",
                    "Perfect. ",
                    "Excellent. So, ",
                    "Okay, "
                ]
                import random
                starter = random.choice(conversation_starters)
                optimized = starter + optimized.lower()
                # Capitalize first letter after starter
                words = optimized.split()
                if len(words) > 1:
                    words[1] = words[1].capitalize()
                    optimized = " ".join(words)
            
            # Add natural pauses after question starters
            question_starters = [
                "Tell me about", "Describe", "Explain", "What is", "How would you",
                "Can you", "Have you", "Why do you", "When did you", "Walk me through"
            ]
            
            for starter in question_starters:
                if starter.lower() in optimized.lower():
                    # Add a slight pause after the question starter
                    optimized = optimized.replace(starter, starter + ",", 1)
                    break
            
            # Add pauses for better conversational flow
            optimized = optimized.replace(" and ", ", and ")
            optimized = optimized.replace(" or ", ", or ")
            optimized = optimized.replace(" but ", ", but ")
            
            # Add thinking pauses for complex questions
            complex_indicators = ["algorithm", "architecture", "design pattern", "optimization", "complexity"]
            if any(indicator in optimized.lower() for indicator in complex_indicators):
                # Add a brief pause before complex topics
                for indicator in complex_indicators:
                    if indicator in optimized.lower():
                        optimized = optimized.replace(indicator, f"... {indicator}")
                        break
            
            # Ensure proper ending punctuation for natural speech
            if not optimized.endswith(('.', '?', '!')):
                optimized += "?"
        
        return optimized
    
    async def synthesize_feedback(
        self, 
        feedback_text: str, 
        feedback_type: str = "neutral",
        voice_config: Optional[VoiceConfig] = None
    ) -> AudioResponse:
        """
        Synthesize feedback with appropriate tone and pacing.
        
        Args:
            feedback_text: The feedback text
            feedback_type: Type of feedback ("positive", "negative", "neutral")
            voice_config: Voice configuration (uses default if None)
            
        Returns:
            AudioResponse with synthesized feedback audio
        """
        if voice_config is None:
            voice_config = self.default_voice_config
        
        # Adjust voice parameters based on feedback type
        if feedback_type == "positive":
            # Slightly higher pitch and normal rate for positive feedback
            feedback_config = VoiceConfig(
                voice_name=voice_config.voice_name,
                language_code=voice_config.language_code,
                speaking_rate=voice_config.speaking_rate,
                pitch=min(20.0, voice_config.pitch + 1.0),
                volume_gain_db=voice_config.volume_gain_db
            )
        elif feedback_type == "negative":
            # Slightly lower pitch and slower rate for constructive feedback
            feedback_config = VoiceConfig(
                voice_name=voice_config.voice_name,
                language_code=voice_config.language_code,
                speaking_rate=max(0.25, voice_config.speaking_rate * 0.9),
                pitch=max(-20.0, voice_config.pitch - 0.5),
                volume_gain_db=voice_config.volume_gain_db
            )
        else:
            # Neutral feedback uses standard configuration
            feedback_config = voice_config
        
        # Optimize feedback text for natural delivery
        optimized_feedback = self._optimize_feedback_text(feedback_text, feedback_type)
        
        return await self.synthesize_speech(optimized_feedback, feedback_config)
    
    def _optimize_feedback_text(self, text: str, feedback_type: str) -> str:
        """
        Optimize feedback text for natural speech delivery.
        
        Args:
            text: Original feedback text
            feedback_type: Type of feedback
            
        Returns:
            Optimized text for TTS
        """
        optimized = text.strip()
        
        # Add natural pauses in longer feedback
        if len(optimized.split()) > 15:
            # Add pauses after transition words
            transitions = ["However,", "Additionally,", "Furthermore,", "On the other hand,"]
            for transition in transitions:
                if transition in optimized:
                    optimized = optimized.replace(transition, transition + " ")
        
        # Ensure proper punctuation for natural speech rhythm
        sentences = optimized.split('. ')
        if len(sentences) > 1:
            # Add slight pauses between sentences
            optimized = '. '.join(sentences)
        
        return optimized
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get TTS performance metrics.
        
        Returns:
            Dictionary with performance statistics
        """
        cache_stats = self.get_cache_stats()
        
        # Calculate average generation time from cached items
        generation_times = [
            response.generation_time 
            for response in self._audio_cache.values() 
            if hasattr(response, 'generation_time') and response.generation_time > 0
        ]
        
        avg_generation_time = sum(generation_times) / len(generation_times) if generation_times else 0.0
        
        return {
            "cache_hit_rate": len(self._audio_cache) / max(1, len(self._audio_cache) + 1),
            "average_generation_time_ms": round(avg_generation_time * 1000, 2),
            "cached_audio_count": cache_stats["cached_items"],
            "total_cache_size_mb": cache_stats["total_size_mb"],
            "voice_options_available": len(self.get_voice_options()),
            "service_available": GOOGLE_CLOUD_AVAILABLE and self.client is not None
        }
    
    async def synthesize_with_retry(
        self, 
        text: str, 
        voice_config: Optional[VoiceConfig] = None,
        max_retries: int = 2
    ) -> AudioResponse:
        """
        Synthesize speech with automatic retry on failure.
        
        Args:
            text: Text to synthesize
            voice_config: Voice configuration
            max_retries: Maximum number of retry attempts
            
        Returns:
            AudioResponse with synthesized audio
            
        Raises:
            TTSGenerationError: If all retry attempts fail
        """
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                if attempt == 0:
                    # First attempt: standard synthesis
                    return await self.synthesize_speech(text, voice_config)
                elif attempt == 1:
                    # Second attempt: try with basic voice config
                    logger.info(f"TTS retry attempt {attempt}: trying with basic voice config")
                    basic_config = VoiceConfig() if voice_config is None else VoiceConfig(
                        voice_name="en-US-Neural2-F",  # Fallback to reliable voice
                        language_code="en-US",
                        speaking_rate=1.0,
                        pitch=0.0,
                        volume_gain_db=0.0
                    )
                    return await self.synthesize_speech(text, basic_config, use_cache=False)
                else:
                    # Final attempt: try with simplified text
                    logger.info(f"TTS retry attempt {attempt}: trying with simplified text")
                    simplified_text = self._simplify_text_for_tts(text)
                    return await self.synthesize_speech(simplified_text, voice_config, use_cache=False)
                    
            except TTSGenerationError as e:
                last_error = e
                logger.warning(f"TTS attempt {attempt + 1} failed: {e}")
                
                # Don't retry on validation errors
                if "Text cannot be empty" in str(e):
                    raise e
                
                # Wait before retry
                if attempt < max_retries:
                    await asyncio.sleep(0.5 * (2 ** attempt))
        
        # All attempts failed
        raise TTSGenerationError(f"TTS failed after {max_retries + 1} attempts. Last error: {last_error}")
    
    def _simplify_text_for_tts(self, text: str) -> str:
        """
        Simplify text for TTS as a fallback strategy.
        
        Args:
            text: Original text
            
        Returns:
            Simplified text that's more likely to synthesize successfully
        """
        # Remove special characters that might cause issues
        simplified = text.replace("'", "'").replace(""", '"').replace(""", '"')
        
        # Limit length for fallback
        if len(simplified) > 200:
            sentences = simplified.split('. ')
            simplified = sentences[0]
            if not simplified.endswith('.'):
                simplified += '.'
        
        return simplified.strip()
    
    async def create_interviewer_voice(
        self, 
        text: str, 
        interaction_type: str = "question",
        personality: str = "professional"
    ) -> AudioResponse:
        """
        Create natural interviewer voice with human-like characteristics.
        
        Args:
            text: Text to speak
            interaction_type: "question", "followup", "feedback", "greeting", "closing"
            personality: "professional", "friendly", "encouraging"
            
        Returns:
            AudioResponse optimized for natural conversation
        """
        # Choose voice based on personality
        if personality == "friendly":
            voice_config = VoiceConfig(
                voice_name="en-US-Neural2-F",  # Warm female voice
                language_code="en-US",
                speaking_rate=0.95,  # Slightly slower for friendliness
                pitch=1.0,  # Slightly higher for warmth
                volume_gain_db=0.0
            )
        elif personality == "encouraging":
            voice_config = VoiceConfig(
                voice_name="en-US-Neural2-D",  # Confident male voice
                language_code="en-US",
                speaking_rate=0.9,  # Slower for encouragement
                pitch=0.5,  # Slightly higher for positivity
                volume_gain_db=1.0  # Slightly louder for confidence
            )
        else:  # professional
            voice_config = VoiceConfig(
                voice_name="en-US-Neural2-F",
                language_code="en-US",
                speaking_rate=0.85,  # Slower for clarity and professionalism
                pitch=0.0,
                volume_gain_db=0.0
            )
        
        # Optimize text based on interaction type
        optimized_text = self._create_conversational_text(text, interaction_type, personality)
        
        return await self.synthesize_speech(optimized_text, voice_config)
    
    def _create_conversational_text(self, text: str, interaction_type: str, personality: str) -> str:
        """
        Create conversational text that sounds natural and human-like.
        
        Args:
            text: Original text
            interaction_type: Type of interaction
            personality: Interviewer personality
            
        Returns:
            Conversational text optimized for natural speech
        """
        import random
        
        optimized = text.strip()
        
        if interaction_type == "greeting":
            greetings = {
                "professional": [
                    "Hello! I'm excited to speak with you today.",
                    "Good morning! Thank you for taking the time to interview with us.",
                    "Hi there! I'm looking forward to our conversation."
                ],
                "friendly": [
                    "Hey! Great to meet you! Ready to dive in?",
                    "Hi! I'm so excited to chat with you today!",
                    "Hello! This is going to be a great conversation!"
                ],
                "encouraging": [
                    "Hello! Don't worry, this will be a relaxed conversation.",
                    "Hi! Just think of this as a friendly chat about your experience.",
                    "Hey there! Take your time, and let's have a great discussion!"
                ]
            }
            if optimized.lower() in ["hello", "hi", "greeting"]:
                return random.choice(greetings[personality])
        
        elif interaction_type == "question":
            # Add natural question intros
            question_intros = {
                "professional": ["Now,", "Let's discuss", "I'd like to know", "Could you tell me"],
                "friendly": ["So,", "I'm curious,", "Tell me,", "I'd love to hear"],
                "encouraging": ["Take your time and", "Whenever you're ready,", "No pressure, but", "Feel free to"]
            }
            
            if not any(optimized.lower().startswith(intro.lower()) for intro in question_intros[personality]):
                intro = random.choice(question_intros[personality])
                optimized = f"{intro} {optimized.lower()}"
        
        elif interaction_type == "followup":
            followup_intros = {
                "professional": ["That's interesting.", "I see.", "Good point.", "Thank you."],
                "friendly": ["That's awesome!", "Cool!", "Nice!", "Great answer!"],
                "encouraging": ["Excellent!", "Perfect!", "You're doing great!", "That's exactly right!"]
            }
            intro = random.choice(followup_intros[personality])
            optimized = f"{intro} {optimized}"
        
        elif interaction_type == "feedback":
            # Add encouraging transitions
            if personality == "encouraging":
                encouragements = ["That's a solid approach.", "I like your thinking.", "Good insight."]
                optimized = f"{random.choice(encouragements)} {optimized}"
        
        elif interaction_type == "closing":
            closings = {
                "professional": [
                    "Thank you for your time today. We'll be in touch soon.",
                    "This concludes our interview. Thank you for the great conversation.",
                    "We appreciate you taking the time to speak with us today."
                ],
                "friendly": [
                    "This was such a fun conversation! Thanks for sharing!",
                    "I really enjoyed chatting with you today!",
                    "Thanks for the awesome discussion! Take care!"
                ],
                "encouraging": [
                    "You did fantastic today! Thanks for the great conversation!",
                    "Excellent job! It was wonderful speaking with you!",
                    "You should feel proud of how well you did today!"
                ]
            }
            if optimized.lower() in ["goodbye", "closing", "end"]:
                return random.choice(closings[personality])
        
        # Add natural pauses and breathing
        optimized = self._add_natural_pauses(optimized)
        
        return optimized
    
    def _add_natural_pauses(self, text: str) -> str:
        """
        Add natural pauses to make speech sound more human.
        
        Args:
            text: Original text
            
        Returns:
            Text with natural pauses added
        """
        # Add brief pauses after transition words
        transitions = [
            "However", "Additionally", "Furthermore", "Moreover", "Therefore",
            "Meanwhile", "Subsequently", "Consequently", "Nevertheless"
        ]
        
        for transition in transitions:
            if transition in text:
                text = text.replace(f"{transition},", f"{transition}... ")
                text = text.replace(transition, f"{transition},")
        
        # Add pauses before important concepts
        important_markers = [
            "specifically", "particularly", "especially", "importantly", 
            "notably", "significantly", "crucially"
        ]
        
        for marker in important_markers:
            if marker in text.lower():
                text = text.replace(marker, f"... {marker}")
        
        # Add thinking pauses for complex questions
        if len(text.split()) > 15:
            # Find a good place to add a thinking pause (after commas)
            parts = text.split(", ")
            if len(parts) > 1:
                # Add a pause after the first clause
                parts[0] += "..."
                text = ", ".join(parts)
        
        return text

# Global service instance
tts_service = TextToSpeechService()