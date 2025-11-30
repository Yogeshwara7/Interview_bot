#!/usr/bin/env python3
"""
Test WebSocket voice interview endpoint
"""
import asyncio
import websockets
import json
import sys
import os
import requests

# Load environment variables first
from dotenv import load_dotenv
load_dotenv()

async def create_test_session():
    """Create a test session first"""
    print("📝 Creating test session...")
    
    try:
        # First create a test job with access code
        print("Creating test job...")
        job_response = requests.post("http://localhost:8000/api/admin/jobs", json={
            "title": "Test Developer",
            "description": "Test job for WebSocket testing",
            "role": "Software Developer"
        })
        
        if job_response.status_code != 200:
            print(f"❌ Failed to create job: {job_response.status_code} - {job_response.text}")
            return None
        
        job_data = job_response.json()
        access_code = job_data["job"]["access_code"]
        print(f"✅ Created job with access code: {access_code}")
        
        # Now create session using the access code
        response = requests.post("http://localhost:8000/api/candidate/start", json={
            "access_code": access_code,
            "name": "Test User",
            "email": "test@example.com"
        })
        
        if response.status_code == 200:
            data = response.json()
            session_id = data.get("session_id")
            print(f"✅ Created session: {session_id}")
            return session_id
        else:
            print(f"❌ Failed to create session: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error creating session: {e}")
        return None

async def test_simple_websocket():
    """Test simple WebSocket endpoint first"""
    print("🔍 Testing Simple WebSocket Connection...")
    
    try:
        ws_url = "ws://localhost:8000/api/test-ws"
        print(f"Connecting to: {ws_url}")
        
        async with websockets.connect(ws_url) as websocket:
            print("✅ Simple WebSocket connected successfully!")
            
            message = await websocket.recv()
            print(f"📝 Received: {message}")
            
            return True
            
    except Exception as e:
        print(f"❌ Simple WebSocket test failed: {e}")
        return False

async def test_websocket_connection():
    """Test WebSocket connection to voice interview endpoint"""
    print("🔍 Testing WebSocket Voice Interview Connection...")
    
    # First test simple WebSocket
    if not await test_simple_websocket():
        return False
    
    # Then create a valid session
    session_id = await create_test_session()
    if not session_id:
        print("❌ Cannot test WebSocket without valid session")
        return False
    
    try:
        ws_url = f"ws://localhost:8000/api/voice-interview/{session_id}"
        
        print(f"Connecting to: {ws_url}")
        
        async with websockets.connect(ws_url) as websocket:
            print("✅ WebSocket connected successfully!")
            
            # Wait for initial message (should be the first question)
            try:
                message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                
                if isinstance(message, str):
                    # JSON message
                    data = json.loads(message)
                    print(f"📝 Received JSON message: {data}")
                elif isinstance(message, bytes):
                    # Binary audio data
                    print(f"🎵 Received audio data: {len(message)} bytes")
                
                print("✅ WebSocket communication working!")
                
            except asyncio.TimeoutError:
                print("⏰ Timeout waiting for initial message")
                
    except ConnectionRefusedError:
        print("❌ Connection refused - make sure backend server is running on port 8000")
        return False
    except Exception as e:
        print(f"❌ WebSocket test failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_websocket_connection())
    sys.exit(0 if success else 1)