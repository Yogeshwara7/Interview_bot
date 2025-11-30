#!/usr/bin/env python3
"""
Simple test to verify Google Cloud Speech-to-Text setup
"""
import os
from dotenv import load_dotenv

# Load environment variables first
load_dotenv()

print("Environment variables:")
print(f"GOOGLE_APPLICATION_CREDENTIALS: {os.getenv('GOOGLE_APPLICATION_CREDENTIALS')}")
print(f"GOOGLE_CLOUD_PROJECT_ID: {os.getenv('GOOGLE_CLOUD_PROJECT_ID')}")

# Check if credentials file exists
creds_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
if creds_path:
    abs_path = os.path.abspath(creds_path)
    print(f"Credentials file absolute path: {abs_path}")
    print(f"Credentials file exists: {os.path.exists(abs_path)}")
else:
    print("No credentials path set")

# Try to initialize Google Cloud Speech client directly
try:
    from google.cloud import speech
    print("Google Cloud Speech library imported successfully")
    
    # Try to create client
    client = speech.SpeechClient()
    print("✅ Google Cloud Speech client created successfully!")
    
    # Test basic functionality
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=16000,
        language_code="en-US",
    )
    print("✅ Speech config created successfully!")
    
except Exception as e:
    print(f"❌ Failed to create Google Cloud Speech client: {e}")
    print("This is likely a credentials issue.")
    
    # Try to diagnose the issue
    try:
        import google.auth
        credentials, project = google.auth.default()
        print(f"Default credentials found for project: {project}")
    except Exception as auth_error:
        print(f"❌ Authentication error: {auth_error}")