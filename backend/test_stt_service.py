"""
Unit tests for Speech-to-Text service.
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from app.services.speech_to_text import SpeechToTextService, TranscriptionResult, STTProcessingError

class TestSpeechToTextService:
    """Test cases for SpeechToTextService."""
    
    @pytest.fixture
    def stt_service(self):
        """Create STT service instance for testing."""
        with patch('app.services.speech_to_text.google_clients') as mock_clients:
            mock_clients.speech_client = Mock()
            return SpeechToTextService()
    
    @pytest.fixture
    def sample_audio_data(self):
        """Sample audio data for testing."""
        return b"fake_audio_data" * 100  # Create some fake audio data
    
    @pytest.mark.asyncio
    async def test_transcribe_audio_success(self, stt_service, sample_audio_data):
        """Test successful audio transcription."""
        # Mock Google API response
        mock_alternative = Mock()
        mock_alternative.transcript = "Hello, this is a test interview question."
        mock_alternative.confidence = 0.95
        
        mock_result = Mock()
        mock_result.alternatives = [mock_alternative]
        
        mock_response = Mock()
        mock_response.results = [mock_result]
        
        # Mock the client recognize method
        stt_service.client.recognize = Mock(return_value=mock_response)
        
        # Test transcription
        result = await stt_service.transcribe_audio(sample_audio_data)
        
        assert isinstance(result, TranscriptionResult)
        assert result.transcript == "Hello, this is a test interview question."
        assert result.confidence == 0.95
        assert result.processing_time > 0
        assert result.language_detected == "en-US"
    
    @pytest.mark.asyncio
    async def test_transcribe_audio_no_results(self, stt_service, sample_audio_data):
        """Test transcription with no speech detected."""
        mock_response = Mock()
        mock_response.results = []
        
        stt_service.client.recognize = Mock(return_value=mock_response)
        
        with pytest.raises(STTProcessingError, match="No speech detected"):
            await stt_service.transcribe_audio(sample_audio_data)
    
    @pytest.mark.asyncio
    async def test_transcribe_audio_api_error(self, stt_service, sample_audio_data):
        """Test transcription with Google API error."""
        from google.api_core import exceptions as google_exceptions
        
        stt_service.client.recognize = Mock(
            side_effect=google_exceptions.GoogleAPIError("API quota exceeded")
        )
        
        with pytest.raises(STTProcessingError, match="Google API error"):
            await stt_service.transcribe_audio(sample_audio_data)
    
    def test_validate_audio_format_valid(self, stt_service):
        """Test audio format validation with valid audio."""
        audio_data = b"valid_audio_data" * 1000  # Create valid size audio
        
        result = stt_service.validate_audio_format(audio_data)
        
        assert result["is_valid"] is True
        assert result["size_bytes"] == len(audio_data)
        assert len(result["recommendations"]) > 0
    
    def test_validate_audio_format_too_large(self, stt_service):
        """Test audio format validation with oversized audio."""
        audio_data = b"x" * (11 * 1024 * 1024)  # 11MB - too large
        
        result = stt_service.validate_audio_format(audio_data)
        
        assert result["is_valid"] is False
        assert "too large" in result["recommendations"][0]
    
    def test_validate_audio_format_too_small(self, stt_service):
        """Test audio format validation with undersized audio."""
        audio_data = b"x" * 100  # Too small
        
        result = stt_service.validate_audio_format(audio_data)
        
        assert result["is_valid"] is False
        assert "too small" in result["recommendations"][0]
    
    def test_get_supported_languages(self, stt_service):
        """Test getting supported languages."""
        languages = stt_service.get_supported_languages()
        
        assert isinstance(languages, list)
        assert "en-US" in languages
        assert "es-ES" in languages
        assert len(languages) > 10
    
    @pytest.mark.asyncio
    async def test_transcribe_with_language_override(self, stt_service, sample_audio_data):
        """Test transcription with language code override."""
        mock_alternative = Mock()
        mock_alternative.transcript = "Hola, esta es una pregunta de entrevista."
        mock_alternative.confidence = 0.90
        
        mock_result = Mock()
        mock_result.alternatives = [mock_alternative]
        
        mock_response = Mock()
        mock_response.results = [mock_result]
        
        stt_service.client.recognize = Mock(return_value=mock_response)
        
        result = await stt_service.transcribe_audio(sample_audio_data, language_code="es-ES")
        
        assert result.language_detected == "es-ES"
        assert result.transcript == "Hola, esta es una pregunta de entrevista."
    
    @pytest.mark.asyncio
    async def test_transcribe_with_quality_analysis(self, stt_service, sample_audio_data):
        """Test transcription with quality analysis."""
        mock_alternative = Mock()
        mock_alternative.transcript = "I use algorithms and data structures in my programming."
        mock_alternative.confidence = 0.85
        
        mock_result = Mock()
        mock_result.alternatives = [mock_alternative]
        
        mock_response = Mock()
        mock_response.results = [mock_result]
        
        stt_service.client.recognize = Mock(return_value=mock_response)
        
        result, analysis = await stt_service.transcribe_with_quality_analysis(sample_audio_data)
        
        assert isinstance(result, TranscriptionResult)
        assert isinstance(analysis, dict)
        assert "quality_score" in analysis
        assert "confidence_level" in analysis
        assert "technical_terms_detected" in analysis
        assert analysis["technical_terms_detected"] > 0  # Should detect "algorithms", "data"
    
    def test_analyze_transcription_quality_high_confidence(self, stt_service):
        """Test quality analysis with high confidence transcription."""
        from app.models.voice_models import TranscriptionResult
        
        result = TranscriptionResult(
            transcript="I implement binary search algorithms using recursive data structures.",
            confidence=0.95,
            processing_time=0.5,
            language_detected="en-US"
        )
        
        analysis = stt_service.analyze_transcription_quality(result)
        
        assert analysis["confidence_level"] == "high"
        assert analysis["quality_score"] == 0.9
        assert analysis["technical_terms_detected"] > 0
    
    def test_analyze_transcription_quality_low_confidence(self, stt_service):
        """Test quality analysis with low confidence transcription."""
        from app.models.voice_models import TranscriptionResult
        
        result = TranscriptionResult(
            transcript="um... I think... maybe...",
            confidence=0.5,
            processing_time=0.8,
            language_detected="en-US"
        )
        
        analysis = stt_service.analyze_transcription_quality(result)
        
        assert analysis["confidence_level"] == "low"
        assert analysis["quality_score"] == 0.5
        assert len(analysis["suggestions"]) > 0
    
    def test_estimate_audio_quality(self, stt_service):
        """Test audio quality estimation."""
        audio_data = b"sample_audio_data" * 100  # Medium size audio
        
        quality = stt_service.estimate_audio_quality(audio_data)
        
        assert hasattr(quality, 'signal_to_noise_ratio')
        assert hasattr(quality, 'clarity_score')
        assert hasattr(quality, 'background_noise_level')
        assert isinstance(quality.recommended_improvements, list)
        assert 0.0 <= quality.clarity_score <= 1.0
    
    def test_configure_for_interview_context(self, stt_service):
        """Test configuration for interview context."""
        # This should not raise an error even without Google Cloud
        stt_service.configure_for_interview_context()
        
        # Verify the method exists and is callable
        assert callable(stt_service.configure_for_interview_context)
    
    @pytest.mark.asyncio
    async def test_transcribe_with_retry_success_first_attempt(self, stt_service, sample_audio_data):
        """Test retry logic when first attempt succeeds."""
        mock_alternative = Mock()
        mock_alternative.transcript = "Successful transcription on first try."
        mock_alternative.confidence = 0.90
        
        mock_result = Mock()
        mock_result.alternatives = [mock_alternative]
        
        mock_response = Mock()
        mock_response.results = [mock_result]
        
        stt_service.client.recognize = Mock(return_value=mock_response)
        
        result = await stt_service.transcribe_with_retry(sample_audio_data)
        
        assert result.transcript == "Successful transcription on first try."
        assert result.confidence == 0.90
        # Should only call recognize once (no retries needed)
        assert stt_service.client.recognize.call_count == 1
    
    @pytest.mark.asyncio
    async def test_transcribe_with_retry_validation_error_no_retry(self, stt_service):
        """Test that validation errors don't trigger retries."""
        tiny_audio = b"x" * 100  # Too small, will fail validation
        
        with pytest.raises(STTProcessingError, match="Invalid audio format"):
            await stt_service.transcribe_with_retry(tiny_audio)
    
    def test_get_processing_recommendations_slow_processing(self, stt_service):
        """Test recommendations for slow processing."""
        recommendations = stt_service.get_processing_recommendations(
            processing_time=2.5, 
            confidence=0.9
        )
        
        assert any("longer than expected" in rec for rec in recommendations)
        assert any("network connection" in rec for rec in recommendations)
    
    def test_get_processing_recommendations_low_confidence(self, stt_service):
        """Test recommendations for low confidence."""
        recommendations = stt_service.get_processing_recommendations(
            processing_time=0.5, 
            confidence=0.6
        )
        
        assert any("speak more clearly" in rec for rec in recommendations)
        assert any("background noise" in rec for rec in recommendations)
    
    def test_get_processing_recommendations_good_quality(self, stt_service):
        """Test recommendations for good quality transcription."""
        recommendations = stt_service.get_processing_recommendations(
            processing_time=0.8, 
            confidence=0.95
        )
        
        # Should still have general recommendations
        assert any("technical terms" in rec for rec in recommendations)
        assert len(recommendations) > 0
    
    def test_prepare_streaming_config(self, stt_service):
        """Test streaming configuration preparation."""
        config = stt_service.prepare_streaming_config()
        
        assert "available" in config
        assert isinstance(config["available"], bool)
        
        if config["available"]:
            assert "config" in config
            assert "streaming_limit_seconds" in config
            assert "chunk_size_bytes" in config
        else:
            assert "reason" in config
    
    def test_validate_streaming_requirements(self, stt_service):
        """Test streaming requirements validation."""
        validation = stt_service.validate_streaming_requirements()
        
        assert "meets_requirements" in validation
        assert "issues" in validation
        assert "recommendations" in validation
        assert isinstance(validation["meets_requirements"], bool)
        assert isinstance(validation["issues"], list)
        assert isinstance(validation["recommendations"], list)

if __name__ == "__main__":
    pytest.main([__file__])