from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.question_gen import generate_question
from app.services.evaluator import evaluate_answer
from app.services.adaptive import get_next_difficulty
from app.db.store import interview_store as store

router = APIRouter()

class StartRequest(BaseModel):
    role: str
    job_description: str = ""

class AnswerRequest(BaseModel):
    session_id: str
    answer: str

@router.post("/start")
async def start_interview(req: StartRequest):
    session_id = store.create_session(req.role, req.job_description)
    
    # Generate first question
    first_question = generate_question(req.role, difficulty="medium", job_description=req.job_description)
    
    # Update session with first question
    store.update_session(session_id, {
        "history": [{"question": first_question, "answer": None, "score": None}]
    })
    
    return {
        "session_id": session_id,
        "question": first_question
    }

@router.post("/answer")
async def submit_answer(req: AnswerRequest):
    session = store.get_session(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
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
    
    # Determine next difficulty
    next_difficulty = get_next_difficulty(session["current_difficulty"], evaluation.score)
    
    # Generate next question if interview continues
    next_question = None
    if len(history) < 5:  # Limit to 5 questions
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
        "status": "completed" if next_question is None else "active"
    })
    
    return {
        "evaluation": {
            "score": evaluation.score,
            "strengths": evaluation.strengths,
            "weaknesses": evaluation.weaknesses,
            "feedback": evaluation.feedback
        },
        "next_question": next_question,
        "is_complete": next_question is None
    }

@router.get("/session/{session_id}")
async def get_session_details(session_id: str):
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session
    
    # Generate first question
    question = generate_question(req.role, difficulty="medium", job_description=req.job_description)
    
    # Update session
    session = store.get_session(session_id)
    session["current_question"] = question
    store.update_session(session_id, session)
    
    return {"session_id": session_id, "question": question}

@router.post("/answer")
async def submit_answer(req: AnswerRequest):
    session = store.get_session(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    role = session["role"]
    current_q = session.get("current_question")
    
    # Evaluate
    evaluation = evaluate_answer(role, current_q, req.answer)
    
    # Update History
    history_item = {
        "question": current_q,
        "answer": req.answer,
        "evaluation": evaluation
    }
    session["history"].append(history_item)
    
    # Determine Next Step
    next_diff = get_next_difficulty(session["current_difficulty"], evaluation["score"])
    session["current_difficulty"] = next_diff
    
    # Check if interview should end (e.g., 5 questions)
    if len(session["history"]) >= 5:
        session["status"] = "completed"
        store.update_session(req.session_id, session)
        return {"status": "completed", "message": "Interview finished"}
    
    # Generate Next Question
    next_q = generate_question(role, session["history"], next_diff, session.get("job_description", ""))
    session["current_question"] = next_q
    store.update_session(req.session_id, session)
    
    return {"status": "continue", "next_question": next_q}

@router.get("/result/{session_id}")
async def get_result(session_id: str):
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    return session
