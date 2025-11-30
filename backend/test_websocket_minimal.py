"""Minimal WebSocket test to verify handler is being called"""
import asyncio
import websockets
import json

async def test_websocket():
    uri = "ws://localhost:8000/api/realtime/voice-interview/test123"
    print(f"Connecting to {uri}...")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected!")
            
            # Wait for question
            message = await websocket.recv()
            print(f"📨 Received: {message[:100]}...")
            
            # Send a test audio chunk (dummy bytes)
            test_chunk = b'\x00' * 100
            await websocket.send(test_chunk)
            print("📤 Sent test audio chunk")
            
            # Wait a bit
            await asyncio.sleep(2)
            print("✅ Test complete")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_websocket())

