from app.core.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate

llm = get_llm()

def generate_question(role: str, history: list = None, difficulty: str = "medium", job_description: str = ""):
    jd_context = f"\nJob Description:\n{job_description}\n" if job_description else ""
    
    # Examples of good short questions by role
    examples = {
        "React Developer": [
            "What's the difference between useState and useRef?",
            "How do you prevent unnecessary re-renders in React?",
            "Explain the virtual DOM in one sentence."
        ],
        "Python Developer": [
            "What's the difference between a list and a tuple?",
            "How do you handle exceptions in Python?",
            "What is a decorator?"
        ],
        "Node.js Developer": [
            "What's the event loop in Node.js?",
            "How do you handle async operations?",
            "What's the difference between require() and import?"
        ]
    }
    
    role_examples = examples.get(role, examples["Python Developer"])
    example_text = "Examples of good short questions:\n" + "\n".join([f"- {q}" for q in role_examples[:2]])
    
    system_instruction = (
        f"You are a technical interviewer for a {role} position.{jd_context}\n"
        "Ask SHORT, DIRECT questions only. Maximum 15 words.\n"
        "Focus on ONE concept per question.\n\n"
        f"{example_text}\n"
        "Keep questions this short and focused."
    )

    if not history:
        prompt_text = (
            f"{system_instruction}\n\n"
            f"Role: {role} | Difficulty: {difficulty}\n\n"
            "Generate a SHORT first question (max 15 words). "
            "Ask about a fundamental concept for this role. "
            "Question only, no explanations:"
        )
        response = llm.invoke(prompt_text)
        question = response.content.strip()
        
        # Post-process to ensure question is short
        question = clean_question(question)
        return question
    
    # Adaptive generation based on history
    # Build context from previous Q&A
    context = "\n".join([
        f"Q{i+1}: {q['question']}\nA{i+1}: {q.get('answer', 'No answer')}\nScore: {q.get('score', 'N/A')}/10"
        for i, q in enumerate(history) if q.get("answer")
    ])
    
    prompt_text = (
        f"{system_instruction}\n\n"
        f"Previous Q&A:\n{context}\n\n"
        f"Role: {role} | Difficulty: {difficulty}\n\n"
        "Generate NEXT SHORT question (max 15 words):\n"
        "- High scores (7+): Harder concepts\n"
        "- Low scores (4-): Basic concepts\n"
        "- New topic, avoid repetition\n"
        "Question only:"
    )
    
    response = llm.invoke(prompt_text)
    question = response.content.strip()
    
    # Post-process to ensure question is short
    question = clean_question(question)
    return question

def clean_question(question: str) -> str:
    """Clean and shorten the question if needed"""
    # Remove common prefixes
    prefixes_to_remove = [
        "Here's a question:",
        "Question:",
        "Here is a",
        "Let me ask",
        "I'd like to ask",
        "Can you tell me",
        "Could you explain"
    ]
    
    for prefix in prefixes_to_remove:
        if question.lower().startswith(prefix.lower()):
            question = question[len(prefix):].strip()
    
    # Remove quotes if the entire question is wrapped in them
    if (question.startswith('"') and question.endswith('"')) or \
       (question.startswith("'") and question.endswith("'")):
        question = question[1:-1].strip()
    
    # Remove any markdown formatting that might have slipped through
    import re
    # Remove code blocks and inline code
    question = re.sub(r'```[\s\S]*?```', '', question)
    question = re.sub(r'`([^`]+)`', r'\1', question)
    # Remove markdown bold/italic
    question = re.sub(r'\*\*([^*]+)\*\*', r'\1', question)
    question = re.sub(r'\*([^*]+)\*', r'\1', question)
    # Remove markdown headers
    question = re.sub(r'^#{1,6}\s+', '', question)
    # Clean up extra whitespace
    question = re.sub(r'\s+', ' ', question).strip()
    
    # Ensure it ends with a question mark
    if not question.endswith('?'):
        question += '?'
    
    # If still too long (>20 words), try to shorten
    words = question.split()
    if len(words) > 20:
        # Take first sentence if multiple sentences
        sentences = question.split('.')
        if len(sentences) > 1:
            question = sentences[0].strip()
            if not question.endswith('?'):
                question += '?'
    
    return question
    last_a = history[-1]["answer"]
    
    prompt = ChatPromptTemplate.from_template(
        f"""{system_instruction}
        
        Previous Question: {{last_q}}
        Candidate Answer: {{last_a}}
        
        Based on this, generate the NEXT question.
        If the answer was weak, ask a simpler follow-up or fundamental question.
        If the answer was strong, ask a deeper, more complex question.
        Current Difficulty Target: {{difficulty}}
        
        Return ONLY the question text."""
    )
    chain = prompt | llm
    response = chain.invoke({
        "role": role, 
        "last_q": last_q, 
        "last_a": last_a,
        "difficulty": difficulty
    })
    
    # Save to Vector DB
    from app.db.vector import vector_store
    vector_store.add_question(response.content, role, difficulty)
    
    return response.content
