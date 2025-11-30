import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
print(f"Key found: {bool(api_key)}")

try:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('models/gemini-1.5-flash-latest')
    response = model.generate_content("Hello, say 'Gemini is working'!")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
