#!/usr/bin/env python3
"""
Simple test to check backend components without full startup
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

print("Environment variables loaded:")
print(f"SUPABASE_URL: {os.getenv('SUPABASE_URL')}")
print(f"SUPABASE_KEY: {os.getenv('SUPABASE_KEY')[:20]}..." if os.getenv('SUPABASE_KEY') else "SUPABASE_KEY: None")
print(f"GOOGLE_API_KEY: {os.getenv('GOOGLE_API_KEY')[:20]}..." if os.getenv('GOOGLE_API_KEY') else "GOOGLE_API_KEY: None")

# Test basic imports
try:
    from app.api.realtime_voice import RealtimeInterviewSession
    print("✅ RealtimeInterviewSession import successful")
except Exception as e:
    print(f"❌ RealtimeInterviewSession import failed: {e}")

# Test question generation without database
try:
    from app.api.realtime_voice import RealtimeInterviewSession
    
    # Create a mock session
    class MockWebSocket:
        async def send_text(self, data):
            print(f"Mock WebSocket send: {data}")
        async def send_bytes(self, data):
            print(f"Mock WebSocket send bytes: {len(data)} bytes")
    
    session = RealtimeInterviewSession("test-session", MockWebSocket())
    
    # Test question generation
    import asyncio
    async def test_question_gen():
        question = await session.generate_next_question("")
        print(f"✅ Question generation successful: {question[:50]}...")
        return question
    
    result = asyncio.run(test_question_gen())
    
except Exception as e:
    print(f"❌ Question generation test failed: {e}")
    import traceback
    traceback.print_exc()