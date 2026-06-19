import json
from src.config import RETRIEVAL_CONFIDENCE_THRESHOLD

def generate_handoff_summary(user_query: str, persona: str, context_chunks: list, reason: str) -> str:
    """
    Compiles detailed, structured JSON handoff data for an escalating support ticket.
    """
    best_score = max([c["score"] for c in context_chunks]) if context_chunks else 0.0
    retrieved_sources = list(set([c["source"] for c in context_chunks])) if context_chunks else []
    
    # Formulate recommendations based on the issue
    recommendation = "Review system error codes, check API logs, and contact user directly."
    if "billing" in user_query.lower() or "refund" in user_query.lower() or "charge" in user_query.lower():
        recommendation = "Verify transaction IDs in Stripe/billing dashboard, review refund policy, and coordinate with finance manager."
    elif "password" in user_query.lower() or "reset" in user_query.lower():
        recommendation = "Verify customer identity, check email dispatch logs, and assist with manual reset."
    elif "api" in user_query.lower() or "key" in user_query.lower() or "token" in user_query.lower():
        recommendation = "Analyze server logs for recent 401/403/500 HTTP errors, verify credentials status, and review security whitelists."
        
    handoff_data = {
        "status": "Escalated",
        "escalation_reason": reason,
        "customer_persona": persona,
        "detected_issue": user_query[:150] + ("..." if len(user_query) > 150 else ""),
        "retrieved_sources": retrieved_sources,
        "confidence_score": round(best_score, 4),
        "recommended_action": recommendation,
        "agent_troubleshooting_attempted": (
            "Searched internal RAG index for relevant documentation. "
            f"Best match score: {round(best_score, 4)}."
        )
    }
    return json.dumps(handoff_data, indent=2)

def check_escalation(user_query: str, persona: str, context_chunks: list, chat_history: list = None) -> tuple[bool, str]:
    """
    Evaluates whether the support ticket should be escalated to a human agent.
    
    Triggers:
    1. Low Retrieval Confidence: Max similarity score < RETRIEVAL_CONFIDENCE_THRESHOLD
    2. Sensitive Topics: Keywords in query related to billing, refund, legal, cancellation, etc.
    3. Repeated Frustration: If user has been frustrated for the last 3 consecutive messages.
    
    Returns:
        tuple (is_escalated: bool, handoff_json: str or None)
    """
    # 1. Check Low Retrieval Confidence
    best_score = max([chunk["score"] for chunk in context_chunks]) if context_chunks else 0.0
    if len(context_chunks) == 0:
        reason = "No context chunks retrieved from knowledge base."
        return True, generate_handoff_summary(user_query, persona, context_chunks, reason)
        
    if best_score < RETRIEVAL_CONFIDENCE_THRESHOLD:
        reason = f"Retrieval confidence score ({best_score:.4f}) is below threshold ({RETRIEVAL_CONFIDENCE_THRESHOLD})."
        return True, generate_handoff_summary(user_query, persona, context_chunks, reason)

    # 2. Check Sensitive Topics
    sensitive_keywords = ["refund", "billing", "charge", "duplicate", "invoice", "payment", "legal", "lawyer", "sue", "cancel subscription", "deactivate account"]
    query_lower = user_query.lower()
    for kw in sensitive_keywords:
        if kw in query_lower:
            reason = f"Sensitive billing, legal, or account modification keyword detected: '{kw}'."
            return True, generate_handoff_summary(user_query, persona, context_chunks, reason)

    # 3. Check Repeated Frustration
    # chat_history format should be a list of dicts with keys 'role' and 'persona'
    # e.g., [{'role': 'user', 'persona': 'Frustrated User', 'text': '...'}]
    if chat_history and len(chat_history) >= 5: # 3 user queries and 2 assistant responses
        # Filter only user messages
        user_personas = [msg.get("persona") for msg in chat_history if msg.get("role") == "user"]
        
        # Check if the last 3 user messages were "Frustrated User"
        if len(user_personas) >= 3 and all(p == "Frustrated User" for p in user_personas[-3:]):
            reason = "Repeated user frustration detected over the last 3 messages."
            return True, generate_handoff_summary(user_query, persona, context_chunks, reason)

    # No escalation triggered
    return False, None
