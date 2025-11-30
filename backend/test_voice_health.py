#!/usr/bin/env python3
"""
Test script to verify voice health endpoint works correctly.
"""

import requests
import json

def test_voice_health():
    """Test the voice health endpoint."""
    try:
        response = requests.get("http://localhost:8000/api/voice/health")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Voice Health Check Results:")
            print(f"   STT Available: {data.get('stt_available', False)}")
            print(f"   TTS Available: {data.get('tts_available', False)}")
            print(f"   Overall Status: {data.get('overall_status', 'unknown')}")
            print(f"   Message: {data.get('message', 'No message')}")
            
            if data.get('overall_status') == 'healthy':
                print("\n🎉 Voice system is healthy! No 'system down' notice should appear.")
                return True
            else:
                print("\n⚠️ Voice system has issues. 'System down' notice should appear.")
                return False
        else:
            print(f"❌ Health check failed with status {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend. Make sure the server is running.")
        return False
    except Exception as e:
        print(f"❌ Error during health check: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Testing Voice Health Endpoint...")
    print()
    
    success = test_voice_health()
    
    print()
    if success:
        print("✅ Test passed! Voice system should work without mode switching.")
    else:
        print("⚠️ Voice system issues detected. System down notice should appear.")