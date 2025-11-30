"""
Voice analytics API endpoints.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from ..services.voice_analytics import voice_analytics_service, VoiceInteractionMetric

router = APIRouter(prefix="/api/voice-analytics", tags=["voice-analytics"])

class VoiceMetricRequest(BaseModel):
    """Request model for recording voice metrics."""
    session_id: str
    candidate_id: str
    question_id: str
    interaction_id: str
    mode: str
    recording_duration: Optional[float] = 0.0
    audio_quality_score: Optional[float] = 0.0
    average_audio_level: Optional[float] = 0.0
    peak_audio_level: Optional[float] = 0.0
    transcript: Optional[str] = ""
    confidence_score: Optional[float] = 0.0
    processing_time: Optional[float] = 0.0
    total_duration: Optional[float] = 0.0
    edit_count: Optional[int] = 0
    replay_count: Optional[int] = 0
    error_occurred: Optional[bool] = False
    error_type: Optional[str] = None
    fallback_used: Optional[bool] = False
    fallback_reason: Optional[str] = None
    final_answer_length: Optional[int] = 0

@router.post("/sessions/{session_id}/start")
async def start_session_analytics(
    session_id: str,
    candidate_id: str
):
    """Start analytics tracking for a session."""
    try:
        analytics = voice_analytics_service.start_session(session_id, candidate_id)
        return {
            "success": True,
            "session_id": session_id,
            "analytics": {
                "session_id": analytics.session_id,
                "candidate_id": analytics.candidate_id,
                "start_time": analytics.start_time.isoformat()
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start analytics: {str(e)}")

@router.post("/sessions/{session_id}/end")
async def end_session_analytics(
    session_id: str
):
    """End analytics tracking for a session."""
    try:
        voice_analytics_service.end_session(session_id)
        return {
            "success": True,
            "session_id": session_id,
            "end_time": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to end analytics: {str(e)}")

@router.post("/metrics")
async def record_voice_metric(
    metric_request: VoiceMetricRequest
):
    """Record a voice interaction metric."""
    try:
        metric = voice_analytics_service.record_voice_interaction(
            session_id=metric_request.session_id,
            candidate_id=metric_request.candidate_id,
            question_id=metric_request.question_id,
            interaction_id=metric_request.interaction_id,
            mode=metric_request.mode,
            recording_duration=metric_request.recording_duration,
            audio_quality_score=metric_request.audio_quality_score,
            average_audio_level=metric_request.average_audio_level,
            peak_audio_level=metric_request.peak_audio_level,
            transcript=metric_request.transcript,
            confidence_score=metric_request.confidence_score,
            processing_time=metric_request.processing_time,
            total_duration=metric_request.total_duration,
            edit_count=metric_request.edit_count,
            replay_count=metric_request.replay_count,
            error_occurred=metric_request.error_occurred,
            error_type=metric_request.error_type,
            fallback_used=metric_request.fallback_used,
            fallback_reason=metric_request.fallback_reason,
            final_answer_length=metric_request.final_answer_length
        )
        
        return {
            "success": True,
            "metric_id": metric.interaction_id,
            "quality_score": metric.quality_score,
            "timestamp": metric.timestamp.isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record metric: {str(e)}")

@router.get("/sessions/{session_id}")
async def get_session_analytics(
    session_id: str
):
    """Get analytics for a specific session."""
    try:
        analytics = voice_analytics_service.get_session_analytics(session_id)
        
        if not analytics:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "success": True,
            "analytics": {
                "session_id": analytics.session_id,
                "candidate_id": analytics.candidate_id,
                "start_time": analytics.start_time.isoformat(),
                "end_time": analytics.end_time.isoformat() if analytics.end_time else None,
                "total_interactions": analytics.total_interactions,
                "voice_interactions": analytics.voice_interactions,
                "text_interactions": analytics.text_interactions,
                "hybrid_interactions": analytics.hybrid_interactions,
                "mode_switches": analytics.mode_switches,
                "average_confidence": analytics.average_confidence,
                "average_quality_score": analytics.average_quality_score,
                "average_processing_time": analytics.average_processing_time,
                "error_rate": analytics.error_rate,
                "fallback_rate": analytics.fallback_rate,
                "success_rate": analytics.success_rate,
                "total_recording_time": analytics.total_recording_time,
                "average_recording_time": analytics.average_recording_time,
                "total_replays": analytics.total_replays,
                "total_edits": analytics.total_edits
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")

@router.get("/sessions/{session_id}/metrics")
async def get_session_metrics(
    session_id: str
):
    """Get all metrics for a specific session."""
    try:
        metrics = voice_analytics_service.get_session_metrics(session_id)
        
        return {
            "success": True,
            "session_id": session_id,
            "metrics_count": len(metrics),
            "metrics": [
                {
                    "interaction_id": m.interaction_id,
                    "question_id": m.question_id,
                    "timestamp": m.timestamp.isoformat(),
                    "mode": m.mode,
                    "recording_duration": m.recording_duration,
                    "confidence_score": m.confidence_score,
                    "quality_score": m.quality_score,
                    "processing_time": m.processing_time,
                    "error_occurred": m.error_occurred,
                    "fallback_used": m.fallback_used
                }
                for m in metrics
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")

@router.get("/sessions/{session_id}/report")
async def get_comprehensive_report(
    session_id: str
):
    """Get comprehensive analytics report for a session."""
    try:
        report = voice_analytics_service.get_comprehensive_report(session_id)
        
        if "error" in report:
            raise HTTPException(status_code=404, detail=report["error"])
        
        return {
            "success": True,
            "report": report
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {str(e)}")

@router.get("/sessions/{session_id}/export")
async def export_session_data(
    session_id: str
):
    """Export all data for a session."""
    try:
        data = voice_analytics_service.export_session_data(session_id)
        
        if "error" in data:
            raise HTTPException(status_code=404, detail=data["error"])
        
        return {
            "success": True,
            "export_data": data
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export data: {str(e)}")

@router.get("/aggregate")
async def get_aggregate_analytics(
    candidate_ids: Optional[List[str]] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None)
):
    """Get aggregate analytics across multiple sessions."""
    try:
        analytics = voice_analytics_service.get_aggregate_analytics(
            candidate_ids=candidate_ids,
            start_date=start_date,
            end_date=end_date
        )
        
        if "error" in analytics:
            raise HTTPException(status_code=404, detail=analytics["error"])
        
        return {
            "success": True,
            "analytics": analytics
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get aggregate analytics: {str(e)}")

@router.get("/health")
async def get_analytics_health():
    """Get analytics service health status."""
    try:
        total_sessions = len(voice_analytics_service.session_analytics)
        total_metrics = sum(len(metrics) for metrics in voice_analytics_service.metrics.values())
        
        return {
            "success": True,
            "status": "healthy",
            "statistics": {
                "total_sessions": total_sessions,
                "total_metrics": total_metrics,
                "active_sessions": len([
                    s for s in voice_analytics_service.session_analytics.values()
                    if s.end_time is None
                ])
            }
        }
    except Exception as e:
        return {
            "success": False,
            "status": "unhealthy",
            "error": str(e)
        }