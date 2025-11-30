#!/usr/bin/env python3
"""
Test script to verify Google Cloud Speech and TTS setup.
"""

import asyncio
import os
from app.services.speech_to_text import stt_service
from app.services.text_to_speech import tts_service

async def test_google_cloud_setup():
    print("🔍 Testing Google Cloud Setup...")
    print()
    
    # Check environment variable
    creds_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    if creds_path:
        print(f"✅ GOOGLE_APPLICATION_CREDENTIALS: {creds_path}")
        if os.path.exists(creds_path):
            print(f"✅ Credentials file exists: {creds_path}")
        else:
            print(f"❌ Credentials file NOT found: {creds_path}")
    else:
        print("⚠️  GOOGLE_APPLICATION_CREDENTIALS not set")
    
    print()
    
    # Test TTS Service
    print("🎤 Testing Text-to-Speech...")
    try:
        tts_result = await tts_service.synthesize_speech("Hello, this is a test of the Google Cloud Text to Speech API.")
        if "mock" in tts_result.text_content.lower() or len(tts_result.audio_data) < 1000:
            print("⚠️  TTS using mock responses (Google Cloud not connected)")
        else:
            print("✅ TTS working with real Google Cloud API!")
        print(f"   Audio length: {len(tts_result.audio_data)} bytes")
        print(f"   Duration: {tts_result.duration:.2f}s")
    except Exception as e:
        print(f"❌ TTS Error: {e}")
    
    print()
    
    # Test STT Service
    print("🎧 Testing Speech-to-Text...")
    try:
        # Create some dummy audio data for testing
        dummy_audio = b"dummy_audio_data" * 100
        stt_result = await stt_service.transcribe_audio(dummy_audio)
        if "mock" in stt_result.transcript.lower():
            print("⚠️  STT using mock responses (Google Cloud not connected)")
        else:
            print("✅ STT working with real Google Cloud API!")
        print(f"   Transcript: {stt_result.transcript}")
        print(f"   Confidence: {stt_result.confidence}")
    except Exception as e:
        print(f"❌ STT Error: {e}")
    
    print()
    
    # Performance metrics
    print("📊 Service Status:")
    tts_metrics = tts_service.get_performance_metrics()
    print(f"   TTS Service Available: {tts_metrics['service_available']}")
    print(f"   Voice Options: {tts_metrics['voice_options_available']}")
    
    stt_languages = stt_service.get_supported_languages()
    print(f"   STT Languages: {len(stt_languages)}")
    
    print()
    
    if creds_path and os.path.exists(creds_path):
        print("🎉 Setup Complete! Your Google Cloud credentials are configured.")
        print("   Real voice synthesis and recognition should work now!")
    else:
        print("⚠️  Setup Incomplete: Add your Google Cloud credentials to enable real voice processing.")
        print("   The system will continue to work with mock responses for development.")

if __name__ == "__main__":
    asyncio.run(test_google_cloud_setup())