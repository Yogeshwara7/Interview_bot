import google.generativeai as genai
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.runnables import Runnable
from langchain_core.prompt_values import PromptValue
import os

class GeminiClient(Runnable):
    def __init__(self, model_name="models/gemini-flash-latest", temperature=0.7, google_api_key=None):
        self.model_name = model_name
        self.temperature = temperature
        self.api_key = google_api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY not found")
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(self.model_name)

    def invoke(self, input_data, config=None):
        # Handle different input types
        if isinstance(input_data, dict):
            # Extract the prompt from template variables
            prompt_text = ""
            for key, value in input_data.items():
                if isinstance(value, str):
                    prompt_text += f"{key}: {value}\n"
            if not prompt_text:
                prompt_text = str(input_data)
        elif isinstance(input_data, PromptValue):
            prompt_text = input_data.to_string()
        elif isinstance(input_data, str):
            prompt_text = input_data
        elif isinstance(input_data, list):
            # Handle list of messages
            history = []
            prompt_text = ""
            
            for msg in input_data:
                if isinstance(msg, SystemMessage):
                    prompt_text = msg.content + "\n" + prompt_text
                elif isinstance(msg, HumanMessage):
                    history.append({"role": "user", "parts": [msg.content]})
                elif isinstance(msg, AIMessage):
                    history.append({"role": "model", "parts": [msg.content]})
            
            if history and history[-1]['role'] == 'user':
                prompt_text = history.pop()['parts'][0]
        else:
            prompt_text = str(input_data)
        
        try:
            # Generate content using Gemini
            response = self.model.generate_content(
                prompt_text,
                generation_config=genai.types.GenerationConfig(temperature=self.temperature)
            )
            
            return AIMessage(content=response.text)
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return AIMessage(content="I apologize, but I'm having trouble generating a response right now. Please try again.")

    async def ainvoke(self, input_data, config=None):
        # For async support, just call the sync version for now
        return self.invoke(input_data, config)

    @property
    def InputType(self):
        return dict

    @property
    def OutputType(self):
        return AIMessage
