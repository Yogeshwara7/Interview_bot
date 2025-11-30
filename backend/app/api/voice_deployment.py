"""
Voice Deployment Management API
Provides endpoints for production deployment management and monitoring.
"""
import time
import logging
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice/deployment", tags=["voice-deployment"])

# Import production manager
try:
    from ..deploy.voice_production_config import production_manager
    PRODUCTION_MANAGER_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Production manager not available: {e}")
    production_manager = None
    PRODUCTION_MANAGER_AVAILABLE = False

class DeploymentStatusResponse(BaseModel):
    """Deployment status response model."""
    deployment_ready: bool
    validation_results: Dict[str, Any]
    resource_status: Dict[str, Any]
    feature_status: Dict[str, Any]
    configuration: Dict[str, Any]
    timestamp: float

@router.get("/status", response_model=DeploymentStatusResponse)
async def get_deployment_status():
    """Get current deployment status and readiness."""
    try:
        if not PRODUCTION_MANAGER_AVAILABLE:
            return DeploymentStatusResponse(
                deployment_ready=False,
                validation_results={'ready': False, 'errors': ['Production manager not available']},
                resource_status={},
                feature_status={},
                configuration={},
                timestamp=time.time()
            )
        
        status = production_manager.get_deployment_status()
        return DeploymentStatusResponse(**status)
        
    except Exception as e:
        logger.error(f"Failed to get deployment status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get deployment status: {str(e)}")

@router.post("/validate")
async def validate_production_readiness():
    """Validate that the system is ready for production deployment."""
    try:
        if not PRODUCTION_MANAGER_AVAILABLE:
            raise HTTPException(status_code=503, detail="Production manager not available")
        
        validation_results = production_manager.validate_production_readiness()
        
        return {
            'validation_results': validation_results,
            'timestamp': time.time(),
            'recommendation': 'Ready for deployment' if validation_results['ready'] else 'Fix errors before deployment'
        }
        
    except Exception as e:
        logger.error(f"Production validation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Production validation failed: {str(e)}")

@router.post("/setup-rate-limiting")
async def setup_rate_limiting():
    """Set up rate limiting for production deployment."""
    try:
        if not PRODUCTION_MANAGER_AVAILABLE:
            raise HTTPException(status_code=503, detail="Production manager not available")
        
        result = production_manager.setup_rate_limiting()
        
        if result['success']:
            return {
                'message': 'Rate limiting configured successfully',
                'configuration': result,
                'timestamp': time.time()
            }
        else:
            raise HTTPException(status_code=500, detail=result['error'])
        
    except Exception as e:
        logger.error(f"Rate limiting setup failed: {e}")
        raise HTTPException(status_code=500, detail=f"Rate limiting setup failed: {str(e)}")

@router.post("/setup-monitoring")
async def setup_monitoring():
    """Set up production monitoring and alerting."""
    try:
        if not PRODUCTION_MANAGER_AVAILABLE:
            raise HTTPException(status_code=503, detail="Production manager not available")
        
        result = production_manager.setup_monitoring()
        
        if result['success']:
            return {
                'message': 'Monitoring configured successfully',
                'configuration': result,
                'timestamp': time.time()
            }
        else:
            raise HTTPException(status_code=500, detail=result['error'])
        
    except Exception as e:
        logger.error(f"Monitoring setup failed: {e}")
        raise HTTPException(status_code=500, detail=f"Monitoring setup failed: {str(e)}")

@router.get("/deployment-script")
async def get_deployment_script():
    """Generate deployment script for production."""
    try:
        if not PRODUCTION_MANAGER_AVAILABLE:
            raise HTTPException(status_code=503, detail="Production manager not available")
        
        script = production_manager.generate_deployment_script()
        
        return Response(
            content=script,
            media_type="text/plain",
            headers={
                "Content-Disposition": "attachment; filename=deploy_voice_services.sh"
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to generate deployment script: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate deployment script: {str(e)}")

@router.get("/configuration")
async def get_production_configuration():
    """Get current production configuration."""
    try:
        if not PRODUCTION_MANAGER_AVAILABLE:
            raise HTTPException(status_code=503, detail="Production manager not available")
        
        config = production_manager.config
        
        # Convert config to dict (excluding sensitive information)
        config_dict = {
            'google_cloud_project_id': config.google_cloud_project_id,
            'speech_api_quota_per_minute': config.speech_api_quota_per_minute,
            'tts_api_quota_per_minute': config.tts_api_quota_per_minute,
            'max_concurrent_sessions': config.max_concurrent_sessions,
            'max_audio_duration_seconds': config.max_audio_duration_seconds,
            'max_session_duration_minutes': config.max_session_duration_minutes,
            'requests_per_minute_per_ip': config.requests_per_minute_per_ip,
            'voice_requests_per_minute_per_session': config.voice_requests_per_minute_per_session,
            'performance_alert_threshold_ms': config.performance_alert_threshold_ms,
            'error_rate_alert_threshold': config.error_rate_alert_threshold,
            'enable_detailed_monitoring': config.enable_detailed_monitoring,
            'enable_voice_interviews': config.enable_voice_interviews,
            'enable_realtime_voice': config.enable_realtime_voice,
            'enable_voice_analytics': config.enable_voice_analytics,
            'enable_performance_optimization': config.enable_performance_optimization,
            'max_memory_usage_mb': config.max_memory_usage_mb,
            'max_cpu_usage_percent': config.max_cpu_usage_percent,
            'max_disk_usage_mb': config.max_disk_usage_mb
        }
        
        return {
            'configuration': config_dict,
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get configuration: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get configuration: {str(e)}")

@router.get("/resource-usage")
async def get_resource_usage():
    """Get current resource usage statistics."""
    try:
        if not PRODUCTION_MANAGER_AVAILABLE:
            raise HTTPException(status_code=503, detail="Production manager not available")
        
        if not production_manager.resource_monitors:
            return {
                'message': 'Resource monitoring not enabled',
                'monitoring_available': False,
                'timestamp': time.time()
            }
        
        monitors = production_manager.resource_monitors
        
        # Get latest values
        latest_cpu = monitors['cpu_usage'][-1] if monitors['cpu_usage'] else None
        latest_memory = monitors['memory_usage'][-1] if monitors['memory_usage'] else None
        latest_disk = monitors['disk_usage'][-1] if monitors['disk_usage'] else None
        
        # Calculate averages for last 10 measurements
        def get_average(measurements, count=10):
            if not measurements:
                return 0
            recent = measurements[-count:]
            return sum(m['value'] for m in recent) / len(recent)
        
        return {
            'current': {
                'cpu_usage_percent': latest_cpu['value'] if latest_cpu else 0,
                'memory_usage_mb': latest_memory['value'] if latest_memory else 0,
                'disk_usage_mb': latest_disk['value'] if latest_disk else 0,
                'active_sessions': monitors.get('active_sessions', 0)
            },
            'averages': {
                'cpu_usage_percent': get_average(monitors['cpu_usage']),
                'memory_usage_mb': get_average(monitors['memory_usage']),
                'disk_usage_mb': get_average(monitors['disk_usage'])
            },
            'thresholds': {
                'cpu_usage_percent': production_manager.config.max_cpu_usage_percent,
                'memory_usage_mb': production_manager.config.max_memory_usage_mb,
                'disk_usage_mb': production_manager.config.max_disk_usage_mb
            },
            'monitoring_available': True,
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get resource usage: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get resource usage: {str(e)}")

@router.get("/feature-flags")
async def get_feature_flags():
    """Get current feature flag status."""
    try:
        if not PRODUCTION_MANAGER_AVAILABLE:
            raise HTTPException(status_code=503, detail="Production manager not available")
        
        config = production_manager.config
        
        return {
            'feature_flags': {
                'voice_interviews': config.enable_voice_interviews,
                'realtime_voice': config.enable_realtime_voice,
                'voice_analytics': config.enable_voice_analytics,
                'performance_optimization': config.enable_performance_optimization,
                'detailed_monitoring': config.enable_detailed_monitoring
            },
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get feature flags: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get feature flags: {str(e)}")

@router.get("/health-check")
async def deployment_health_check():
    """Comprehensive health check for production deployment."""
    try:
        health_status = {
            'overall_status': 'healthy',
            'checks': {},
            'timestamp': time.time()
        }
        
        # Check production manager availability
        health_status['checks']['production_manager'] = PRODUCTION_MANAGER_AVAILABLE
        
        if PRODUCTION_MANAGER_AVAILABLE:
            # Check deployment readiness
            validation = production_manager.validate_production_readiness()
            health_status['checks']['deployment_ready'] = validation['ready']
            
            # Check monitoring
            health_status['checks']['monitoring_enabled'] = production_manager.monitoring_enabled
            
            # Check rate limiting
            health_status['checks']['rate_limiting_configured'] = bool(production_manager.rate_limiters)
            
            # Check Google Cloud configuration
            config = production_manager.config
            health_status['checks']['google_cloud_configured'] = bool(
                config.google_cloud_project_id and config.google_cloud_credentials_path
            )
            
            # Check feature flags
            health_status['checks']['features_enabled'] = any([
                config.enable_voice_interviews,
                config.enable_realtime_voice,
                config.enable_voice_analytics
            ])
        
        # Determine overall status
        failed_checks = [name for name, status in health_status['checks'].items() if not status]
        if failed_checks:
            if len(failed_checks) > 2:
                health_status['overall_status'] = 'unhealthy'
            else:
                health_status['overall_status'] = 'degraded'
            health_status['failed_checks'] = failed_checks
        
        return health_status
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            'overall_status': 'unhealthy',
            'error': str(e),
            'timestamp': time.time()
        }