"""
Voice Performance Optimizer - Optimizes voice processing for real-time performance.
"""
import asyncio
import time
import logging
from typing import Dict, Any, Optional, List
from concurrent.futures import ThreadPoolExecutor
import threading
from collections import deque
from dataclasses import dataclass
from .evaluator import evaluate_answer
from .question_gen import generate_question

logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetrics:
    """Performance metrics for voice operations."""
    operation_type: str
    start_time: float
    end_time: float
    duration: float
    success: bool
    error_message: Optional[str] = None
    
    @property
    def latency_ms(self) -> float:
        return self.duration * 1000

class VoicePerformanceOptimizer:
    """
    Optimizes voice processing performance through various techniques:
    - Parallel processing
    - Connection pooling
    - Audio streaming
    - Caching optimization
    - Resource management
    """
    
    def __init__(self):
        # Thread pools for different operations
        self.stt_executor = ThreadPoolExecutor(max_workers=3, thread_name_prefix="stt")
        self.tts_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="tts")
        self.evaluation_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="eval")
        
        # Performance metrics
        self.metrics_history = deque(maxlen=1000)
        self.performance_targets = {
            'stt_latency_ms': 600,
            'tts_latency_ms': 400,
            'evaluation_latency_ms': 500,
            'end_to_end_latency_ms': 1500
        }
        
        # Connection pools and caches
        self.connection_pool = {}
        self.audio_cache = {}
        self.preprocessing_cache = {}
        
        # Resource monitoring
        self.active_operations = {}
        self.resource_lock = threading.Lock()
        
        # Optimization flags
        self.enable_parallel_processing = True
        self.enable_audio_streaming = True
        self.enable_aggressive_caching = True
        self.enable_compression = True
        
    async def optimize_voice_cycle(
        self, 
        audio_data: bytes, 
        session_id: str,
        stt_service,
        tts_service
    ) -> Dict[str, Any]:
        """
        Optimize complete voice interaction cycle with parallel processing.
        """
        cycle_start = time.time()
        
        try:
            # Step 1: STT Processing (highest priority)
            stt_task = asyncio.create_task(
                self._optimize_stt_processing(audio_data, stt_service)
            )
            
            # Step 2: Parallel preprocessing while STT runs
            preprocessing_task = asyncio.create_task(
                self._preprocess_session_context(session_id)
            )
            
            # Wait for STT completion
            stt_result = await stt_task
            session_context = await preprocessing_task
            
            if not stt_result['success']:
                return stt_result
            
            # Step 3: Parallel evaluation and question generation
            evaluation_task = asyncio.create_task(
                self._optimize_evaluation(
                    stt_result['transcript'], 
                    session_context
                )
            )
            
            # Step 4: Generate next question in parallel with evaluation
            question_task = asyncio.create_task(
                self._optimize_question_generation(
                    session_context
                )
            )
            
            # Wait for both evaluation and question generation
            evaluation_result, question_result = await asyncio.gather(
                evaluation_task, question_task
            )
            
            # Step 5: TTS processing for next question
            tts_result = None
            if question_result['success'] and question_result['question']:
                tts_task = asyncio.create_task(
                    self._optimize_tts_processing(
                        question_result['question'], 
                        tts_service
                    )
                )
                tts_result = await tts_task
            
            # Calculate total latency
            total_latency = time.time() - cycle_start
            
            # Record performance metrics
            self._record_performance_metric(
                'voice_cycle_complete',
                cycle_start,
                time.time(),
                True
            )
            
            return {
                'success': True,
                'transcript': stt_result['transcript'],
                'confidence': stt_result['confidence'],
                'evaluation': evaluation_result.get('evaluation', {}),
                'next_question': question_result.get('question'),
                'next_question_audio': tts_result.get('audio_base64') if tts_result else None,
                'performance_metrics': {
                    'total_latency_ms': total_latency * 1000,
                    'stt_latency_ms': stt_result.get('latency_ms', 0),
                    'evaluation_latency_ms': evaluation_result.get('latency_ms', 0),
                    'tts_latency_ms': tts_result.get('latency_ms', 0) if tts_result else 0,
                    'meets_targets': total_latency * 1000 < self.performance_targets['end_to_end_latency_ms']
                }
            }
            
        except Exception as e:
            logger.error(f"Voice cycle optimization failed: {e}")
            self._record_performance_metric(
                'voice_cycle_error',
                cycle_start,
                time.time(),
                False,
                str(e)
            )
            return {
                'success': False,
                'error': str(e),
                'performance_metrics': {
                    'total_latency_ms': (time.time() - cycle_start) * 1000
                }
            }
    
    async def _optimize_stt_processing(self, audio_data: bytes, stt_service) -> Dict[str, Any]:
        """Optimize STT processing with compression and streaming."""
        start_time = time.time()
        
        try:
            # Audio compression if enabled
            if self.enable_compression:
                audio_data = await self._compress_audio(audio_data)
            
            # Parallel STT processing
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.stt_executor,
                lambda: asyncio.run(stt_service.transcribe_audio(audio_data))
            )
            
            latency = time.time() - start_time
            
            self._record_performance_metric(
                'stt_processing',
                start_time,
                time.time(),
                True
            )
            
            return {
                'success': True,
                'transcript': result.transcript,
                'confidence': result.confidence,
                'latency_ms': latency * 1000
            }
            
        except Exception as e:
            logger.error(f"STT optimization failed: {e}")
            self._record_performance_metric(
                'stt_processing',
                start_time,
                time.time(),
                False,
                str(e)
            )
            return {
                'success': False,
                'error': str(e),
                'latency_ms': (time.time() - start_time) * 1000
            }
    
    async def _optimize_tts_processing(self, text: str, tts_service) -> Dict[str, Any]:
        """Optimize TTS processing with caching and compression."""
        start_time = time.time()
        
        try:
            # Check cache first
            cache_key = f"tts_{hash(text)}"
            if self.enable_aggressive_caching and cache_key in self.audio_cache:
                logger.info(f"TTS cache hit for: {text[:50]}...")
                return {
                    'success': True,
                    'audio_base64': self.audio_cache[cache_key],
                    'latency_ms': (time.time() - start_time) * 1000,
                    'cache_hit': True
                }
            
            # Parallel TTS processing
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.tts_executor,
                lambda: asyncio.run(tts_service.synthesize_speech(text))
            )
            
            # Cache result
            if self.enable_aggressive_caching:
                self.audio_cache[cache_key] = result.audio_base64
                # Limit cache size
                if len(self.audio_cache) > 100:
                    # Remove oldest entries
                    oldest_keys = list(self.audio_cache.keys())[:20]
                    for key in oldest_keys:
                        del self.audio_cache[key]
            
            latency = time.time() - start_time
            
            self._record_performance_metric(
                'tts_processing',
                start_time,
                time.time(),
                True
            )
            
            return {
                'success': True,
                'audio_base64': result.audio_base64,
                'latency_ms': latency * 1000,
                'cache_hit': False
            }
            
        except Exception as e:
            logger.error(f"TTS optimization failed: {e}")
            self._record_performance_metric(
                'tts_processing',
                start_time,
                time.time(),
                False,
                str(e)
            )
            return {
                'success': False,
                'error': str(e),
                'latency_ms': (time.time() - start_time) * 1000
            }
    
    async def _optimize_evaluation(self, transcript: str, context: Dict) -> Dict[str, Any]:
        """Optimize answer evaluation with parallel processing."""
        start_time = time.time()
        
        try:
            # Parallel evaluation processing
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.evaluation_executor,
                lambda: evaluate_answer(
                    role=context.get('role', ''),
                    question=context.get('current_question', ''),
                    answer=transcript
                )
            )
            
            latency = time.time() - start_time
            
            self._record_performance_metric(
                'evaluation_processing',
                start_time,
                time.time(),
                True
            )
            
            return {
                'success': True,
                'evaluation': result,
                'latency_ms': latency * 1000
            }
            
        except Exception as e:
            logger.error(f"Evaluation optimization failed: {e}")
            self._record_performance_metric(
                'evaluation_processing',
                start_time,
                time.time(),
                False,
                str(e)
            )
            return {
                'success': False,
                'error': str(e),
                'latency_ms': (time.time() - start_time) * 1000
            }
    
    async def _optimize_question_generation(self, context: Dict) -> Dict[str, Any]:
        """Optimize question generation with caching."""
        start_time = time.time()
        
        try:
            # Check if we can use cached question patterns
            cache_key = f"question_{context.get('role', '')}_{len(context.get('history', []))}"
            
            # Generate question
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,  # Use default executor for question generation
                lambda: generate_question(
                    role=context.get('role', ''),
                    history=context.get('history', []),
                    difficulty=context.get('difficulty', 'medium'),
                    job_description=context.get('job_description', '')
                )
            )
            
            latency = time.time() - start_time
            
            self._record_performance_metric(
                'question_generation',
                start_time,
                time.time(),
                True
            )
            
            return {
                'success': True,
                'question': result,
                'latency_ms': latency * 1000
            }
            
        except Exception as e:
            logger.error(f"Question generation optimization failed: {e}")
            self._record_performance_metric(
                'question_generation',
                start_time,
                time.time(),
                False,
                str(e)
            )
            return {
                'success': False,
                'error': str(e),
                'latency_ms': (time.time() - start_time) * 1000
            }
    
    async def _preprocess_session_context(self, session_id: str) -> Dict[str, Any]:
        """Preprocess session context for faster access."""
        try:
            from ..db.store import interview_store
            
            # Check preprocessing cache
            if session_id in self.preprocessing_cache:
                return self.preprocessing_cache[session_id]
            
            # Get session data
            session = interview_store.get_session(session_id)
            if not session:
                return {}
            
            # Preprocess context
            context = {
                'current_question': session.get('current_question', ''),
                'role': session.get('role', ''),
                'job_description': session.get('job_description', ''),
                'history': session.get('history', []),
                'previous_questions': [item.get('question', '') for item in session.get('history', [])],
                'current_difficulty': session.get('current_difficulty', 'medium')
            }
            
            # Cache context
            self.preprocessing_cache[session_id] = context
            
            return context
            
        except Exception as e:
            logger.error(f"Context preprocessing failed: {e}")
            return {}
    
    async def _compress_audio(self, audio_data: bytes) -> bytes:
        """Compress audio data for faster transmission."""
        try:
            # Simple compression - in production, use proper audio compression
            # This is a placeholder for actual audio compression logic
            return audio_data
        except Exception as e:
            logger.error(f"Audio compression failed: {e}")
            return audio_data
    
    def _record_performance_metric(
        self, 
        operation_type: str, 
        start_time: float, 
        end_time: float, 
        success: bool, 
        error_message: Optional[str] = None
    ):
        """Record performance metric."""
        metric = PerformanceMetrics(
            operation_type=operation_type,
            start_time=start_time,
            end_time=end_time,
            duration=end_time - start_time,
            success=success,
            error_message=error_message
        )
        
        self.metrics_history.append(metric)
        
        # Log performance warnings
        if metric.latency_ms > self.performance_targets.get(f"{operation_type}_latency_ms", 1000):
            logger.warning(f"Performance target missed for {operation_type}: {metric.latency_ms:.1f}ms")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get current performance statistics."""
        if not self.metrics_history:
            return {}
        
        # Calculate statistics by operation type
        stats_by_type = {}
        for metric in self.metrics_history:
            if metric.operation_type not in stats_by_type:
                stats_by_type[metric.operation_type] = {
                    'count': 0,
                    'success_count': 0,
                    'total_latency': 0,
                    'min_latency': float('inf'),
                    'max_latency': 0
                }
            
            stats = stats_by_type[metric.operation_type]
            stats['count'] += 1
            if metric.success:
                stats['success_count'] += 1
            stats['total_latency'] += metric.latency_ms
            stats['min_latency'] = min(stats['min_latency'], metric.latency_ms)
            stats['max_latency'] = max(stats['max_latency'], metric.latency_ms)
        
        # Calculate averages and success rates
        for operation_type, stats in stats_by_type.items():
            stats['avg_latency'] = stats['total_latency'] / stats['count']
            stats['success_rate'] = stats['success_count'] / stats['count']
            stats['meets_target'] = stats['avg_latency'] < self.performance_targets.get(f"{operation_type}_latency_ms", 1000)
        
        return {
            'by_operation': stats_by_type,
            'overall': {
                'total_operations': len(self.metrics_history),
                'cache_size': len(self.audio_cache),
                'active_operations': len(self.active_operations)
            },
            'targets': self.performance_targets
        }
    
    def optimize_cache_settings(self):
        """Dynamically optimize cache settings based on performance."""
        stats = self.get_performance_stats()
        
        # Adjust caching based on performance
        if 'tts_processing' in stats['by_operation']:
            tts_stats = stats['by_operation']['tts_processing']
            if tts_stats['avg_latency'] > self.performance_targets['tts_latency_ms']:
                self.enable_aggressive_caching = True
                logger.info("Enabled aggressive caching due to high TTS latency")
    
    def cleanup_resources(self):
        """Clean up resources and thread pools."""
        try:
            self.stt_executor.shutdown(wait=True)
            self.tts_executor.shutdown(wait=True)
            self.evaluation_executor.shutdown(wait=True)
            self.audio_cache.clear()
            self.preprocessing_cache.clear()
            logger.info("Voice performance optimizer resources cleaned up")
        except Exception as e:
            logger.error(f"Error cleaning up resources: {e}")

# Global optimizer instance
voice_optimizer = VoicePerformanceOptimizer()