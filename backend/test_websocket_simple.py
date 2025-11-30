#!/usr/bin/env python3
"""
Simple WebSocket test to verify the endpoint is working
"""
import asyncio
import websockets
import json

async def test_websocket():
    uri = "ws://localhost:8000/api/realtime/voice-interview/test123"
    
    try:
        print(f"Connecting to: {uri}")
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected successfully!")
            
            # Send a test message
            test_message = {"command": "test"}
            await websocket.send(json.dumps(test_message))
            print("✅ Test message sent")
            
            # Wait a bit for any response
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                print(f"✅ Received response: {response}")
            except asyncio.TimeoutError:
                print("⚠️ No response received (timeout)")
            
    except Exception as e:
        print(f"❌ WebSocket connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_websocket())