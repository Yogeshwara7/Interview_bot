from app.core.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from langchain_core.output_parsers import PydanticOutputParser

llm = get_llm()

class EvaluationResult(BaseModel):
    score: int = Field(description="Score from 0 to 10")
    strengths: str = Field(description="Key strengths shown in the answer")
    weaknesses: str = Field(description="Weaknesses or missing points")
    feedback: str = Field(description="Constructive feedback for the candidate")

parser = PydanticOutputParser(pydantic_object=EvaluationResult)

def evaluate_answer(role: str, question: str, answer: str):
    prompt_text = f"""You are an expert technical interviewer for a {role} position.
        
Question: {question}
Candidate Answer: {answer}

Evaluate the answer strictly and provide your response in this exact JSON format:
{{
    "score": <number from 0 to 10>,
    "strengths": "<key strengths shown in the answer>",
    "weaknesses": "<weaknesses or missing points>",
    "feedback": "<constructive feedback for the candidate>"
}}

Be thorough but concise in your evaluation."""
    
    try:
        response = llm.invoke(prompt_text)
        
        # Try to parse JSON response
        import json
        try:
            # Extract JSON from response
            content = response.content.strip()
            if content.startswith('```json'):
                content = content[7:-3]
            elif content.startswith('```'):
                content = content[3:-3]
            
            result_dict = json.loads(content)
            
            return EvaluationResult(
                score=int(result_dict.get("score", 5)),
                strengths=result_dict.get("strengths", "Answer provided"),
                weaknesses=result_dict.get("weaknesses", "Could be more detailed"),
                feedback=result_dict.get("feedback", "Please provide more comprehensive responses")
            )
        except json.JSONDecodeError:
            # Fallback parsing
            content = response.content
            score = 5
            if "score" in content.lower():
                import re
                score_match = re.search(r'score["\s:]*(\d+)', content.lower())
                if score_match:
                    score = min(10, max(0, int(score_match.group(1))))
            
            return EvaluationResult(
                score=score,
                strengths="Answer provided",
                weaknesses="Could be more comprehensive",
                feedback=content[:200] + "..." if len(content) > 200 else content
            )
            
    except Exception as e:
        print(f"Evaluation error: {e}")
        # Fallback evaluation
        return EvaluationResult(
            score=5,
            strengths="Answer provided",
            weaknesses="Unable to evaluate properly",
            feedback="Please provide more detailed responses"
        )
        result = chain.invoke({
            "role": role,
            "question": question,
            "answer": answer,
            "format_instructions": parser.get_format_instructions()
        })
        return result.dict()
    except Exception as e:
        # Fallback in case of parsing error
        print(f"Evaluation error: {e}")
        return {
            "score": 0,
            "strengths": "Error parsing evaluation",
            "weaknesses": "Error parsing evaluation",
            "feedback": "Please try again."
        }
