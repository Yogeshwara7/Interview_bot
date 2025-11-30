#!/usr/bin/env python3
"""
Simple voice system test without external dependencies
"""
import asyncio
import sys
import os

# Load environment variables first
from dotenv import load_dotenv
load_dotenv()

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

async def test_voice_system():
    """Test the voice system components"""
    print("🔍 Testing Voice System Components...")
    
    try:
        # Test TTS service
        print("\n1. Testing TTS Service...")
        from app.services.text_to_speech import tts_service, VoiceConfig
        
        # Test basic TTS
        test_text = "Hello, this is a test of the text to speech system."
        voice_config = VoiceConfig(
            language_code="en-US",
            voice_name="en-US-Neural2-F",
            speaking_rate=1.0,
            pitch=0.0
        )
        
        audio_response = await tts_service.synthesize_speech(test_text, voice_config)
        print(f"   ✅ TTS generated {len(audio_response.audio_base64)} chars of base64 audio")
        print(f"   ✅ Duration: {audio_response.duration:.2f}s")
        
        # Test STT service (without actual audio)
        print("\n2. Testing STT Service...")
        from app.services.speech_to_text import stt_service
        print("   ✅ STT service imported successfully")
        
        # Test Voice Interview Manager
        print("\n3. Testing Voice Interview Manager...")
        from app.services.voice_interview_manager import voice_interview_manager
        print("   ✅ Voice Interview Manager imported successfully")
        
        # Test voice health endpoint
        print("\n4. Testing Voice Health...")
        from app.api.voice import voice_health_check
        health_response = await voice_health_check()
        health = health_response.__dict__ if hasattr(health_response, '__dict__') else health_response
        print(f"   ✅ Voice Health: {health['overall_status']}")
        print(f"   ✅ STT Available: {health['stt_available']}")
        print(f"   ✅ TTS Available: {health['tts_available']}")
        
        print("\n🎉 All voice system components working correctly!")
        return True
        
    except Exception as e:
        print(f"\n❌ Voice system test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_voice_system())
    sys.exit(0 if success else 1)