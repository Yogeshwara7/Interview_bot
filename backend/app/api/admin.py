from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from app.db.store import interview_store as store

router = APIRouter()

class CreateJobRequest(BaseModel):
    title: str
    description: str
    role: str # e.g., "React Developer" - used for the AI persona

@router.post("/jobs")
async def create_job(req: CreateJobRequest):
    job = store.create_job(req.title, req.description)
    return {
        "success": True,
        "job": job,
        "message": f"Job '{req.title}' created successfully"
    }

@router.get("/jobs")
async def get_all_jobs():
    jobs = store.get_all_jobs()
    return {"jobs": jobs}

@router.get("/jobs/{job_id}/interviews")
async def get_job_interviews(job_id: str):
    interviews = store.get_interviews_by_job(job_id)
    return {"interviews": interviews}

@router.get("/interviews/{interview_id}")
async def get_interview_details(interview_id: str):
    interview = store.get_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    
    # Calculate overall score
    history = interview.get("history", [])
    scores = [q.get("score", 0) for q in history if q.get("score") is not None]
    overall_score = sum(scores) / len(scores) if scores else 0
    
    return {
        "interview": interview,
        "overall_score": round(overall_score, 2),
        "total_questions": len(history),
        "answered_questions": len(scores)
    }

@router.get("/jobs")
async def get_jobs():
    return store.get_all_jobs()
