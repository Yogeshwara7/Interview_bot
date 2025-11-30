import os
from typing import Optional

try:
    from pydantic_settings import BaseSettings
except ImportError:
    try:
        from pydantic import BaseSettings
    except ImportError:
        # Fallback for older versions
        class BaseSettings:
            def __init__(self, **kwargs):
                for key, value in kwargs.items():
                    setattr(self, key, value)

class Settings(BaseSettings):
    # Existing configuration
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_key: str = os.getenv("SUPABASE_KEY", "")
    chromadb_api_key: str = os.getenv("CHROMADB_API_KEY", "")
    chromadb_tenant: str = os.getenv("CHROMADB_TENANT", "")
    chromadb_database: str = os.getenv("CHROMADB_DATABASE", "")
    
    # Google Cloud Voice Services Configuration
    google_cloud_project_id: str = os.getenv("GOOGLE_CLOUD_PROJECT_ID", "")
    google_cloud_credentials_path: Optional[str] = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    
    # Speech-to-Text Configuration
    stt_language_code: str = os.getenv("STT_LANGUAGE_CODE", "en-US")
    stt_sample_rate: int = int(os.getenv("STT_SAMPLE_RATE", "16000"))
    stt_encoding: str = os.getenv("STT_ENCODING", "WEBM_OPUS")
    
    # Text-to-Speech Configuration
    tts_language_code: str = os.getenv("TTS_LANGUAGE_CODE", "en-US")
    tts_voice_name: str = os.getenv("TTS_VOICE_NAME", "en-US-Neural2-F")
    tts_speaking_rate: float = float(os.getenv("TTS_SPEAKING_RATE", "1.0"))
    tts_pitch: float = float(os.getenv("TTS_PITCH", "0.0"))
    tts_volume_gain_db: float = float(os.getenv("TTS_VOLUME_GAIN_DB", "0.0"))
    
    # Voice Processing Configuration
    voice_processing_timeout: int = int(os.getenv("VOICE_PROCESSING_TIMEOUT", "30"))
    max_audio_duration: int = int(os.getenv("MAX_AUDIO_DURATION", "300"))  # 5 minutes
    audio_temp_dir: str = os.getenv("AUDIO_TEMP_DIR", "/tmp/voice_interviews")
    
    class Config:
        env_file = ".env"

settings = Settings()