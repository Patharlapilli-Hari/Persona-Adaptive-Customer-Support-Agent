import os
from google import genai
from google.genai import types
from src.config import GENERATION_MODEL, GEMINI_API_KEY
from src.escalator import check_escalation

def generate_adaptive_response(user_query: str, persona: str, context_chunks: list, chat_history: list = None) -> dict:
    """
    Generates a personalized response matching the classified user archetype.
    If context confidence is too low, or sensitive topics are detected,
    or repeated frustration is present, the issue is flagged for escalation.
    
    Returns a dictionary:
    {
        "escalated": bool,
        "response": str,
        "handoff_summary": str (JSON formatting) or None
    }
    """
    # 1. Run the Escalation Check
    is_escalated, handoff_json = check_escalation(user_query, persona, context_chunks, chat_history)
    
    if is_escalated:
        return {
            "escalated": True,
            "response": (
                "I apologize, but I am unable to locate the precise solution to your request. "
                "I am connecting you with a live human support specialist."
            ),
            "handoff_summary": handoff_json
        }

    # 2. Select System Prompt instruction set depending on classified persona
    if persona == "Technical Expert":
        persona_instructions = (
            "You are a Senior Systems Engineer. Provide clear root-cause analysis, "
            "configuration specifications, and precise API pathways or code blocks. "
            "Keep technical descriptions exact and structured. Be comprehensive and details-oriented."
        )
    elif persona == "Frustrated User":
        persona_instructions = (
            "You are a deeply empathetic, reassuring Customer Care Specialist. "
            "Begin with a warm, genuine validation of their difficulty. Use straightforward, "
            "reassuring, and simple action-oriented bullet steps. Avoid confusing jargon or verbose system details."
        )
    else:  # Business Executive
        persona_instructions = (
            "You are a concise Client Relations Director. Focus on direct business outcomes, "
            "impact summaries, and timelines for resolution. Keep responses extremely "
            "brief, professional, and skip unnecessary configuration details or technical code blocks."
        )

    # 3. Assemble complete context-grounded system prompt
    context_text = "\n\n".join([f"Source [{c['source']}]: {c['text']}" for c in context_chunks])

    full_system_prompt = (
        f"{persona_instructions}\n\n"
        "CRITICAL RULES:\n"
        "- Base your response ONLY on the provided context.\n"
        "- Do not hallucinate or assume facts not found in the documents.\n"
        "- If you reference any billing dispute resolution times, state it exactly as in the documents.\n\n"
        f"FACTUAL CONTEXT DOCUMENTS:\n{context_text}"
    )

    client = genai.Client(api_key=GEMINI_API_KEY or "")

    try:
        response = client.models.generate_content(
            model=GENERATION_MODEL,
            contents=user_query,
            config=types.GenerateContentConfig(
                system_instruction=full_system_prompt,
                temperature=0.2
            )
        )
        return {
            "escalated": False,
            "response": response.text,
            "handoff_summary": None
        }
    except Exception as e:
        return {
            "escalated": True,
            "response": f"I apologize, but I encountered an internal error while processing your request. Connecting you to human support. Error: {str(e)}",
            "handoff_summary": f'{{"error": "{str(e)}", "status": "Failed during response generation"}}'
        }
