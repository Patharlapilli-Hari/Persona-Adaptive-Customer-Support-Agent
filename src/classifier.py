import os
import json
from google import genai
from google.genai import types
from src.config import CLASSIFICATION_MODEL, GEMINI_API_KEY

def classify_customer_persona(user_message: str) -> dict:
    """
    Analyzes the user's message and classifies it into one of the three target personas:
    - Technical Expert
    - Frustrated User
    - Business Executive
    
    Returns a dictionary containing:
    {
        "persona": "Technical Expert" | "Frustrated User" | "Business Executive",
        "confidence": float (0.0 to 1.0),
        "reasoning": str
    }
    """
    # Initialize the Gemini GenAI Client
    client = genai.Client(api_key=GEMINI_API_KEY or "")

    system_instruction = (
        "You are an advanced classification engine. Your task is to analyze the "
        "sentiment, vocabulary, and tone of an incoming support message and classify "
        "it into exactly one of three customer personas:\n"
        "1. 'Technical Expert': Uses jargon, asks about APIs/code/configs/databases/protocols.\n"
        "2. 'Frustrated User': Uses emotional language, exclamation marks, demands, or mentions urgency/inconvenience.\n"
        "3. 'Business Executive': Focuses on business impact, ROI, timelines, SLA, brevity, and operational goals.\n\n"
        "Provide your evaluation strictly in the requested JSON structure."
    )

    # Define structured schema output
    response_schema = {
        "type": "OBJECT",
        "properties": {
            "persona": {
                "type": "STRING",
                "enum": ["Technical Expert", "Frustrated User", "Business Executive"]
            },
            "confidence": {"type": "NUMBER"},
            "reasoning": {"type": "STRING"}
        },
        "required": ["persona", "confidence", "reasoning"]
    }

    try:
        response = client.models.generate_content(
            model=CLASSIFICATION_MODEL,
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=response_schema,
                temperature=0.1
            )
        )
        return json.loads(response.text)
    except Exception as e:
        # Fallback in case of API failure or other issues
        return {
            "persona": "Frustrated User",  # Empathetic default
            "confidence": 0.5,
            "reasoning": f"Fallback classification triggered due to error: {str(e)}"
        }

if __name__ == "__main__":
    # Test message
    test_msg = "Our production API key stopped working with a 401 Unauthorized block. Check our logs immediately."
    result = classify_customer_persona(test_msg)
    print(json.dumps(result, indent=2))
