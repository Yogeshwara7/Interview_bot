"""
Voice Security and Privacy API
Provides endpoints for consent management, audit logs, and privacy controls.
"""
import time
import logging
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel

from ..services.voice_security import voice_security

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice/security", tags=["voice-security"])

class ConsentRequest(BaseModel):
    """Request model for recording user consent."""
    session_id: str
    user_id: Optional[str] = None
    microphone_consent: bool
    data_processing_consent: bool
    storage_consent: bool = False
    analytics_consent: bool = False

class ConsentResponse(BaseModel):
    """Response model for consent recording."""
    success: bool
    consent_id: Optional[str] = None
    timestamp: Optional[float] = None
    error: Optional[str] = None

class AuditLogQuery(BaseModel):
    """Query parameters for audit logs."""
    session_id: Optional[str] = None
    action: Optional[str] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    limit: int = 100

class PrivacyReportResponse(BaseModel):
    """Privacy report response model."""
    session_id: str
    consent_record: Optional[Dict[str, Any]] = None
    data_processing_summary: Dict[str, Any]
    retention_policies: Dict[str, str]
    audit_trail: List[Dict[str, Any]]
    generated_at: float
    error: Optional[str] = None

def get_client_ip(request: Request) -> str:
    """Extract client IP address from request."""
    # Check for forwarded headers first (for reverse proxy setups)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip
    
    # Fallback to direct client IP
    return request.client.host if request.client else "unknown"

@router.post("/consent", response_model=ConsentResponse)
async def record_consent(consent_request: ConsentRequest, request: Request):
    """
    Record user consent for voice processing.
    
    This endpoint must be called before any voice processing begins.
    """
    try:
        # Extract client information
        client_ip = get_client_ip(request)
        user_agent = request.headers.get("User-Agent", "unknown")
        
        # Record consent
        result = voice_security.record_consent(
            session_id=consent_request.session_id,
            user_id=consent_request.user_id,
            microphone_consent=consent_request.microphone_consent,
            data_processing_consent=consent_request.data_processing_consent,
            storage_consent=consent_request.storage_consent,
            analytics_consent=consent_request.analytics_consent,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        if result['success']:
            return ConsentResponse(
                success=True,
                consent_id=result['consent_id'],
                timestamp=result['timestamp']
            )
        else:
            return ConsentResponse(
                success=False,
                error=result['error']
            )
            
    except Exception as e:
        logger.error(f"Consent recording failed: {e}")
        return ConsentResponse(
            success=False,
            error=str(e)
        )

@router.get("/consent/{session_id}")
async def get_consent_status(session_id: str):
    """Get consent status for a session."""
    try:
        # Validate consent for all possible requirements
        all_consents = ['microphone', 'data_processing', 'storage', 'analytics']
        validation_result = voice_security.validate_consent(session_id, all_consents)
        
        return {
            'session_id': session_id,
            'consent_valid': validation_result['valid'],
            'consent_record': validation_result.get('consent_record'),
            'missing_consents': validation_result.get('missing_consents', []),
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get consent status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get consent status: {str(e)}")

@router.post("/validate-consent/{session_id}")
async def validate_session_consent(session_id: str, required_consents: List[str]):
    """
    Validate that required consents are present for voice processing.
    
    Args:
        session_id: Session identifier
        required_consents: List of required consent types (microphone, data_processing, storage, analytics)
    """
    try:
        validation_result = voice_security.validate_consent(session_id, required_consents)
        
        if not validation_result['valid']:
            raise HTTPException(
                status_code=403,
                detail={
                    'message': 'Required consents not provided',
                    'missing_consents': validation_result['missing_consents']
                }
            )
        
        return {
            'session_id': session_id,
            'consent_valid': True,
            'consent_record': validation_result['consent_record'],
            'timestamp': time.time()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Consent validation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Consent validation failed: {str(e)}")

@router.post("/encrypt-audio")
async def encrypt_audio_data(session_id: str, audio_data_b64: str):
    """
    Encrypt audio data for secure storage/transmission.
    
    Args:
        session_id: Session identifier
        audio_data_b64: Base64 encoded audio data
    """
    try:
        # Validate consent first
        validation_result = voice_security.validate_consent(session_id, ['microphone', 'data_processing'])
        if not validation_result['valid']:
            raise HTTPException(
                status_code=403,
                detail={
                    'message': 'Required consents not provided for audio encryption',
                    'missing_consents': validation_result['missing_consents']
                }
            )
        
        # Decode and encrypt audio
        import base64
        audio_data = base64.b64decode(audio_data_b64)
        
        result = voice_security.encrypt_audio_data(audio_data, session_id)
        
        if result['success']:
            # Schedule automatic cleanup
            audio_id = f"{session_id}_{int(time.time())}"
            voice_security.schedule_audio_cleanup(session_id, audio_id)
            
            return {
                'success': True,
                'encrypted_data': result['encrypted_data'],
                'metadata': result['metadata'],
                'audio_id': audio_id
            }
        else:
            raise HTTPException(status_code=500, detail=result['error'])
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audio encryption failed: {e}")
        raise HTTPException(status_code=500, detail=f"Audio encryption failed: {str(e)}")

@router.post("/decrypt-audio")
async def decrypt_audio_data(session_id: str, encrypted_data_b64: str):
    """
    Decrypt audio data for processing.
    
    Args:
        session_id: Session identifier
        encrypted_data_b64: Base64 encoded encrypted audio data
    """
    try:
        # Validate consent
        validation_result = voice_security.validate_consent(session_id, ['data_processing'])
        if not validation_result['valid']:
            raise HTTPException(
                status_code=403,
                detail={
                    'message': 'Required consents not provided for audio decryption',
                    'missing_consents': validation_result['missing_consents']
                }
            )
        
        result = voice_security.decrypt_audio_data(encrypted_data_b64, session_id)
        
        if result['success']:
            # Return base64 encoded audio for API response
            import base64
            return {
                'success': True,
                'audio_data_b64': base64.b64encode(result['audio_data']).decode('utf-8')
            }
        else:
            raise HTTPException(status_code=500, detail=result['error'])
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audio decryption failed: {e}")
        raise HTTPException(status_code=500, detail=f"Audio decryption failed: {str(e)}")

@router.post("/audit-logs")
async def get_audit_logs(query: AuditLogQuery):
    """
    Get audit logs with optional filtering.
    
    Note: This endpoint should be restricted to authorized users in production.
    """
    try:
        logs = voice_security.get_audit_logs(
            session_id=query.session_id,
            action=query.action,
            start_time=query.start_time,
            end_time=query.end_time,
            limit=query.limit
        )
        
        return {
            'audit_logs': logs,
            'count': len(logs),
            'query': query.dict(),
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get audit logs: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get audit logs: {str(e)}")

@router.get("/privacy-report/{session_id}", response_model=PrivacyReportResponse)
async def get_privacy_report(session_id: str):
    """
    Generate privacy report for a session.
    
    This provides transparency about what data was processed and how.
    """
    try:
        report = voice_security.get_privacy_report(session_id)
        
        return PrivacyReportResponse(**report)
        
    except Exception as e:
        logger.error(f"Failed to generate privacy report: {e}")
        return PrivacyReportResponse(
            session_id=session_id,
            data_processing_summary={},
            retention_policies={},
            audit_trail=[],
            generated_at=time.time(),
            error=str(e)
        )

@router.delete("/session-data/{session_id}")
async def delete_session_data(session_id: str):
    """
    Delete all data associated with a session (right to be forgotten).
    
    This removes:
    - Consent records
    - Audit logs for the session
    - Any cached data
    """
    try:
        deleted_items = {
            'consent_record': False,
            'audit_logs': 0,
            'cached_data': False
        }
        
        # Remove consent record
        if session_id in voice_security.consent_records:
            del voice_security.consent_records[session_id]
            deleted_items['consent_record'] = True
        
        # Remove audit logs for session
        original_count = len(voice_security.audit_logs)
        voice_security.audit_logs = [
            log for log in voice_security.audit_logs
            if log.session_id != session_id
        ]
        deleted_items['audit_logs'] = original_count - len(voice_security.audit_logs)
        
        # Clear any cached data (if using performance optimizer)
        try:
            from ..services.voice_performance_optimizer import voice_optimizer
            # Remove session from preprocessing cache
            if session_id in voice_optimizer.preprocessing_cache:
                del voice_optimizer.preprocessing_cache[session_id]
                deleted_items['cached_data'] = True
        except ImportError:
            pass
        
        # Log the deletion
        voice_security._log_audit_event(
            session_id=session_id,
            action='session_data_deleted',
            success=True
        )
        
        return {
            'session_id': session_id,
            'deleted_items': deleted_items,
            'timestamp': time.time(),
            'message': 'Session data deleted successfully'
        }
        
    except Exception as e:
        logger.error(f"Failed to delete session data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete session data: {str(e)}")

@router.get("/retention-policies")
async def get_retention_policies():
    """Get current data retention policies."""
    try:
        policies = {
            policy: str(duration) 
            for policy, duration in voice_security.retention_policies.items()
        }
        
        return {
            'retention_policies': policies,
            'description': {
                'audio_data': 'Raw audio data is automatically deleted after processing',
                'transcripts': 'Text transcripts are kept for interview evaluation',
                'audit_logs': 'Security and compliance audit trail',
                'consent_records': 'User consent records for legal compliance'
            },
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get retention policies: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get retention policies: {str(e)}")

@router.get("/security-status")
async def get_security_status():
    """Get overall security status and statistics."""
    try:
        current_time = time.time()
        
        # Calculate statistics
        total_consents = len(voice_security.consent_records)
        total_audit_logs = len(voice_security.audit_logs)
        
        # Recent activity (last 24 hours)
        recent_logs = [
            log for log in voice_security.audit_logs
            if current_time - log.timestamp < 86400
        ]
        
        # Security events
        security_events = [
            log for log in recent_logs
            if log.action in ['consent_recorded', 'audio_encrypted', 'audio_decrypted', 'session_data_deleted']
        ]
        
        return {
            'security_status': 'active',
            'statistics': {
                'total_consent_records': total_consents,
                'total_audit_logs': total_audit_logs,
                'recent_activity_24h': len(recent_logs),
                'security_events_24h': len(security_events)
            },
            'encryption': {
                'enabled': True,
                'algorithm': 'Fernet (AES 128)',
                'key_rotation': 'Manual'
            },
            'compliance': {
                'gdpr_ready': True,
                'audit_logging': True,
                'data_retention': True,
                'right_to_be_forgotten': True
            },
            'timestamp': current_time
        }
        
    except Exception as e:
        logger.error(f"Failed to get security status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get security status: {str(e)}")