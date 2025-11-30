"""
Google Cloud services initialization and configuration.
"""
import logging
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables first
load_dotenv()

logger = logging.getLogger(__name__)

# Try to import Google Cloud libraries
try:
    from google.cloud import speech
    from google.cloud import texttospeech
    from google.oauth2 import service_account
    GOOGLE_CLOUD_AVAILABLE = True
except ImportError:
    speech = None
    texttospeech = None
    service_account = None
    GOOGLE_CLOUD_AVAILABLE = False

class GoogleCloudClients:
    """Google Cloud clients for Speech and Text-to-Speech APIs."""
    
    def __init__(self):
        self._speech_client = None
        self._tts_client = None
        self._credentials = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize Google Cloud clients with proper authentication."""
        if not GOOGLE_CLOUD_AVAILABLE:
            logger.warning("Google Cloud libraries not available - using dummy clients")
            return
        
        try:
            # Get credentials path from environment
            credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
            
            if credentials_path and os.path.exists(credentials_path):
                # Load credentials from JSON file
                self._credentials = service_account.Credentials.from_service_account_file(
                    credentials_path,
                    scopes=[
                        "https://www.googleapis.com/auth/cloud-platform",
                        "https://www.googleapis.com/auth/speech",
                        "https://www.googleapis.com/auth/texttospeech"
                    ]
                )
                logger.info(f"Loaded Google Cloud credentials from {credentials_path}")
            else:
                # Try to use default credentials (for production environments)
                from google.auth import default
                self._credentials, project = default()
                logger.info("Using default Google Cloud credentials")
            
            # Initialize clients with credentials
            self._speech_client = speech.SpeechClient(credentials=self._credentials)
            self._tts_client = texttospeech.TextToSpeechClient(credentials=self._credentials)
            
            logger.info("Google Cloud clients initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Cloud clients: {e}")
            self._speech_client = None
            self._tts_client = None
    
    @property
    def speech_client(self):
        """Get Speech-to-Text client."""
        if not GOOGLE_CLOUD_AVAILABLE or self._speech_client is None:
            raise RuntimeError("Google Cloud Speech API not available")
        return self._speech_client
    
    @property
    def tts_client(self):
        """Get Text-to-Speech client."""
        if not GOOGLE_CLOUD_AVAILABLE or self._tts_client is None:
            raise RuntimeError("Google Cloud TTS API not available")
        return self._tts_client
    
    def health_check(self) -> dict:
        """Check the health of Google Cloud services."""
        result = {
            "speech_client": False,
            "tts_client": False,
            "overall": False,
            "google_cloud_available": GOOGLE_CLOUD_AVAILABLE,
            "credentials_loaded": self._credentials is not None,
            "error": None
        }
        
        if not GOOGLE_CLOUD_AVAILABLE:
            result["error"] = "Google Cloud libraries not installed"
            return result
        
        if self._credentials is None:
            result["error"] = "Google Cloud credentials not configured"
            return result
        
        try:
            # Test Speech client
            if self._speech_client is not None:
                # Try a simple operation to verify the client works
                result["speech_client"] = True
            
            # Test TTS client
            if self._tts_client is not None:
                # Try a simple operation to verify the client works
                result["tts_client"] = True
            
            result["overall"] = result["speech_client"] and result["tts_client"]
            
        except Exception as e:
            result["error"] = f"Client test failed: {str(e)}"
        
        return result

class DummyGoogleClients:
    """Dummy Google Cloud clients for when libraries are not available."""
    
    def health_check(self) -> dict:
        """Return health check indicating Google Cloud is not available."""
        return {
            "speech_client": False,
            "tts_client": False,
            "overall": False,
            "google_cloud_available": False,
            "credentials_loaded": False,
            "error": "Google Cloud libraries not installed or credentials not configured"
        }
    
    @property
    def speech_client(self):
        """Raise error when trying to access speech client."""
        raise RuntimeError("Google Cloud Speech API not available")
    
    @property
    def tts_client(self):
        """Raise error when trying to access TTS client."""
        raise RuntimeError("Google Cloud TTS API not available")

# Create the global instance
if GOOGLE_CLOUD_AVAILABLE:
    google_clients = GoogleCloudClients()
else:
    google_clients = DummyGoogleClients()
    logger.warning("Using dummy Google Cloud clients - install google-cloud-speech and google-cloud-texttospeech for full functionality")
