from app.core.gemini_client import GeminiClient
import os
from dotenv import load_dotenv

load_dotenv()



def get_llm():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found in environment variables")
    
    return GeminiClient(
        model_name="models/gemini-flash-latest",
        temperature=0.7,
        google_api_key=api_key
    )
