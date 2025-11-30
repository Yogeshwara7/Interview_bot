"""
Production Configuration for Voice Services
Handles production-specific settings, monitoring, and deployment configuration.
"""
import os
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass
import json

logger = logging.getLogger(__name__)

@dataclass
class VoiceProductionConfig:
    """Production configuration for voice services."""
    
    # Google Cloud Configuration
    google_cloud_project_id: str
    google_cloud_credentials_path: str
    speech_api_quota_per_minute: int = 1000
    tts_api_quota_per_minute: int = 200
    
    # Performance Configuration
    max_concurrent_sessions: int = 50
    max_audio_duration_seconds: int = 300
    max_session_duration_minutes: int = 60
    
    # Security Configuration
    encryption_key_rotation_days: int = 90
    audit_log_retention_days: int = 365
    consent_record_retention_days: int = 1095  # 3 years
    
    # Rate Limiting
    requests_per_minute_per_ip: int = 60
    voice_requests_per_minute_per_session: int = 20
    
    # Monitoring and Alerting
    performance_alert_threshold_ms: int = 2000
    error_rate_alert_threshold: float = 0.05  # 5%
    enable_detailed_monitoring: bool = True
    
    # Feature Flags
    enable_voice_interviews: bool = True
    enable_realtime_voice: bool = True
    enable_voice_analytics: bool = True
    enable_performance_optimization: bool = True
    
    # Resource Limits
    max_memory_usage_mb: int = 2048
    max_cpu_usage_percent: int = 80
    max_disk_usage_mb: int = 1024

class VoiceProductionManager:
    """Manages production deployment and configuration for voice services."""
    
    def __init__(self):
        self.config = self._load_production_config()
        self.monitoring_enabled = False
        self.rate_limiters = {}
        self.resource_monitors = {}
        
    def _load_production_config(self) -> VoiceProductionConfig:
        """Load production configuration from environment variables."""
        try:
            return VoiceProductionConfig(
                google_cloud_project_id=os.getenv('GOOGLE_CLOUD_PROJECT_ID', ''),
                google_cloud_credentials_path=os.getenv('GOOGLE_APPLICATION_CREDENTIALS', ''),
                speech_api_quota_per_minute=int(os.getenv('SPEECH_API_QUOTA_PER_MINUTE', '1000')),
                tts_api_quota_per_minute=int(os.getenv('TTS_API_QUOTA_PER_MINUTE', '200')),
                max_concurrent_sessions=int(os.getenv('MAX_CONCURRENT_SESSIONS', '50')),
                max_audio_duration_seconds=int(os.getenv('MAX_AUDIO_DURATION_SECONDS', '300')),
                max_session_duration_minutes=int(os.getenv('MAX_SESSION_DURATION_MINUTES', '60')),
                encryption_key_rotation_days=int(os.getenv('ENCRYPTION_KEY_ROTATION_DAYS', '90')),
                audit_log_retention_days=int(os.getenv('AUDIT_LOG_RETENTION_DAYS', '365')),
                consent_record_retention_days=int(os.getenv('CONSENT_RECORD_RETENTION_DAYS', '1095')),
                requests_per_minute_per_ip=int(os.getenv('REQUESTS_PER_MINUTE_PER_IP', '60')),
                voice_requests_per_minute_per_session=int(os.getenv('VOICE_REQUESTS_PER_MINUTE_PER_SESSION', '20')),
                performance_alert_threshold_ms=int(os.getenv('PERFORMANCE_ALERT_THRESHOLD_MS', '2000')),
                error_rate_alert_threshold=float(os.getenv('ERROR_RATE_ALERT_THRESHOLD', '0.05')),
                enable_detailed_monitoring=os.getenv('ENABLE_DETAILED_MONITORING', 'true').lower() == 'true',
                enable_voice_interviews=os.getenv('ENABLE_VOICE_INTERVIEWS', 'true').lower() == 'true',
                enable_realtime_voice=os.getenv('ENABLE_REALTIME_VOICE', 'true').lower() == 'true',
                enable_voice_analytics=os.getenv('ENABLE_VOICE_ANALYTICS', 'true').lower() == 'true',
                enable_performance_optimization=os.getenv('ENABLE_PERFORMANCE_OPTIMIZATION', 'true').lower() == 'true',
                max_memory_usage_mb=int(os.getenv('MAX_MEMORY_USAGE_MB', '2048')),
                max_cpu_usage_percent=int(os.getenv('MAX_CPU_USAGE_PERCENT', '80')),
                max_disk_usage_mb=int(os.getenv('MAX_DISK_USAGE_MB', '1024'))
            )
        except Exception as e:
            logger.error(f"Failed to load production config: {e}")
            # Return default config
            return VoiceProductionConfig(
                google_cloud_project_id='',
                google_cloud_credentials_path=''
            )
    
    def validate_production_readiness(self) -> Dict[str, Any]:
        """Validate that the system is ready for production deployment."""
        validation_results = {
            'ready': True,
            'checks': {},
            'warnings': [],
            'errors': []
        }
        
        # Check Google Cloud configuration
        if not self.config.google_cloud_project_id:
            validation_results['errors'].append('Google Cloud Project ID not configured')
            validation_results['ready'] = False
        
        if not self.config.google_cloud_credentials_path:
            validation_results['errors'].append('Google Cloud credentials path not configured')
            validation_results['ready'] = False
        elif not os.path.exists(self.config.google_cloud_credentials_path):
            validation_results['errors'].append('Google Cloud credentials file not found')
            validation_results['ready'] = False
        
        validation_results['checks']['google_cloud'] = len([e for e in validation_results['errors'] if 'Google Cloud' in e]) == 0
        
        # Check encryption configuration
        encryption_key = os.getenv('VOICE_ENCRYPTION_KEY')
        if not encryption_key:
            validation_results['warnings'].append('Voice encryption key not set - will generate temporary key')
        
        validation_results['checks']['encryption'] = encryption_key is not None
        
        # Check resource limits
        if self.config.max_concurrent_sessions > 100:
            validation_results['warnings'].append('High concurrent session limit may impact performance')
        
        validation_results['checks']['resource_limits'] = True
        
        # Check monitoring configuration
        if not self.config.enable_detailed_monitoring:
            validation_results['warnings'].append('Detailed monitoring disabled - limited observability')
        
        validation_results['checks']['monitoring'] = self.config.enable_detailed_monitoring
        
        # Check feature flags
        enabled_features = [
            self.config.enable_voice_interviews,
            self.config.enable_realtime_voice,
            self.config.enable_voice_analytics,
            self.config.enable_performance_optimization
        ]
        
        if not any(enabled_features):
            validation_results['errors'].append('No voice features enabled')
            validation_results['ready'] = False
        
        validation_results['checks']['features'] = any(enabled_features)
        
        return validation_results
    
    def setup_rate_limiting(self) -> Dict[str, Any]:
        """Set up rate limiting for production."""
        try:
            from collections import defaultdict, deque
            import time
            
            # IP-based rate limiting
            ip_requests = defaultdict(deque)
            session_requests = defaultdict(deque)
            
            def check_ip_rate_limit(ip_address: str) -> bool:
                current_time = time.time()
                requests = ip_requests[ip_address]
                
                # Remove old requests (older than 1 minute)
                while requests and current_time - requests[0] > 60:
                    requests.popleft()
                
                # Check if under limit
                if len(requests) >= self.config.requests_per_minute_per_ip:
                    return False
                
                # Add current request
                requests.append(current_time)
                return True
            
            def check_session_rate_limit(session_id: str) -> bool:
                current_time = time.time()
                requests = session_requests[session_id]
                
                # Remove old requests (older than 1 minute)
                while requests and current_time - requests[0] > 60:
                    requests.popleft()
                
                # Check if under limit
                if len(requests) >= self.config.voice_requests_per_minute_per_session:
                    return False
                
                # Add current request
                requests.append(current_time)
                return True
            
            self.rate_limiters = {
                'check_ip_rate_limit': check_ip_rate_limit,
                'check_session_rate_limit': check_session_rate_limit
            }
            
            return {
                'success': True,
                'ip_limit': self.config.requests_per_minute_per_ip,
                'session_limit': self.config.voice_requests_per_minute_per_session
            }
            
        except Exception as e:
            logger.error(f"Failed to setup rate limiting: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def setup_monitoring(self) -> Dict[str, Any]:
        """Set up production monitoring and alerting."""
        try:
            import psutil
            import threading
            import time
            
            monitoring_data = {
                'cpu_usage': [],
                'memory_usage': [],
                'disk_usage': [],
                'active_sessions': 0,
                'error_count': 0,
                'request_count': 0
            }
            
            def monitor_resources():
                while self.monitoring_enabled:
                    try:
                        # CPU usage
                        cpu_percent = psutil.cpu_percent(interval=1)
                        monitoring_data['cpu_usage'].append({
                            'timestamp': time.time(),
                            'value': cpu_percent
                        })
                        
                        # Memory usage
                        memory = psutil.virtual_memory()
                        memory_mb = memory.used / 1024 / 1024
                        monitoring_data['memory_usage'].append({
                            'timestamp': time.time(),
                            'value': memory_mb
                        })
                        
                        # Disk usage
                        disk = psutil.disk_usage('/')
                        disk_mb = disk.used / 1024 / 1024
                        monitoring_data['disk_usage'].append({
                            'timestamp': time.time(),
                            'value': disk_mb
                        })
                        
                        # Keep only last 100 measurements
                        for metric in ['cpu_usage', 'memory_usage', 'disk_usage']:
                            if len(monitoring_data[metric]) > 100:
                                monitoring_data[metric] = monitoring_data[metric][-100:]
                        
                        # Check thresholds and create alerts
                        if cpu_percent > self.config.max_cpu_usage_percent:
                            logger.warning(f"High CPU usage: {cpu_percent}%")
                        
                        if memory_mb > self.config.max_memory_usage_mb:
                            logger.warning(f"High memory usage: {memory_mb:.1f}MB")
                        
                        if disk_mb > self.config.max_disk_usage_mb:
                            logger.warning(f"High disk usage: {disk_mb:.1f}MB")
                        
                    except Exception as e:
                        logger.error(f"Resource monitoring error: {e}")
                    
                    time.sleep(30)  # Monitor every 30 seconds
            
            # Start monitoring thread
            self.monitoring_enabled = True
            monitoring_thread = threading.Thread(target=monitor_resources, daemon=True)
            monitoring_thread.start()
            
            self.resource_monitors = monitoring_data
            
            return {
                'success': True,
                'monitoring_enabled': True,
                'thresholds': {
                    'cpu_percent': self.config.max_cpu_usage_percent,
                    'memory_mb': self.config.max_memory_usage_mb,
                    'disk_mb': self.config.max_disk_usage_mb
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to setup monitoring: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_deployment_status(self) -> Dict[str, Any]:
        """Get current deployment status and health."""
        try:
            # Validate production readiness
            validation = self.validate_production_readiness()
            
            # Get resource usage
            resource_status = {}
            if self.resource_monitors:
                latest_cpu = self.resource_monitors['cpu_usage'][-1] if self.resource_monitors['cpu_usage'] else None
                latest_memory = self.resource_monitors['memory_usage'][-1] if self.resource_monitors['memory_usage'] else None
                latest_disk = self.resource_monitors['disk_usage'][-1] if self.resource_monitors['disk_usage'] else None
                
                resource_status = {
                    'cpu_usage_percent': latest_cpu['value'] if latest_cpu else 0,
                    'memory_usage_mb': latest_memory['value'] if latest_memory else 0,
                    'disk_usage_mb': latest_disk['value'] if latest_disk else 0,
                    'active_sessions': self.resource_monitors.get('active_sessions', 0)
                }
            
            # Get feature status
            feature_status = {
                'voice_interviews': self.config.enable_voice_interviews,
                'realtime_voice': self.config.enable_realtime_voice,
                'voice_analytics': self.config.enable_voice_analytics,
                'performance_optimization': self.config.enable_performance_optimization
            }
            
            return {
                'deployment_ready': validation['ready'],
                'validation_results': validation,
                'resource_status': resource_status,
                'feature_status': feature_status,
                'configuration': {
                    'max_concurrent_sessions': self.config.max_concurrent_sessions,
                    'max_audio_duration_seconds': self.config.max_audio_duration_seconds,
                    'rate_limiting_enabled': bool(self.rate_limiters),
                    'monitoring_enabled': self.monitoring_enabled
                },
                'timestamp': time.time()
            }
            
        except Exception as e:
            logger.error(f"Failed to get deployment status: {e}")
            return {
                'deployment_ready': False,
                'error': str(e),
                'timestamp': time.time()
            }
    
    def generate_deployment_script(self) -> str:
        """Generate deployment script for production."""
        script = f"""#!/bin/bash
# Voice Services Production Deployment Script
# Generated automatically - review before execution

set -e

echo "Starting voice services production deployment..."

# Environment Variables
export GOOGLE_CLOUD_PROJECT_ID="{self.config.google_cloud_project_id}"
export GOOGLE_APPLICATION_CREDENTIALS="{self.config.google_cloud_credentials_path}"
export MAX_CONCURRENT_SESSIONS="{self.config.max_concurrent_sessions}"
export MAX_AUDIO_DURATION_SECONDS="{self.config.max_audio_duration_seconds}"
export ENABLE_VOICE_INTERVIEWS="{str(self.config.enable_voice_interviews).lower()}"
export ENABLE_REALTIME_VOICE="{str(self.config.enable_realtime_voice).lower()}"
export ENABLE_VOICE_ANALYTICS="{str(self.config.enable_voice_analytics).lower()}"
export ENABLE_PERFORMANCE_OPTIMIZATION="{str(self.config.enable_performance_optimization).lower()}"

# Rate Limiting Configuration
export REQUESTS_PER_MINUTE_PER_IP="{self.config.requests_per_minute_per_ip}"
export VOICE_REQUESTS_PER_MINUTE_PER_SESSION="{self.config.voice_requests_per_minute_per_session}"

# Monitoring Configuration
export ENABLE_DETAILED_MONITORING="{str(self.config.enable_detailed_monitoring).lower()}"
export PERFORMANCE_ALERT_THRESHOLD_MS="{self.config.performance_alert_threshold_ms}"
export ERROR_RATE_ALERT_THRESHOLD="{self.config.error_rate_alert_threshold}"

# Security Configuration
export AUDIT_LOG_RETENTION_DAYS="{self.config.audit_log_retention_days}"
export CONSENT_RECORD_RETENTION_DAYS="{self.config.consent_record_retention_days}"

# Resource Limits
export MAX_MEMORY_USAGE_MB="{self.config.max_memory_usage_mb}"
export MAX_CPU_USAGE_PERCENT="{self.config.max_cpu_usage_percent}"
export MAX_DISK_USAGE_MB="{self.config.max_disk_usage_mb}"

# Validate Google Cloud credentials
if [ ! -f "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    echo "Error: Google Cloud credentials file not found at $GOOGLE_APPLICATION_CREDENTIALS"
    exit 1
fi

# Test Google Cloud connectivity
echo "Testing Google Cloud connectivity..."
python3 -c "
from google.cloud import speech
from google.cloud import texttospeech
try:
    speech_client = speech.SpeechClient()
    tts_client = texttospeech.TextToSpeechClient()
    print('Google Cloud services accessible')
except Exception as e:
    print(f'Google Cloud connectivity test failed: {{e}}')
    exit(1)
"

# Install dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Run production validation
echo "Running production validation..."
python3 -c "
from app.deploy.voice_production_config import VoiceProductionManager
manager = VoiceProductionManager()
validation = manager.validate_production_readiness()
if not validation['ready']:
    print('Production validation failed:')
    for error in validation['errors']:
        print(f'  ERROR: {{error}}')
    exit(1)
else:
    print('Production validation passed')
"

# Start the application
echo "Starting voice services..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

echo "Voice services deployment completed successfully!"
"""
        return script
    
    def stop_monitoring(self):
        """Stop monitoring threads."""
        self.monitoring_enabled = False

# Global production manager instance
production_manager = VoiceProductionManager()