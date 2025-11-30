"""
Voice Performance Monitoring API
Provides real-time performance metrics and health checks for voice services.
"""
import asyncio
import time
import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from ..services.voice_performance_optimizer import voice_optimizer
from ..core.google_cloud import google_clients

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice/monitoring", tags=["voice-monitoring"])

class HealthCheckResponse(BaseModel):
    """Health check response model."""
    status: str
    timestamp: float
    services: Dict[str, Dict[str, Any]]
    performance_metrics: Dict[str, Any]

class PerformanceAlert(BaseModel):
    """Performance alert model."""
    alert_type: str
    severity: str
    message: str
    timestamp: float
    metrics: Dict[str, Any]

# Global monitoring state
monitoring_state = {
    'alerts': [],
    'last_health_check': 0,
    'performance_history': []
}

@router.get("/health", response_model=HealthCheckResponse)
async def get_voice_health():
    """Get comprehensive voice services health status."""
    try:
        timestamp = time.time()
        
        # Check individual service health
        services_health = {}
        
        # Google Cloud Speech-to-Text health
        try:
            if google_clients.speech_client:
                # Simple connectivity test
                services_health['speech_to_text'] = {
                    'status': 'healthy',
                    'client_available': True,
                    'last_check': timestamp
                }
            else:
                services_health['speech_to_text'] = {
                    'status': 'unavailable',
                    'client_available': False,
                    'last_check': timestamp
                }
        except Exception as e:
            services_health['speech_to_text'] = {
                'status': 'error',
                'client_available': False,
                'error': str(e),
                'last_check': timestamp
            }
        
        # Google Cloud Text-to-Speech health
        try:
            if google_clients.tts_client:
                services_health['text_to_speech'] = {
                    'status': 'healthy',
                    'client_available': True,
                    'last_check': timestamp
                }
            else:
                services_health['text_to_speech'] = {
                    'status': 'unavailable',
                    'client_available': False,
                    'last_check': timestamp
                }
        except Exception as e:
            services_health['text_to_speech'] = {
                'status': 'error',
                'client_available': False,
                'error': str(e),
                'last_check': timestamp
            }
        
        # Performance optimizer health
        try:
            optimizer_stats = voice_optimizer.get_performance_stats()
            services_health['performance_optimizer'] = {
                'status': 'healthy',
                'active_operations': optimizer_stats['overall']['active_operations'],
                'cache_size': optimizer_stats['overall']['cache_size'],
                'last_check': timestamp
            }
        except Exception as e:
            services_health['performance_optimizer'] = {
                'status': 'error',
                'error': str(e),
                'last_check': timestamp
            }
        
        # Get performance metrics
        performance_metrics = voice_optimizer.get_performance_stats()
        
        # Determine overall status
        overall_status = 'healthy'
        for service, health in services_health.items():
            if health['status'] == 'error':
                overall_status = 'degraded'
                break
            elif health['status'] == 'unavailable':
                overall_status = 'partial'
        
        # Update monitoring state
        monitoring_state['last_health_check'] = timestamp
        
        return HealthCheckResponse(
            status=overall_status,
            timestamp=timestamp,
            services=services_health,
            performance_metrics=performance_metrics
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@router.get("/performance/stats")
async def get_performance_stats():
    """Get detailed performance statistics."""
    try:
        stats = voice_optimizer.get_performance_stats()
        
        # Add additional context
        stats['monitoring'] = {
            'last_health_check': monitoring_state['last_health_check'],
            'active_alerts': len(monitoring_state['alerts']),
            'history_size': len(monitoring_state['performance_history'])
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get performance stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get performance stats: {str(e)}")

@router.get("/performance/alerts")
async def get_performance_alerts():
    """Get current performance alerts."""
    try:
        # Filter recent alerts (last 24 hours)
        current_time = time.time()
        recent_alerts = [
            alert for alert in monitoring_state['alerts']
            if current_time - alert['timestamp'] < 86400  # 24 hours
        ]
        
        return {
            'alerts': recent_alerts,
            'count': len(recent_alerts),
            'timestamp': current_time
        }
        
    except Exception as e:
        logger.error(f"Failed to get alerts: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get alerts: {str(e)}")

@router.post("/performance/test")
async def run_performance_test(background_tasks: BackgroundTasks):
    """Run comprehensive performance test suite."""
    try:
        # Import test suite
        from ...test_voice_performance import run_performance_tests
        
        # Run tests in background
        background_tasks.add_task(_run_performance_test_background)
        
        return {
            'message': 'Performance test started',
            'timestamp': time.time(),
            'status': 'running'
        }
        
    except Exception as e:
        logger.error(f"Failed to start performance test: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start performance test: {str(e)}")

async def _run_performance_test_background():
    """Run performance tests in background and store results."""
    try:
        from ...test_voice_performance import run_performance_tests
        
        logger.info("Starting background performance test...")
        results = await run_performance_tests()
        
        # Store results in monitoring state
        monitoring_state['performance_history'].append({
            'timestamp': time.time(),
            'results': results
        })
        
        # Keep only last 10 test results
        if len(monitoring_state['performance_history']) > 10:
            monitoring_state['performance_history'] = monitoring_state['performance_history'][-10:]
        
        # Check for performance issues and create alerts
        await _check_performance_alerts(results)
        
        logger.info("Background performance test completed")
        
    except Exception as e:
        logger.error(f"Background performance test failed: {e}")

async def _check_performance_alerts(test_results: Dict[str, Any]):
    """Check test results for performance issues and create alerts."""
    try:
        current_time = time.time()
        
        # Check latency thresholds
        latency_stats = test_results.get('latency_tests', {}).get('statistics', {})
        
        for test_type, stats in latency_stats.items():
            if not stats.get('meets_threshold', True):
                alert = {
                    'alert_type': 'latency_threshold_exceeded',
                    'severity': 'warning',
                    'message': f"{test_type} latency exceeds threshold: {stats['avg']:.1f}ms",
                    'timestamp': current_time,
                    'metrics': stats
                }
                monitoring_state['alerts'].append(alert)
        
        # Check success rates
        for test_type, stats in latency_stats.items():
            if stats.get('success_rate', 1.0) < 0.95:  # Less than 95% success rate
                alert = {
                    'alert_type': 'low_success_rate',
                    'severity': 'critical',
                    'message': f"{test_type} success rate is low: {stats['success_rate']:.1%}",
                    'timestamp': current_time,
                    'metrics': stats
                }
                monitoring_state['alerts'].append(alert)
        
        # Check accuracy issues
        accuracy_results = test_results.get('accuracy_tests', {})
        if accuracy_results.get('transcription_accuracy'):
            avg_accuracy = sum(
                result['accuracy'] for result in accuracy_results['transcription_accuracy']
            ) / len(accuracy_results['transcription_accuracy'])
            
            if avg_accuracy < 0.85:  # Less than 85% accuracy
                alert = {
                    'alert_type': 'low_transcription_accuracy',
                    'severity': 'warning',
                    'message': f"Average transcription accuracy is low: {avg_accuracy:.1%}",
                    'timestamp': current_time,
                    'metrics': {'average_accuracy': avg_accuracy}
                }
                monitoring_state['alerts'].append(alert)
        
        # Limit alerts history
        if len(monitoring_state['alerts']) > 100:
            monitoring_state['alerts'] = monitoring_state['alerts'][-100:]
        
    except Exception as e:
        logger.error(f"Failed to check performance alerts: {e}")

@router.get("/performance/history")
async def get_performance_history():
    """Get historical performance test results."""
    try:
        return {
            'history': monitoring_state['performance_history'],
            'count': len(monitoring_state['performance_history']),
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get performance history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get performance history: {str(e)}")

@router.post("/cache/clear")
async def clear_performance_cache():
    """Clear performance optimizer caches."""
    try:
        # Clear optimizer caches
        voice_optimizer.audio_cache.clear()
        voice_optimizer.preprocessing_cache.clear()
        
        return {
            'message': 'Performance caches cleared',
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to clear cache: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to clear cache: {str(e)}")

@router.post("/optimizer/settings")
async def update_optimizer_settings(
    enable_parallel_processing: Optional[bool] = None,
    enable_audio_streaming: Optional[bool] = None,
    enable_aggressive_caching: Optional[bool] = None,
    enable_compression: Optional[bool] = None
):
    """Update performance optimizer settings."""
    try:
        updated_settings = {}
        
        if enable_parallel_processing is not None:
            voice_optimizer.enable_parallel_processing = enable_parallel_processing
            updated_settings['enable_parallel_processing'] = enable_parallel_processing
        
        if enable_audio_streaming is not None:
            voice_optimizer.enable_audio_streaming = enable_audio_streaming
            updated_settings['enable_audio_streaming'] = enable_audio_streaming
        
        if enable_aggressive_caching is not None:
            voice_optimizer.enable_aggressive_caching = enable_aggressive_caching
            updated_settings['enable_aggressive_caching'] = enable_aggressive_caching
        
        if enable_compression is not None:
            voice_optimizer.enable_compression = enable_compression
            updated_settings['enable_compression'] = enable_compression
        
        return {
            'message': 'Optimizer settings updated',
            'updated_settings': updated_settings,
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to update optimizer settings: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update optimizer settings: {str(e)}")

@router.get("/realtime/sessions")
async def get_realtime_sessions():
    """Get information about active real-time voice sessions."""
    try:
        from .realtime_voice import active_sessions
        
        session_info = {}
        for session_id, session in active_sessions.items():
            session_info[session_id] = {
                'active': session.is_active,
                'step': session.interview_state.get('step', 0),
                'answers_count': len(session.interview_state.get('answers', [])),
                'current_question': session.interview_state.get('current_question', '')[:100] + '...' if len(session.interview_state.get('current_question', '')) > 100 else session.interview_state.get('current_question', '')
            }
        
        return {
            'active_sessions': session_info,
            'count': len(active_sessions),
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get realtime sessions: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get realtime sessions: {str(e)}")