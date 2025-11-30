from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.db.store import interview_store as store
from app.services.question_gen import generate_question
from app.services.evaluator import evaluate_answer
from app.services.adaptive import get_next_difficulty

router = APIRouter()

class VerifyCodeRequest(BaseModel):
    access_code: str

class AnswerRequest(BaseModel):
    session_id: str
    answer: str

class StartSessionRequest(BaseModel):
    access_code: str
    name: str
    email: str

@router.post("/verify")
async def verify_code(req: VerifyCodeRequest):
    job = store.get_job_by_code(req.access_code)
    if not job:
        raise HTTPException(status_code=404, detail="Invalid Access Code")
    
    return {
        "valid": True,
        "job": {
            "id": job["id"],
            "title": job["title"],
            "description": job["description"]
        }
    }

@router.post("/start")
async def start_interview_session(req: StartSessionRequest):
    # Verify access code first
    job = store.get_job_by_code(req.access_code)
    if not job:
        raise HTTPException(status_code=404, detail="Invalid Access Code")
    
    # Create interview session
    session_id = store.create_session(
        job_id=job["id"],
        candidate_name=req.name,
        candidate_email=req.email,
        role=job["title"],  # Using job title as role
        job_description=job["description"]
    )
    
    # Generate first question
    first_question = generate_question(
        role=job["title"],
        difficulty="medium",
        job_description=job["description"]
    )
    
    # Update session with first question
    store.update_session(session_id, {
        "history": [{"question": first_question, "answer": None, "score": None}]
    })
    
    return {
        "session_id": session_id,
        "question": first_question,
        "job_title": job["title"]
    }

@router.post("/answer")
async def submit_candidate_answer(req: AnswerRequest):
    session = store.get_session(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session["status"] != "active":
        raise HTTPException(status_code=400, detail="Interview session is not active")
    
    history = session.get("history", [])
    if not history:
        raise HTTPException(status_code=400, detail="No active question")
    
    # Get current question
    current_q = history[-1]
    if current_q["answer"] is not None:
        raise HTTPException(status_code=400, detail="Question already answered")
    
    # Evaluate answer
    evaluation = evaluate_answer(session["role"], current_q["question"], req.answer)
    
    # Update history with answer and evaluation
    current_q["answer"] = req.answer
    current_q["score"] = evaluation.score
    current_q["feedback"] = evaluation.feedback
    current_q["strengths"] = evaluation.strengths
    current_q["weaknesses"] = evaluation.weaknesses
    
    # Determine next difficulty
    next_difficulty = get_next_difficulty(session["current_difficulty"], evaluation.score)
    
    # Generate next question if interview continues
    next_question = None
    is_complete = len(history) >= 10  # Limit to 10 questions
    
    if not is_complete:
        next_question = generate_question(
            session["role"], 
            history=history, 
            difficulty=next_difficulty,
            job_description=session["job_description"]
        )
        history.append({"question": next_question, "answer": None, "score": None})
    
    # Update session
    store.update_session(req.session_id, {
        "history": history,
        "current_difficulty": next_difficulty,
        "status": "completed" if is_complete else "active"
    })
    
    return {
        "evaluation": {
            "score": evaluation.score,
            "strengths": evaluation.strengths,
            "weaknesses": evaluation.weaknesses,
            "feedback": evaluation.feedback
        },
        "next_question": next_question,
        "is_complete": is_complete,
        "question_number": len([q for q in history if q.get("answer") is not None])
    }

@router.get("/session/{session_id}/result")
async def get_interview_result(session_id: str):
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Handle both traditional and voice interview formats
    history = session.get("history", [])
    
    # Check if this is a voice interview with direct history format
    if history and isinstance(history[0], dict) and "question" in history[0] and "answer" in history[0]:
        answered_questions = [q for q in history if q.get("answer") is not None and q.get("score") is not None]
    else:
        # Traditional format - convert to expected format
        answered_questions = []
        for q in history:
            if q.get("answer") is not None:
                answered_questions.append({
                    "question": q["question"],
                    "answer": q["answer"],
                    "score": q.get("score", 0),
                    "feedback": q.get("feedback", "No feedback available"),
                    "strengths": q.get("strengths", "Response provided"),
                    "weaknesses": q.get("weaknesses", "Could be more detailed")
                })
    
    if not answered_questions:
        raise HTTPException(status_code=400, detail="No questions answered yet")
    
    # Calculate overall metrics
    scores = [q["score"] for q in answered_questions if q.get("score") is not None]
    
    if not scores:
        raise HTTPException(status_code=400, detail="No scored questions found")
    
    # Use overall_score from session if available (voice interviews), otherwise calculate
    overall_score = session.get("overall_score")
    if overall_score is None:
        overall_score = sum(scores) / len(scores)
    
    # Categorize performance
    if overall_score >= 8:
        performance = "Excellent"
    elif overall_score >= 6:
        performance = "Good"
    elif overall_score >= 4:
        performance = "Average"
    else:
        performance = "Needs Improvement"
    
    return {
        "candidate_name": session.get("candidate_name", "Unknown"),
        "job_title": session.get("role", "Unknown Role"),
        "overall_score": round(overall_score, 2),
        "performance": performance,
        "total_questions": session.get("total_questions", len(answered_questions)),
        "questions_and_answers": answered_questions,
        "interview_date": session.get("start_time", "Unknown")
    }
    return job

@router.post("/start")
async def start_candidate_session(req: StartSessionRequest):
    job = store.get_job_by_code(req.access_code)
    if not job:
        raise HTTPException(status_code=404, detail="Invalid Access Code")
    
    # Extract role from title or description (heuristic) or default
    # Ideally, we should have stored 'role' in the job. 
    # Let's assume the Title IS the role for now, or we parse it.
    role = job["title"] 
    
    session_id = store.create_session(
        job_id=job["id"],
        candidate_name=req.name,
        candidate_email=req.email,
        role=role,
        job_description=job["description"]
    )
    
    # Generate first question based on Job Description
    try:
        question = generate_question(role, difficulty="medium", job_description=job["description"])
    except Exception as e:
        print(f"Error generating question: {e}")
        # Fallback or error
        raise HTTPException(status_code=500, detail=f"Failed to generate interview question. Check server logs/API keys. Error: {str(e)}")
    
    # Update session
    session = store.get_session(session_id)
    session["current_question"] = question
    store.update_session(session_id, session)
    
    return {"session_id": session_id, "question": question, "role": role}
