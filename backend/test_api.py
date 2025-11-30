#!/usr/bin/env python3
"""
Simple test script to verify API functionality
"""
import asyncio
from app.db.store import interview_store as store
from app.services.question_gen import generate_question
from app.services.evaluator import evaluate_answer

async def test_basic_functionality():
    print("🧪 Testing Interview Agent Components...")
    
    # Test 1: Database connection
    print("\n1. Testing database connection...")
    try:
        jobs = store.get_all_jobs()
        print(f"✅ Database connected. Found {len(jobs)} existing jobs.")
    except Exception as e:
        print(f"❌ Database error: {e}")
        return
    
    # Test 2: Question generation
    print("\n2. Testing question generation...")
    try:
        question = generate_question("React Developer", difficulty="medium", job_description="Frontend developer with React experience")
        print(f"✅ Question generated: {question[:100]}...")
    except Exception as e:
        print(f"❌ Question generation error: {e}")
        return
    
    # Test 3: Answer evaluation
    print("\n3. Testing answer evaluation...")
    try:
        evaluation = evaluate_answer(
            "React Developer", 
            "What is the difference between useState and useEffect?",
            "useState is for state management and useEffect is for side effects like API calls"
        )
        print(f"✅ Evaluation completed. Score: {evaluation.score}/10")
        print(f"   Feedback: {evaluation.feedback[:100]}...")
    except Exception as e:
        print(f"❌ Evaluation error: {e}")
        return
    
    # Test 4: Create a test job
    print("\n4. Testing job creation...")
    try:
        job = store.create_job("Test React Developer", "React, JavaScript, HTML, CSS experience required")
        print(f"✅ Job created with access code: {job['access_code']}")
        
        # Clean up - you might want to delete this test job
        print(f"   Job ID: {job['id']} (you can delete this manually if needed)")
    except Exception as e:
        print(f"❌ Job creation error: {e}")
        return
    
    print("\n🎉 All tests passed! The interview agent is ready to use.")
    print("\nNext steps:")
    print("1. Start the backend: python -m uvicorn app.main:app --reload --port 8000")
    print("2. Start the frontend: cd ../frontend && npm run dev")
    print("3. Open http://localhost:5173 in your browser")

if __name__ == "__main__":
    asyncio.run(test_basic_functionality())