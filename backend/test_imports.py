#!/usr/bin/env python3
"""
Test script to check if all imports work correctly.
"""

def test_imports():
    try:
        print("Testing basic imports...")
        from app.main import app
        print("✅ Main app imported successfully")
        
        print("Testing API imports...")
        from app.api.routes import router
        print("✅ Routes imported successfully")
        
        from app.api.voice import router as voice_router
        print("✅ Voice API imported successfully")
        
        from app.api.voice_analytics import router as analytics_router
        print("✅ Voice analytics API imported successfully")
        
        print("Testing service imports...")
        from app.services.speech_to_text import stt_service
        print("✅ STT service imported successfully")
        
        from app.services.text_to_speech import tts_service
        print("✅ TTS service imported successfully")
        
        from app.services.voice_interview_manager import VoiceInterviewManager
        print("✅ Voice interview manager imported successfully")
        
        from app.services.voice_analytics import voice_analytics_service
        print("✅ Voice analytics service imported successfully")
        
        print("Testing model imports...")
        from app.models.voice_models import VoiceInteractionLog
        print("✅ Voice models imported successfully")
        
        from app.db.store import interview_store
        print("✅ Store imported successfully")
        
        print("\n🎉 All imports successful! Backend should start correctly.")
        return True
        
    except Exception as e:
        print(f"❌ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_imports()