#!/usr/bin/env python3
"""
Test the complete processing flow
"""
import asyncio
import json
from app.api.realtime_voice import RealtimeInterviewSession

class MockWebSocket:
    def __init__(self):
        self.messages = []
        self.audio_chunks = []
    
    async def send_text(self, data):
        message = json.loads(data)
        print(f"📤 WebSocket Text: {message['event']} - {message.get('text', '')[:50]}...")
        self.messages.append(message)
    
    async def send_bytes(self, data):
        print(f"📤 WebSocket Audio: {len(data)} bytes")
        self.audio_chunks.append(data)

async def test_complete_flow():
    print("🧪 Testing complete interview processing flow...")
    
    # Create mock session
    websocket = MockWebSocket()
    session = RealtimeInterviewSession("test-voice-session", websocket)
    
    try:
        # Test 1: Start interview
        print("\n1️⃣ Testing interview start...")
        await session.start_interview()
        
        # Test 2: Process an answer
        print("\n2️⃣ Testing answer processing...")
        await session.process_answer("Hello, I'm a software engineer with 5 years of experience in JavaScript and React.")
        
        # Test 3: Process another answer
        print("\n3️⃣ Testing second answer...")
        await session.process_answer("The difference between var, let, and const is that var is function-scoped while let and const are block-scoped.")
        
        print("\n✅ Processing flow test completed successfully!")
        print(f"📊 Total messages sent: {len(websocket.messages)}")
        print(f"🔊 Total audio chunks: {len(websocket.audio_chunks)}")
        
        # Show message types
        for i, msg in enumerate(websocket.messages):
            print(f"   {i+1}. {msg['event']}: {msg.get('text', 'N/A')[:30]}...")
            
    except Exception as e:
        print(f"❌ Processing flow test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_complete_flow())