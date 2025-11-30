"""
Unit tests for Text-to-Speech service.
"""
import pytest
import base64
from unittest.mock import Mock, patch
from app.services.text_to_speech import TextToSpeechService, VoiceConfig, AudioResponse, TTSGenerationError

class TestTextToSpeechService:
    """Test cases for TextToSpeechService."""
    
    @pytest.fixture
    def tts_service(self):
        """Create TTS service instance for testing."""
        with patch('app.services.text_to_speech.google_clients') as mock_clients:
            mock_clients.tts_client = Mock()
            return TextToSpeechService()
    
    @pytest.fixture
    def sample_text(self):
        """Sample text for testing."""
        return "What is your experience with Python programming?"
    
    @pytest.fixture
    def sample_voice_config(self):
        """Sample voice configuration."""
        return VoiceConfig(
            voice_name="en-US-Neural2-F",
            language_code="en-US",
            speaking_rate=1.0,
            pitch=0.0,
            volume_gain_db=0.0
        )
    
    @pytest.mark.asyncio
    async def test_synthesize_speech_success(self, tts_service, sample_text, sample_voice_config):
        """Test successful speech synthesis."""
        # Mock Google API response
        mock_audio_content = b"fake_audio_data"
        mock_response = Mock()
        mock_response.audio_content = mock_audio_content
        
        tts_service.client.synthesize_speech = Mock(return_value=mock_response)
        
        # Test synthesis
        result = await tts_service.synthesize_speech(sample_text, sample_voice_config)
        
        assert isinstance(result, AudioResponse)
        assert result.audio_data == mock_audio_content
        assert result.text_content == sample_text
        assert result.voice_config == sample_voice_config
        assert result.duration_estimate > 0
        assert result.audio_base64 == base64.b64encode(mock_audio_content).decode('utf-8')
    
    @pytest.mark.asyncio
    async def test_synthesize_speech_empty_text(self, tts_service):
        """Test synthesis with empty text."""
        with pytest.raises(TTSGenerationError, match="Text cannot be empty"):
            await tts_service.synthesize_speech("")
    
    @pytest.mark.asyncio
    async def test_synthesize_speech_api_error(self, tts_service, sample_text):
        """Test synthesis with Google API error."""
        from google.api_core import exceptions as google_exceptions
        
        tts_service.client.synthesize_speech = Mock(
            side_effect=google_exceptions.GoogleAPIError("API quota exceeded")
        )
        
        with pytest.raises(TTSGenerationError, match="Google API error"):
            await tts_service.synthesize_speech(sample_text)
    
    @pytest.mark.asyncio
    async def test_synthesize_speech_caching(self, tts_service, sample_text, sample_voice_config):
        """Test audio caching functionality."""
        mock_audio_content = b"fake_audio_data"
        mock_response = Mock()
        mock_response.audio_content = mock_audio_content
        
        tts_service.client.synthesize_speech = Mock(return_value=mock_response)
        
        # First call should hit the API
        result1 = await tts_service.synthesize_speech(sample_text, sample_voice_config)
        assert tts_service.client.synthesize_speech.call_count == 1
        
        # Second call should use cache
        result2 = await tts_service.synthesize_speech(sample_text, sample_voice_config)
        assert tts_service.client.synthesize_speech.call_count == 1  # No additional API call
        
        assert result1.audio_data == result2.audio_data
        assert result2.cache_key is not None
    
    def test_get_voice_options(self, tts_service):
        """Test getting available voice options."""
        voices = tts_service.get_voice_options()
        
        assert isinstance(voices, list)
        assert len(voices) > 0
        
        # Check structure of voice options
        for voice in voices:
            assert "name" in voice
            assert "display_name" in voice
            assert "language_code" in voice
            assert "gender" in voice
            assert "description" in voice
    
    def test_create_voice_config(self, tts_service):
        """Test creating voice configuration."""
        config = tts_service.create_voice_config(
            voice_name="en-US-Neural2-D",
            speaking_rate=1.2,
            pitch=2.0,
            volume_gain_db=5.0
        )
        
        assert config.voice_name == "en-US-Neural2-D"
        assert config.language_code == "en-US"
        assert config.speaking_rate == 1.2
        assert config.pitch == 2.0
        assert config.volume_gain_db == 5.0
    
    def test_create_voice_config_bounds_checking(self, tts_service):
        """Test voice config parameter bounds checking."""
        config = tts_service.create_voice_config(
            voice_name="en-US-Neural2-F",
            speaking_rate=10.0,  # Too high
            pitch=-50.0,  # Too low
            volume_gain_db=100.0  # Too high
        )
        
        # Should be clamped to valid ranges
        assert config.speaking_rate == 4.0  # Max
        assert config.pitch == -20.0  # Min
        assert config.volume_gain_db == 16.0  # Max
    
    def test_validate_text_input_valid(self, tts_service):
        """Test text validation with valid input."""
        text = "What programming languages do you know?"
        result = tts_service.validate_text_input(text)
        
        assert result["is_valid"] is True
        assert result["character_count"] == len(text)
        assert result["word_count"] == len(text.split())
        assert len(result["recommendations"]) > 0
    
    def test_validate_text_input_too_long(self, tts_service):
        """Test text validation with oversized input."""
        text = "x" * 6000  # Too long
        result = tts_service.validate_text_input(text)
        
        assert result["is_valid"] is False
        assert "too long" in result["recommendations"][0]
    
    def test_validate_text_input_empty(self, tts_service):
        """Test text validation with empty input."""
        result = tts_service.validate_text_input("")
        
        assert result["is_valid"] is False
        assert "cannot be empty" in result["recommendations"][0]
    
    def test_estimate_duration(self, tts_service):
        """Test audio duration estimation."""
        text = "This is a test question with exactly ten words here."
        duration = tts_service._estimate_duration(text, 1.0)
        
        assert duration > 0
        assert isinstance(duration, float)
        
        # Test with different speaking rate
        faster_duration = tts_service._estimate_duration(text, 2.0)
        assert faster_duration < duration
    
    def test_cache_management(self, tts_service):
        """Test cache management functions."""
        # Initially empty
        stats = tts_service.get_cache_stats()
        assert stats["cached_items"] == 0
        
        # Add some fake cache data
        fake_response = AudioResponse(
            audio_data=b"fake_data",
            audio_base64="fake_base64",
            text_content="test",
            duration_estimate=1.0,
            voice_config=VoiceConfig()
        )
        tts_service._audio_cache["test_key"] = fake_response
        
        # Check stats
        stats = tts_service.get_cache_stats()
        assert stats["cached_items"] == 1
        assert stats["total_size_bytes"] > 0
        
        # Clear cache
        tts_service.clear_cache()
        stats = tts_service.get_cache_stats()
        assert stats["cached_items"] == 0
    
    @pytest.mark.asyncio
    async def test_synthesize_interview_question(self, tts_service):
        """Test interview question synthesis with optimization."""
        question = "Tell me about your experience with algorithms"
        
        mock_audio_content = b"fake_interview_audio"
        mock_response = Mock()
        mock_response.audio_content = mock_audio_content
        
        tts_service.client.synthesize_speech = Mock(return_value=mock_response)
        
        result = await tts_service.synthesize_interview_question(question)
        
        assert isinstance(result, AudioResponse)
        assert result.text_content != question  # Should be optimized
        assert "," in result.text_content  # Should have added pauses
        assert result.text_content.endswith("?")  # Should end with question mark
    
    @pytest.mark.asyncio
    async def test_synthesize_feedback(self, tts_service):
        """Test feedback synthesis with different tones."""
        feedback = "Good answer, but could you elaborate more?"
        
        mock_audio_content = b"fake_feedback_audio"
        mock_response = Mock()
        mock_response.audio_content = mock_audio_content
        
        tts_service.client.synthesize_speech = Mock(return_value=mock_response)
        
        # Test positive feedback
        result = await tts_service.synthesize_feedback(feedback, "positive")
        assert isinstance(result, AudioResponse)
        
        # Test negative feedback
        result = await tts_service.synthesize_feedback(feedback, "negative")
        assert isinstance(result, AudioResponse)
        
        # Test neutral feedback
        result = await tts_service.synthesize_feedback(feedback, "neutral")
        assert isinstance(result, AudioResponse)
    
    @pytest.mark.asyncio
    async def test_create_interviewer_voice(self, tts_service):
        """Test conversational interviewer voice creation."""
        mock_audio_content = b"fake_interviewer_audio"
        mock_response = Mock()
        mock_response.audio_content = mock_audio_content
        
        tts_service.client.synthesize_speech = Mock(return_value=mock_response)
        
        # Test greeting
        greeting = await tts_service.create_interviewer_voice("Hello", "greeting", "friendly")
        assert isinstance(greeting, AudioResponse)
        assert len(greeting.text_content) > 5  # Should be expanded
        
        # Test question
        question = await tts_service.create_interviewer_voice("What is your experience?", "question", "professional")
        assert isinstance(question, AudioResponse)
        assert question.text_content != "What is your experience?"  # Should be modified
        
        # Test followup
        followup = await tts_service.create_interviewer_voice("Can you elaborate?", "followup", "encouraging")
        assert isinstance(followup, AudioResponse)
        
        # Test closing
        closing = await tts_service.create_interviewer_voice("Goodbye", "closing", "friendly")
        assert isinstance(closing, AudioResponse)
    
    def test_optimize_question_text(self, tts_service):
        """Test question text optimization for natural speech."""
        # Test basic question optimization
        original = "Tell me about your experience"
        optimized = tts_service._optimize_question_text(original)
        
        assert optimized != original
        assert optimized.endswith("?")
        assert "," in optimized  # Should have added pauses
        
        # Test question that already starts with conversation starter
        original_with_starter = "Alright, what is your background?"
        optimized_with_starter = tts_service._optimize_question_text(original_with_starter)
        
        assert optimized_with_starter.startswith("Alright")
    
    def test_add_natural_pauses(self, tts_service):
        """Test natural pause addition."""
        text = "However this is important and specifically relevant"
        paused_text = tts_service._add_natural_pauses(text)
        
        assert "..." in paused_text
        assert paused_text != text
    
    def test_get_performance_metrics(self, tts_service):
        """Test performance metrics collection."""
        metrics = tts_service.get_performance_metrics()
        
        assert "cache_hit_rate" in metrics
        assert "average_generation_time_ms" in metrics
        assert "cached_audio_count" in metrics
        assert "total_cache_size_mb" in metrics
        assert "voice_options_available" in metrics
        assert "service_available" in metrics
        
        assert isinstance(metrics["service_available"], bool)
        assert isinstance(metrics["voice_options_available"], int)
    
    @pytest.mark.asyncio
    async def test_synthesize_with_retry(self, tts_service, sample_text):
        """Test TTS synthesis with retry logic."""
        mock_audio_content = b"fake_retry_audio"
        mock_response = Mock()
        mock_response.audio_content = mock_audio_content
        
        # Test successful first attempt
        tts_service.client.synthesize_speech = Mock(return_value=mock_response)
        
        result = await tts_service.synthesize_with_retry(sample_text)
        
        assert isinstance(result, AudioResponse)
        assert result.audio_data == mock_audio_content
        # Should only call synthesize_speech once (no retries needed)
        assert tts_service.client.synthesize_speech.call_count == 1

if __name__ == "__main__":
    pytest.main([__file__])