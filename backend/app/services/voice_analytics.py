"""
Voice interaction analytics service for tracking and analyzing voice interview metrics.
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict
import statistics

logger = logging.getLogger(__name__)

@dataclass
class VoiceInteractionMetric:
    """Individual voice interaction metric."""
    session_id: str
    candidate_id: str
    question_id: str
    interaction_id: str
    timestamp: datetime
    mode: str  # 'voice', 'text', 'hybrid'
    
    # Recording metrics
    recording_duration: float = 0.0
    audio_quality_score: float = 0.0
    average_audio_level: float = 0.0
    peak_audio_level: float = 0.0
    
    # Recognition metrics
    transcript: str = ""
    confidence_score: float = 0.0
    processing_time: float = 0.0
    
    # Interaction metrics
    total_duration: float = 0.0
    edit_count: int = 0
    replay_count: int = 0
    error_occurred: bool = False
    error_type: Optional[str] = None
    fallback_used: bool = False
    fallback_reason: Optional[str] = None
    
    # Quality metrics
    final_answer_length: int = 0
    quality_score: float = 0.0

@dataclass
class SessionAnalytics:
    """Analytics summary for a complete session."""
    session_id: str
    candidate_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    
    # Interaction counts
    total_interactions: int = 0
    voice_interactions: int = 0
    text_interactions: int = 0
    
    # Quality metrics
    average_confidence: float = 0.0
    average_quality_score: float = 0.0
    average_processing_time: float = 0.0
    
    # Error metrics
    error_rate: float = 0.0
    fallback_rate: float = 0.0
    
    # Engagement metrics
    total_recording_time: float = 0.0
    average_interaction_duration: float = 0.0

class VoiceAnalyticsService:
    """Service for tracking and analyzing voice interaction metrics."""
    
    def __init__(self):
        self.interaction_metrics: Dict[str, List[VoiceInteractionMetric]] = defaultdict(list)
        self.session_analytics: Dict[str, SessionAnalytics] = {}
    
    def record_interaction_metric(self, metric: VoiceInteractionMetric):
        """Record a voice interaction metric."""
        try:
            self.interaction_metrics[metric.session_id].append(metric)
            self._update_session_analytics(metric)
            logger.info(f"Recorded voice interaction metric for session {metric.session_id}")
        except Exception as e:
            logger.error(f"Error recording interaction metric: {e}")
    
    def _update_session_analytics(self, metric: VoiceInteractionMetric):
        """Update session analytics with new metric."""
        session_id = metric.session_id
        
        if session_id not in self.session_analytics:
            self.session_analytics[session_id] = SessionAnalytics(
                session_id=session_id,
                candidate_id=metric.candidate_id,
                start_time=metric.timestamp
            )
        
        analytics = self.session_analytics[session_id]
        analytics.end_time = metric.timestamp
        analytics.total_interactions += 1
        
        if metric.mode == 'voice':
            analytics.voice_interactions += 1
        else:
            analytics.text_interactions += 1
        
        # Update averages
        all_metrics = self.interaction_metrics[session_id]
        
        confidence_scores = [m.confidence_score for m in all_metrics if m.confidence_score > 0]
        if confidence_scores:
            analytics.average_confidence = statistics.mean(confidence_scores)
        
        quality_scores = [m.quality_score for m in all_metrics if m.quality_score > 0]
        if quality_scores:
            analytics.average_quality_score = statistics.mean(quality_scores)
        
        processing_times = [m.processing_time for m in all_metrics if m.processing_time > 0]
        if processing_times:
            analytics.average_processing_time = statistics.mean(processing_times)
        
        # Calculate error rates
        error_count = len([m for m in all_metrics if m.error_occurred])
        analytics.error_rate = error_count / len(all_metrics) if all_metrics else 0
        
        fallback_count = len([m for m in all_metrics if m.fallback_used])
        analytics.fallback_rate = fallback_count / len(all_metrics) if all_metrics else 0
        
        # Update engagement metrics
        analytics.total_recording_time = sum(m.recording_duration for m in all_metrics)
        durations = [m.total_duration for m in all_metrics if m.total_duration > 0]
        if durations:
            analytics.average_interaction_duration = statistics.mean(durations)
    
    def get_session_analytics(self, session_id: str) -> Optional[SessionAnalytics]:
        """Get analytics for a specific session."""
        return self.session_analytics.get(session_id)
    
    def get_session_metrics(self, session_id: str) -> List[VoiceInteractionMetric]:
        """Get all metrics for a specific session."""
        return self.interaction_metrics.get(session_id, [])
    
    def get_comprehensive_report(self, session_id: str) -> Dict[str, Any]:
        """Generate comprehensive analytics report for a session."""
        analytics = self.get_session_analytics(session_id)
        metrics = self.get_session_metrics(session_id)
        
        if not analytics:
            return {"error": "Session not found"}
        
        return {
            "session": asdict(analytics),
            "metrics_summary": {
                "total_metrics": len(metrics),
                "time_range": {
                    "start": analytics.start_time.isoformat(),
                    "end": analytics.end_time.isoformat() if analytics.end_time else None,
                    "duration_minutes": self._calculate_session_duration(analytics)
                }
            },
            "quality_analysis": self._analyze_quality_trends(metrics),
            "usage_patterns": self._analyze_usage_patterns(metrics),
            "performance_metrics": self._analyze_performance(metrics),
            "error_analysis": self._analyze_errors(metrics)
        }
    
    def _calculate_session_duration(self, analytics: SessionAnalytics) -> float:
        """Calculate session duration in minutes."""
        if not analytics.end_time:
            return 0.0
        
        duration = analytics.end_time - analytics.start_time
        return duration.total_seconds() / 60.0
    
    def _analyze_quality_trends(self, metrics: List[VoiceInteractionMetric]) -> Dict[str, Any]:
        """Analyze quality trends over time."""
        if not metrics:
            return {}
        
        confidence_scores = [m.confidence_score for m in metrics if m.confidence_score > 0]
        quality_scores = [m.quality_score for m in metrics if m.quality_score > 0]
        
        return {
            "average_confidence": statistics.mean(confidence_scores) if confidence_scores else 0,
            "average_quality": statistics.mean(quality_scores) if quality_scores else 0,
            "confidence_range": {
                "min": min(confidence_scores) if confidence_scores else 0,
                "max": max(confidence_scores) if confidence_scores else 0
            }
        }
    
    def _analyze_usage_patterns(self, metrics: List[VoiceInteractionMetric]) -> Dict[str, Any]:
        """Analyze usage patterns."""
        if not metrics:
            return {}
        
        mode_usage = defaultdict(int)
        for metric in metrics:
            mode_usage[metric.mode] += 1
        
        return {
            "mode_distribution": dict(mode_usage),
            "voice_adoption_rate": mode_usage['voice'] / len(metrics) if metrics else 0
        }
    
    def _analyze_performance(self, metrics: List[VoiceInteractionMetric]) -> Dict[str, Any]:
        """Analyze performance metrics."""
        if not metrics:
            return {}
        
        processing_times = [m.processing_time for m in metrics if m.processing_time > 0]
        recording_durations = [m.recording_duration for m in metrics if m.recording_duration > 0]
        
        return {
            "average_processing_time": statistics.mean(processing_times) if processing_times else 0,
            "average_recording_duration": statistics.mean(recording_durations) if recording_durations else 0,
            "total_recording_time": sum(recording_durations)
        }
    
    def _analyze_errors(self, metrics: List[VoiceInteractionMetric]) -> Dict[str, Any]:
        """Analyze error patterns."""
        if not metrics:
            return {}
        
        error_metrics = [m for m in metrics if m.error_occurred]
        fallback_metrics = [m for m in metrics if m.fallback_used]
        
        return {
            "error_rate": len(error_metrics) / len(metrics) if metrics else 0,
            "fallback_rate": len(fallback_metrics) / len(metrics) if metrics else 0,
            "total_errors": len(error_metrics),
            "total_fallbacks": len(fallback_metrics)
        }
    
    def export_session_data(self, session_id: str) -> Dict[str, Any]:
        """Export all data for a session."""
        analytics = self.get_session_analytics(session_id)
        metrics = self.get_session_metrics(session_id)
        
        if not analytics:
            return {"error": "Session not found"}
        
        return {
            "session_analytics": asdict(analytics),
            "interaction_metrics": [asdict(m) for m in metrics],
            "comprehensive_report": self.get_comprehensive_report(session_id),
            "export_timestamp": datetime.utcnow().isoformat()
        }

# Global analytics service instance
voice_analytics_service = VoiceAnalyticsService()