from app.core.gemini_client import GeminiClient
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
print(f"Key found: {bool(api_key)}")

try:
    llm = GeminiClient(
        model_name="models/gemini-flash-latest",
        temperature=0.7,
        google_api_key=api_key
    )
    print("LLM initialized")
    response = llm.invoke("Hello, say 'Gemini is working'!")
    print(f"Response: {response.content}")
except Exception as e:
    print(f"Error: {e}")
