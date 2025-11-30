"""
Voice Performance Testing Suite
Tests latency, accuracy, and reliability of voice services.
"""
import asyncio
import time
import statistics
import logging
from typing import List, Dict, Any
import pytest
from unittest.mock import Mock, patch
import base64
import json

from app.services.speech_to_text import stt_service
from app.services.text_to_speech import tts_service
from app.services.voice_performance_optimizer import voice_optimizer
from app.core.google_cloud import google_clients

logger = logging.getLogger(__name__)

class VoicePerformanceTestSuite:
    """Comprehensive voice performance testing suite."""
    
    def __init__(self):
        self.test_results = []
        self.performance_thresholds = {
            'stt_latency_ms': 600,
            'tts_latency_ms': 400,
            'end_to_end_latency_ms': 1500,
            'stt_accuracy_threshold': 0.85,
            'technical_term_accuracy': 0.80
        }
        
        # Test audio samples (base64 encoded)
        self.test_audio_samples = {
            'short_phrase': self._generate_test_audio("Hello world"),
            'technical_terms': self._generate_test_audio("JavaScript async await function"),
            'long_answer': self._generate_test_audio("I would implement this using React hooks and state management"),
            'noisy_audio': self._generate_test_audio("Testing with background noise", add_noise=True)
        }
        
        # Expected transcriptions for accuracy testing
        self.expected_transcriptions = {
            'short_phrase': "hello world",
            'technical_terms': "javascript async await function",
            'long_answer': "i would implement this using react hooks and state management"
        }
    
    def _generate_test_audio(self, text: str, add_noise: bool = False) -> bytes:
        """Generate test audio data (mock implementation)."""
        # In a real implementation, this would generate actual audio
        # For testing, we'll create mock audio data
        audio_data = f"MOCK_AUDIO:{text}".encode('utf-8')
        if add_noise:
            audio_data += b":NOISE"
        return base64.b64encode(audio_data)
    
    async def run_latency_tests(self) -> Dict[str, Any]:
        """Test voice service latency under various conditions."""
        logger.info("Running latency tests...")
        
        results = {
            'stt_latency': [],
            'tts_latency': [],
            'end_to_end_latency': [],
            'parallel_processing': []
        }
        
        # Test STT latency
        for i in range(10):
            start_time = time.time()
            try:
                audio_data = self.test_audio_samples['short_phrase']
                result = await stt_service.transcribe_audio(base64.b64decode(audio_data))
                latency = (time.time() - start_time) * 1000
                results['stt_latency'].append(latency)
                logger.info(f"STT test {i+1}: {latency:.1f}ms")
            except Exception as e:
                logger.error(f"STT test {i+1} failed: {e}")
                results['stt_latency'].append(None)
        
        # Test TTS latency
        test_phrases = [
            "What is your experience with JavaScript?",
            "Can you explain the concept of closures?",
            "How would you optimize this algorithm?"
        ]
        
        for i, phrase in enumerate(test_phrases):
            start_time = time.time()
            try:
                result = await tts_service.synthesize_speech(phrase)
                latency = (time.time() - start_time) * 1000
                results['tts_latency'].append(latency)
                logger.info(f"TTS test {i+1}: {latency:.1f}ms")
            except Exception as e:
                logger.error(f"TTS test {i+1} failed: {e}")
                results['tts_latency'].append(None)
        
        # Test end-to-end latency with optimizer
        for i in range(5):
            start_time = time.time()
            try:
                audio_data = self.test_audio_samples['technical_terms']
                result = await voice_optimizer.optimize_voice_cycle(
                    base64.b64decode(audio_data),
                    f"test_session_{i}",
                    stt_service,
                    tts_service
                )
                latency = (time.time() - start_time) * 1000
                results['end_to_end_latency'].append(latency)
                logger.info(f"End-to-end test {i+1}: {latency:.1f}ms")
            except Exception as e:
                logger.error(f"End-to-end test {i+1} failed: {e}")
                results['end_to_end_latency'].append(None)
        
        # Calculate statistics
        stats = {}
        for test_type, latencies in results.items():
            valid_latencies = [l for l in latencies if l is not None]
            if valid_latencies:
                stats[test_type] = {
                    'avg': statistics.mean(valid_latencies),
                    'median': statistics.median(valid_latencies),
                    'min': min(valid_latencies),
                    'max': max(valid_latencies),
                    'std_dev': statistics.stdev(valid_latencies) if len(valid_latencies) > 1 else 0,
                    'success_rate': len(valid_latencies) / len(latencies),
                    'meets_threshold': all(l <= self.performance_thresholds.get(f"{test_type.split('_')[0]}_latency_ms", 1000) for l in valid_latencies)
                }
        
        return {
            'raw_results': results,
            'statistics': stats,
            'thresholds': self.performance_thresholds
        }
    
    async def run_accuracy_tests(self) -> Dict[str, Any]:
        """Test STT accuracy with technical terms and various audio conditions."""
        logger.info("Running accuracy tests...")
        
        results = {
            'transcription_accuracy': [],
            'technical_term_accuracy': [],
            'noise_resilience': []
        }
        
        # Test basic transcription accuracy
        for sample_name, expected in self.expected_transcriptions.items():
            try:
                audio_data = base64.b64decode(self.test_audio_samples[sample_name])
                result = await stt_service.transcribe_audio(audio_data)
                
                # Calculate word-level accuracy
                expected_words = expected.lower().split()
                actual_words = result.transcript.lower().split()
                
                accuracy = self._calculate_word_accuracy(expected_words, actual_words)
                results['transcription_accuracy'].append({
                    'sample': sample_name,
                    'expected': expected,
                    'actual': result.transcript,
                    'accuracy': accuracy,
                    'confidence': result.confidence
                })
                
                logger.info(f"Accuracy test {sample_name}: {accuracy:.2f}")
                
            except Exception as e:
                logger.error(f"Accuracy test {sample_name} failed: {e}")
        
        # Test technical term recognition
        technical_terms = [
            "JavaScript", "async", "await", "React", "hooks", 
            "API", "REST", "GraphQL", "microservices", "Docker"
        ]
        
        for term in technical_terms:
            try:
                test_phrase = f"I have experience with {term} development"
                audio_data = self._generate_test_audio(test_phrase)
                result = await stt_service.transcribe_audio(base64.b64decode(audio_data))
                
                # Check if technical term was recognized correctly
                term_recognized = term.lower() in result.transcript.lower()
                results['technical_term_accuracy'].append({
                    'term': term,
                    'phrase': test_phrase,
                    'transcript': result.transcript,
                    'recognized': term_recognized,
                    'confidence': result.confidence
                })
                
            except Exception as e:
                logger.error(f"Technical term test {term} failed: {e}")
        
        # Test noise resilience
        try:
            clean_audio = self.test_audio_samples['short_phrase']
            noisy_audio = self.test_audio_samples['noisy_audio']
            
            clean_result = await stt_service.transcribe_audio(base64.b64decode(clean_audio))
            noisy_result = await stt_service.transcribe_audio(base64.b64decode(noisy_audio))
            
            # Compare accuracy degradation
            clean_words = clean_result.transcript.lower().split()
            noisy_words = noisy_result.transcript.lower().split()
            expected_words = self.expected_transcriptions['short_phrase'].split()
            
            clean_accuracy = self._calculate_word_accuracy(expected_words, clean_words)
            noisy_accuracy = self._calculate_word_accuracy(expected_words, noisy_words)
            
            results['noise_resilience'].append({
                'clean_accuracy': clean_accuracy,
                'noisy_accuracy': noisy_accuracy,
                'degradation': clean_accuracy - noisy_accuracy,
                'clean_confidence': clean_result.confidence,
                'noisy_confidence': noisy_result.confidence
            })
            
        except Exception as e:
            logger.error(f"Noise resilience test failed: {e}")
        
        return results
    
    def _calculate_word_accuracy(self, expected_words: List[str], actual_words: List[str]) -> float:
        """Calculate word-level accuracy using simple matching."""
        if not expected_words:
            return 1.0 if not actual_words else 0.0
        
        matches = 0
        for expected_word in expected_words:
            if expected_word in actual_words:
                matches += 1
        
        return matches / len(expected_words)
    
    async def run_stress_tests(self) -> Dict[str, Any]:
        """Test system performance under load."""
        logger.info("Running stress tests...")
        
        results = {
            'concurrent_requests': [],
            'memory_usage': [],
            'error_rates': []
        }
        
        # Test concurrent STT requests
        concurrent_levels = [1, 5, 10, 20]
        
        for level in concurrent_levels:
            start_time = time.time()
            tasks = []
            
            for i in range(level):
                audio_data = base64.b64decode(self.test_audio_samples['short_phrase'])
                task = stt_service.transcribe_audio(audio_data)
                tasks.append(task)
            
            try:
                results_list = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Count successes and failures
                successes = sum(1 for r in results_list if not isinstance(r, Exception))
                failures = level - successes
                
                total_time = time.time() - start_time
                
                results['concurrent_requests'].append({
                    'level': level,
                    'successes': successes,
                    'failures': failures,
                    'success_rate': successes / level,
                    'total_time': total_time,
                    'avg_time_per_request': total_time / level
                })
                
                logger.info(f"Concurrent test level {level}: {successes}/{level} success")
                
            except Exception as e:
                logger.error(f"Concurrent test level {level} failed: {e}")
        
        return results
    
    async def run_cross_browser_tests(self) -> Dict[str, Any]:
        """Simulate cross-browser audio compatibility tests."""
        logger.info("Running cross-browser compatibility tests...")
        
        # Simulate different audio formats and sample rates
        audio_formats = [
            {'format': 'webm_opus', 'sample_rate': 48000},
            {'format': 'wav', 'sample_rate': 44100},
            {'format': 'mp3', 'sample_rate': 22050}
        ]
        
        results = []
        
        for format_config in audio_formats:
            try:
                # Simulate audio with different format
                test_audio = self._generate_test_audio(
                    "Cross browser compatibility test",
                    format_config=format_config
                )
                
                result = await stt_service.transcribe_audio(base64.b64decode(test_audio))
                
                results.append({
                    'format': format_config['format'],
                    'sample_rate': format_config['sample_rate'],
                    'success': True,
                    'transcript': result.transcript,
                    'confidence': result.confidence
                })
                
            except Exception as e:
                results.append({
                    'format': format_config['format'],
                    'sample_rate': format_config['sample_rate'],
                    'success': False,
                    'error': str(e)
                })
        
        return results
    
    def _generate_test_audio(self, text: str, add_noise: bool = False, format_config: Dict = None) -> bytes:
        """Enhanced test audio generation with format simulation."""
        audio_data = f"MOCK_AUDIO:{text}".encode('utf-8')
        
        if add_noise:
            audio_data += b":NOISE"
        
        if format_config:
            format_info = f":{format_config['format']}:{format_config['sample_rate']}"
            audio_data += format_info.encode('utf-8')
        
        return base64.b64encode(audio_data)
    
    async def generate_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        logger.info("Generating performance report...")
        
        # Run all test suites
        latency_results = await self.run_latency_tests()
        accuracy_results = await self.run_accuracy_tests()
        stress_results = await self.run_stress_tests()
        browser_results = await self.run_cross_browser_tests()
        
        # Get optimizer statistics
        optimizer_stats = voice_optimizer.get_performance_stats()
        
        # Generate summary
        summary = {
            'overall_health': 'good',  # Will be calculated based on results
            'critical_issues': [],
            'recommendations': []
        }
        
        # Analyze results and generate recommendations
        if latency_results['statistics'].get('stt_latency', {}).get('avg', 0) > self.performance_thresholds['stt_latency_ms']:
            summary['critical_issues'].append("STT latency exceeds threshold")
            summary['recommendations'].append("Consider optimizing audio preprocessing or upgrading STT service")
        
        if latency_results['statistics'].get('tts_latency', {}).get('avg', 0) > self.performance_thresholds['tts_latency_ms']:
            summary['critical_issues'].append("TTS latency exceeds threshold")
            summary['recommendations'].append("Enable aggressive caching for TTS responses")
        
        # Calculate overall health
        if len(summary['critical_issues']) == 0:
            summary['overall_health'] = 'excellent'
        elif len(summary['critical_issues']) <= 2:
            summary['overall_health'] = 'good'
        else:
            summary['overall_health'] = 'needs_attention'
        
        return {
            'timestamp': time.time(),
            'summary': summary,
            'latency_tests': latency_results,
            'accuracy_tests': accuracy_results,
            'stress_tests': stress_results,
            'browser_compatibility': browser_results,
            'optimizer_stats': optimizer_stats,
            'thresholds': self.performance_thresholds
        }

# Test runner functions
async def run_performance_tests():
    """Run all performance tests and return results."""
    test_suite = VoicePerformanceTestSuite()
    return await test_suite.generate_performance_report()

if __name__ == "__main__":
    # Run tests when script is executed directly
    async def main():
        results = await run_performance_tests()
        print(json.dumps(results, indent=2, default=str))
    
    asyncio.run(main())