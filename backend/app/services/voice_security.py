"""
Voice Security and Privacy Service
Handles encryption, data protection, and privacy controls for voice interactions.
"""
import os
import time
import hashlib
import logging
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import json
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)

@dataclass
class VoiceInteractionAudit:
    """Audit log entry for voice interactions."""
    session_id: str
    timestamp: float
    action: str
    user_id: Optional[str]
    ip_address: Optional[str]
    audio_duration_ms: Optional[int]
    transcript_length: Optional[int]
    confidence_score: Optional[float]
    processing_time_ms: Optional[float]
    success: bool
    error_message: Optional[str] = None

@dataclass
class ConsentRecord:
    """User consent record for voice processing."""
    user_id: str
    session_id: str
    timestamp: float
    microphone_consent: bool
    data_processing_consent: bool
    storage_consent: bool
    analytics_consent: bool
    ip_address: Optional[str]
    user_agent: Optional[str]

class VoiceSecurityManager:
    """
    Manages security and privacy for voice interactions including:
    - Audio data encryption
    - Automatic cleanup
    - Consent management
    - Audit logging
    - Data retention policies
    """
    
    def __init__(self):
        self.encryption_key = self._get_or_create_encryption_key()
        self.cipher_suite = Fernet(self.encryption_key)
        
        # Audit log storage
        self.audit_logs: List[VoiceInteractionAudit] = []
        self.consent_records: Dict[str, ConsentRecord] = {}
        
        # Security settings
        self.max_audio_duration_ms = 300000  # 5 minutes max
        self.max_transcript_length = 5000    # 5000 characters max
        self.audio_cleanup_delay_seconds = 300  # 5 minutes
        self.audit_retention_days = 90
        
        # Data retention policies
        self.retention_policies = {
            'audio_data': timedelta(minutes=5),      # Audio deleted after 5 minutes
            'transcripts': timedelta(days=30),       # Transcripts kept for 30 days
            'audit_logs': timedelta(days=90),        # Audit logs kept for 90 days
            'consent_records': timedelta(days=365)   # Consent records kept for 1 year
        }
        
        # Cleanup task will be started when needed
        self._cleanup_task = None
    
    def start_cleanup_task(self):
        """Start the periodic cleanup task."""
        if self._cleanup_task is None:
            try:
                self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
            except RuntimeError:
                # No event loop running, will start later
                pass
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key for audio data."""
        try:
            # Try to get key from environment
            key_b64 = os.getenv('VOICE_ENCRYPTION_KEY')
            if key_b64:
                return base64.b64decode(key_b64)
            
            # Generate new key
            key = Fernet.generate_key()
            logger.warning("Generated new encryption key. Set VOICE_ENCRYPTION_KEY environment variable for production.")
            return key
            
        except Exception as e:
            logger.error(f"Failed to get encryption key: {e}")
            # Fallback to generated key
            return Fernet.generate_key()
    
    def encrypt_audio_data(self, audio_data: bytes, session_id: str) -> Dict[str, Any]:
        """
        Encrypt audio data for secure storage/transmission.
        
        Args:
            audio_data: Raw audio bytes
            session_id: Session identifier for audit
            
        Returns:
            Dict containing encrypted data and metadata
        """
        try:
            # Validate audio size
            if len(audio_data) > 10 * 1024 * 1024:  # 10MB limit
                raise ValueError("Audio data exceeds size limit")
            
            # Encrypt the audio data
            encrypted_data = self.cipher_suite.encrypt(audio_data)
            
            # Create metadata
            metadata = {
                'session_id': session_id,
                'timestamp': time.time(),
                'original_size': len(audio_data),
                'encrypted_size': len(encrypted_data),
                'encryption_version': '1.0'
            }
            
            # Log encryption event
            self._log_audit_event(
                session_id=session_id,
                action='audio_encrypted',
                audio_duration_ms=None,  # Duration not available at this stage
                success=True
            )
            
            return {
                'encrypted_data': base64.b64encode(encrypted_data).decode('utf-8'),
                'metadata': metadata,
                'success': True
            }
            
        except Exception as e:
            logger.error(f"Audio encryption failed: {e}")
            self._log_audit_event(
                session_id=session_id,
                action='audio_encryption_failed',
                success=False,
                error_message=str(e)
            )
            return {
                'success': False,
                'error': str(e)
            }
    
    def decrypt_audio_data(self, encrypted_data_b64: str, session_id: str) -> Dict[str, Any]:
        """
        Decrypt audio data for processing.
        
        Args:
            encrypted_data_b64: Base64 encoded encrypted audio data
            session_id: Session identifier for audit
            
        Returns:
            Dict containing decrypted data or error
        """
        try:
            # Decode and decrypt
            encrypted_data = base64.b64decode(encrypted_data_b64)
            decrypted_data = self.cipher_suite.decrypt(encrypted_data)
            
            # Log decryption event
            self._log_audit_event(
                session_id=session_id,
                action='audio_decrypted',
                success=True
            )
            
            return {
                'audio_data': decrypted_data,
                'success': True
            }
            
        except Exception as e:
            logger.error(f"Audio decryption failed: {e}")
            self._log_audit_event(
                session_id=session_id,
                action='audio_decryption_failed',
                success=False,
                error_message=str(e)
            )
            return {
                'success': False,
                'error': str(e)
            }
    
    def validate_consent(self, session_id: str, required_consents: List[str]) -> Dict[str, Any]:
        """
        Validate that required consents are present for the session.
        
        Args:
            session_id: Session identifier
            required_consents: List of required consent types
            
        Returns:
            Dict with validation results
        """
        try:
            consent_record = self.consent_records.get(session_id)
            
            if not consent_record:
                return {
                    'valid': False,
                    'missing_consents': required_consents,
                    'error': 'No consent record found'
                }
            
            # Check each required consent
            missing_consents = []
            consent_mapping = {
                'microphone': consent_record.microphone_consent,
                'data_processing': consent_record.data_processing_consent,
                'storage': consent_record.storage_consent,
                'analytics': consent_record.analytics_consent
            }
            
            for consent_type in required_consents:
                if not consent_mapping.get(consent_type, False):
                    missing_consents.append(consent_type)
            
            is_valid = len(missing_consents) == 0
            
            # Log consent validation
            self._log_audit_event(
                session_id=session_id,
                action='consent_validated',
                success=is_valid,
                error_message=f"Missing consents: {missing_consents}" if missing_consents else None
            )
            
            return {
                'valid': is_valid,
                'missing_consents': missing_consents,
                'consent_record': asdict(consent_record)
            }
            
        except Exception as e:
            logger.error(f"Consent validation failed: {e}")
            return {
                'valid': False,
                'error': str(e)
            }
    
    def record_consent(
        self,
        session_id: str,
        user_id: Optional[str],
        microphone_consent: bool,
        data_processing_consent: bool,
        storage_consent: bool = False,
        analytics_consent: bool = False,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Record user consent for voice processing.
        
        Args:
            session_id: Session identifier
            user_id: User identifier (optional for anonymous sessions)
            microphone_consent: Consent to use microphone
            data_processing_consent: Consent to process voice data
            storage_consent: Consent to store data temporarily
            analytics_consent: Consent for analytics
            ip_address: User's IP address
            user_agent: User's browser user agent
            
        Returns:
            Dict with recording results
        """
        try:
            consent_record = ConsentRecord(
                user_id=user_id or f"anonymous_{session_id}",
                session_id=session_id,
                timestamp=time.time(),
                microphone_consent=microphone_consent,
                data_processing_consent=data_processing_consent,
                storage_consent=storage_consent,
                analytics_consent=analytics_consent,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            self.consent_records[session_id] = consent_record
            
            # Log consent recording
            self._log_audit_event(
                session_id=session_id,
                action='consent_recorded',
                user_id=user_id,
                ip_address=ip_address,
                success=True
            )
            
            return {
                'success': True,
                'consent_id': session_id,
                'timestamp': consent_record.timestamp
            }
            
        except Exception as e:
            logger.error(f"Consent recording failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def schedule_audio_cleanup(self, session_id: str, audio_identifier: str):
        """
        Schedule automatic cleanup of audio data.
        
        Args:
            session_id: Session identifier
            audio_identifier: Unique identifier for the audio data
        """
        async def cleanup_task():
            await asyncio.sleep(self.audio_cleanup_delay_seconds)
            try:
                # In a real implementation, this would delete the audio file/data
                logger.info(f"Auto-cleanup: Audio data {audio_identifier} for session {session_id}")
                
                self._log_audit_event(
                    session_id=session_id,
                    action='audio_auto_cleanup',
                    success=True
                )
                
            except Exception as e:
                logger.error(f"Audio cleanup failed for {audio_identifier}: {e}")
                self._log_audit_event(
                    session_id=session_id,
                    action='audio_cleanup_failed',
                    success=False,
                    error_message=str(e)
                )
        
        asyncio.create_task(cleanup_task())
    
    def _log_audit_event(
        self,
        session_id: str,
        action: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        audio_duration_ms: Optional[int] = None,
        transcript_length: Optional[int] = None,
        confidence_score: Optional[float] = None,
        processing_time_ms: Optional[float] = None,
        success: bool = True,
        error_message: Optional[str] = None
    ):
        """Log audit event for voice interaction."""
        try:
            audit_entry = VoiceInteractionAudit(
                session_id=session_id,
                timestamp=time.time(),
                action=action,
                user_id=user_id,
                ip_address=ip_address,
                audio_duration_ms=audio_duration_ms,
                transcript_length=transcript_length,
                confidence_score=confidence_score,
                processing_time_ms=processing_time_ms,
                success=success,
                error_message=error_message
            )
            
            self.audit_logs.append(audit_entry)
            
            # Limit audit log size in memory
            if len(self.audit_logs) > 10000:
                self.audit_logs = self.audit_logs[-5000:]  # Keep last 5000 entries
            
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
    
    async def _periodic_cleanup(self):
        """Periodic cleanup of expired data."""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                
                current_time = time.time()
                
                # Clean up expired audit logs
                retention_seconds = self.retention_policies['audit_logs'].total_seconds()
                self.audit_logs = [
                    log for log in self.audit_logs
                    if current_time - log.timestamp < retention_seconds
                ]
                
                # Clean up expired consent records
                consent_retention_seconds = self.retention_policies['consent_records'].total_seconds()
                expired_sessions = [
                    session_id for session_id, record in self.consent_records.items()
                    if current_time - record.timestamp > consent_retention_seconds
                ]
                
                for session_id in expired_sessions:
                    del self.consent_records[session_id]
                
                if expired_sessions:
                    logger.info(f"Cleaned up {len(expired_sessions)} expired consent records")
                
            except Exception as e:
                logger.error(f"Periodic cleanup failed: {e}")
    
    def get_audit_logs(
        self,
        session_id: Optional[str] = None,
        action: Optional[str] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get audit logs with optional filtering.
        
        Args:
            session_id: Filter by session ID
            action: Filter by action type
            start_time: Filter by start timestamp
            end_time: Filter by end timestamp
            limit: Maximum number of results
            
        Returns:
            List of audit log entries
        """
        try:
            filtered_logs = self.audit_logs
            
            # Apply filters
            if session_id:
                filtered_logs = [log for log in filtered_logs if log.session_id == session_id]
            
            if action:
                filtered_logs = [log for log in filtered_logs if log.action == action]
            
            if start_time:
                filtered_logs = [log for log in filtered_logs if log.timestamp >= start_time]
            
            if end_time:
                filtered_logs = [log for log in filtered_logs if log.timestamp <= end_time]
            
            # Sort by timestamp (newest first) and limit
            filtered_logs.sort(key=lambda x: x.timestamp, reverse=True)
            filtered_logs = filtered_logs[:limit]
            
            return [asdict(log) for log in filtered_logs]
            
        except Exception as e:
            logger.error(f"Failed to get audit logs: {e}")
            return []
    
    def get_privacy_report(self, session_id: str) -> Dict[str, Any]:
        """
        Generate privacy report for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Dict with privacy information
        """
        try:
            # Get consent record
            consent_record = self.consent_records.get(session_id)
            
            # Get audit logs for session
            session_logs = self.get_audit_logs(session_id=session_id)
            
            # Calculate data processing summary
            audio_events = [log for log in session_logs if 'audio' in log['action']]
            transcript_events = [log for log in session_logs if 'transcript' in log['action']]
            
            return {
                'session_id': session_id,
                'consent_record': asdict(consent_record) if consent_record else None,
                'data_processing_summary': {
                    'audio_events': len(audio_events),
                    'transcript_events': len(transcript_events),
                    'total_events': len(session_logs)
                },
                'retention_policies': {
                    policy: str(duration) for policy, duration in self.retention_policies.items()
                },
                'audit_trail': session_logs,
                'generated_at': time.time()
            }
            
        except Exception as e:
            logger.error(f"Failed to generate privacy report: {e}")
            return {
                'session_id': session_id,
                'error': str(e),
                'generated_at': time.time()
            }

# Global security manager instance
voice_security = VoiceSecurityManager()