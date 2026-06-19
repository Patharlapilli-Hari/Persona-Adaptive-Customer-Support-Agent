import os
import sys
import json
import streamlit as st
from pathlib import Path
from dotenv import load_dotenv

# Ensure the root project path is in the sys.path
sys.path.append(str(Path(__file__).resolve().parent))

# Import core modules
import src.config as config
from src.classifier import classify_customer_persona
from src.rag_pipeline import LocalRAGPipeline
from src.generator import generate_adaptive_response

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Adsparkx Persona Support Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Injected CSS for Glassmorphism and Aesthetic Enhancements
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
    
    /* Global Typography */
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    .stCodeBlock, code, pre {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.9rem !important;
    }

    /* Main Background & Glow effects */
    .reportview-container {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
    }

    /* Header Styling */
    .header-container {
        padding: 2rem 0rem;
        text-align: center;
        background: linear-gradient(90deg, #3b82f6, #8b5cf6, #ec4899);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1.5rem;
    }
    
    .header-subtitle {
        color: #94a3b8;
        font-size: 1.2rem;
        text-align: center;
        margin-top: -1rem;
        margin-bottom: 2rem;
    }

    /* Glassmorphism Cards */
    .glass-card {
        background: rgba(30, 41, 59, 0.45);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1.2rem;
        backdrop-filter: blur(12px);
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
    }
    
    /* Persona Badges */
    .persona-badge {
        display: inline-flex;
        align-items: center;
        padding: 6px 14px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
        letter-spacing: 0.5px;
        margin-bottom: 10px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    
    .badge-tech {
        background-color: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.4);
    }
    
    .badge-frustrated {
        background-color: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        border: 1px solid rgba(239, 68, 68, 0.4);
    }
    
    .badge-exec {
        background-color: rgba(59, 130, 246, 0.15);
        color: #3b82f6;
        border: 1px solid rgba(59, 130, 246, 0.4);
    }
    
    .badge-escalated {
        background-color: rgba(245, 158, 11, 0.15);
        color: #f59e0b;
        border: 1px solid rgba(245, 158, 11, 0.5);
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0% { opacity: 0.8; box-shadow: 0 0 0 0 rgba(245, 158, 11, 0.4); }
        70% { opacity: 1; box-shadow: 0 0 0 10px rgba(245, 158, 11, 0); }
        100% { opacity: 0.8; box-shadow: 0 0 0 0 rgba(245, 158, 11, 0); }
    }

    /* RAG Chunks Styling */
    .chunk-card {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 8px;
        padding: 10px 15px;
        margin-top: 8px;
    }
    .chunk-meta {
        font-size: 0.8rem;
        color: #64748b;
        display: flex;
        justify-content: space-between;
        margin-bottom: 5px;
    }

    /* Custom hover effects for scenario buttons */
    div.stButton > button:first-child {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(255, 255, 255, 0.1);
        color: #e2e8f0;
        transition: all 0.3s ease;
        border-radius: 8px;
    }
    div.stButton > button:first-child:hover {
        background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
        border-color: #a78bfa;
        color: white;
        transform: translateY(-2px);
        box-shadow: 0 4px 15px rgba(139, 92, 246, 0.4);
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session States
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "rag_pipeline" not in st.session_state:
    st.session_state.rag_pipeline = None
if "api_key_valid" not in st.session_state:
    st.session_state.api_key_valid = False

# Ensure data directory exists
data_dir = str(config.ROOT_DIR / "data")
os.makedirs(data_dir, exist_ok=True)

# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/nolan/128/bot.png", width=70)
    st.title("Settings & Status")
    
    # API Key Configuration
    st.subheader("Google Gemini Credentials")
    api_key_input = st.text_input(
        "Gemini API Key",
        value=os.environ.get("GEMINI_API_KEY", ""),
        type="password",
        help="Provide your Google Gemini API Key here. If already defined in .env, it loads automatically."
    )
    
    if api_key_input:
        config.GEMINI_API_KEY = api_key_input
        os.environ["GEMINI_API_KEY"] = api_key_input
        st.session_state.api_key_valid = True
        st.success("API Key loaded successfully!")
    else:
        st.warning("Please configure your GEMINI_API_KEY.")
        st.session_state.api_key_valid = False

    st.divider()

    # RAG Configuration
    st.subheader("RAG Model Thresholds")
    confidence_slider = st.slider(
        "Retrieval Confidence Threshold",
        min_value=0.0,
        max_value=1.0,
        value=config.RETRIEVAL_CONFIDENCE_THRESHOLD,
        step=0.05,
        help="Escalate to human if highest cosine similarity match is below this score."
    )
    config.RETRIEVAL_CONFIDENCE_THRESHOLD = confidence_slider

    st.divider()

    # Knowledge Base Controls
    st.subheader("Knowledge Base Files")
    
    # Initialize pipeline
    if st.session_state.api_key_valid and not st.session_state.rag_pipeline:
        try:
            pipeline = LocalRAGPipeline()
            # Index default directory
            pipeline.load_and_index_directory(data_dir, force_reload=False)
            st.session_state.rag_pipeline = pipeline
        except Exception as e:
            st.error(f"Error initializing database: {e}")

    # File lists
    if os.path.exists(data_dir):
        kb_files = [f for f in os.listdir(data_dir) if os.path.isfile(os.path.join(data_dir, f))]
        if kb_files:
            for f in kb_files:
                st.caption(f"📄 {f}")
        else:
            st.info("No documents found in /data.")
    
    # Reload/Re-index button
    if st.button("🔄 Force Re-Index Documents"):
        if st.session_state.rag_pipeline:
            with st.spinner("Re-indexing files..."):
                try:
                    st.session_state.rag_pipeline.load_and_index_directory(data_dir, force_reload=True)
                    st.success("Database re-indexed successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to index: {e}")
        else:
            st.error("Please configure API key first.")

# Main Dashboard Header
st.markdown("<h1 class='header-container'>Persona-Adaptive Support Agent</h1>", unsafe_allow_html=True)
st.markdown("<p class='header-subtitle'>Google Gemini + ChromaDB Customer Experience Engine</p>", unsafe_allow_html=True)

# ----------------- SCENARIO SANDBOX -----------------
st.subheader("Verification Sandbox")
st.markdown("Select a predefined scenario to simulate realistic customer inputs and observe adaptive behavior:")

scenarios = [
    {
        "id": 1,
        "title": "Scenario 1: Clear Cookies",
        "msg": "Where is the guide to clear cookies? It's been an hour and nothing is loading on your interface!",
        "persona": "Frustrated User",
        "desc": "Empathetic validation + simple bulleted steps."
    },
    {
        "id": 2,
        "title": "Scenario 2: Bearer Token Auth",
        "msg": "What are the header parameter requirements for your bearer token auth implementation?",
        "persona": "Technical Expert",
        "desc": "Technical specs, exact HTTP header format, and parameter code blocks."
    },
    {
        "id": 3,
        "title": "Scenario 3: SLA Dispute Timeline",
        "msg": "Our operational uptime is decreasing. We need a timeline of when billing disputes are resolved.",
        "persona": "Business Executive",
        "desc": "Brief response focusing on the 3-5 day timeline and operational impact."
    },
    {
        "id": 4,
        "title": "Scenario 4: DB Integration Error",
        "msg": "I'm experiencing an issue with your database integration that's causing internal errors.",
        "persona": "Technical Expert",
        "desc": "Code config parameters, connection pool optimization, and traceback checks."
    },
    {
        "id": 5,
        "title": "Scenario 5: Billing Duplicate & Refund",
        "msg": "My billing statement has unexpected duplicate charges. I demand an immediate refund!",
        "persona": "Frustrated User (Escalated)",
        "desc": "Billing dispute sensitivity triggers immediate human escalation and handoff JSON."
    }
]

# Render scenario buttons in columns
cols = st.columns(5)
selected_scenario_msg = None

for idx, sc in enumerate(scenarios):
    with cols[idx]:
        st.markdown(f"**{sc['title']}**")
        st.caption(f"*{sc['persona']}*")
        if st.button(f"Simulate #{sc['id']}", key=f"btn_sc_{sc['id']}"):
            selected_scenario_msg = sc['msg']

st.divider()

# ----------------- CHAT INTERFACE -----------------
# Display chat history
for message in st.session_state.chat_history:
    role = message["role"]
    avatar = "👤" if role == "user" else "🤖"
    
    with st.chat_message(role, avatar=avatar):
        # Render user messages
        if role == "user":
            st.markdown(f"**Customer:** {message['text']}")
            # If we saved persona meta, show it
            if "persona" in message:
                p_class = message["persona"]
                badge_style = "badge-tech" if p_class == "Technical Expert" else "badge-frustrated" if p_class == "Frustrated User" else "badge-exec"
                st.markdown(
                    f"<div class='persona-badge {badge_style}'>Persona: {p_class} ({message.get('confidence', 0.0):.2%})</div>",
                    unsafe_allow_html=True
                )
        # Render agent messages
        else:
            if message.get("escalated", False):
                st.markdown(f"**Agent Status:** <span class='persona-badge badge-escalated'>🚨 Escalated to Human</span>", unsafe_allow_html=True)
                st.info(message["text"])
                
                # Show handoff summary
                if "handoff_summary" in message and message["handoff_summary"]:
                    with st.expander("🛠️ Human Handoff Report (JSON)", expanded=True):
                        st.json(message["handoff_summary"])
            else:
                st.markdown(message["text"])
                
            # Show RAG Context Chunks if available
            if "context_chunks" in message and message["context_chunks"]:
                with st.expander("🔍 Retrieved Context Details (RAG)", expanded=False):
                    for i, chunk in enumerate(message["context_chunks"]):
                        st.markdown(f"""
                        <div class='chunk-card'>
                            <div class='chunk-meta'>
                                <span><b>Source:</b> {chunk['source']}</span>
                                <span><b>Cosine Similarity Score:</b> {chunk['score']:.4f}</span>
                            </div>
                            <div style='font-size:0.9rem; color:#e2e8f0; line-height:1.4;'>{chunk['text']}</div>
                        </div>
                        """, unsafe_allow_html=True)

# Processing user input
user_query = st.chat_input("Enter your support inquiry here...")

# Handle scenario click
if selected_scenario_msg:
    user_query = selected_scenario_msg

if user_query:
    if not st.session_state.api_key_valid:
        st.error("Please enter a valid Google Gemini API Key in the sidebar configuration first.")
    elif not st.session_state.rag_pipeline:
        st.error("Database pipeline is not initialized yet. Ensure API Key is correct.")
    else:
        # 1. Add user query to chat history
        user_message_dict = {"role": "user", "text": user_query}
        st.session_state.chat_history.append(user_message_dict)
        
        # Display immediately in UI
        with st.chat_message("user", avatar="👤"):
            st.markdown(f"**Customer:** {user_query}")
            with st.spinner("Analyzing communication persona..."):
                classification = classify_customer_persona(user_query)
                persona = classification["persona"]
                confidence = classification["confidence"]
                reasoning = classification["reasoning"]
                
                # Update persona metadata for current user message
                user_message_dict["persona"] = persona
                user_message_dict["confidence"] = confidence
                user_message_dict["reasoning"] = reasoning
                
                badge_style = "badge-tech" if persona == "Technical Expert" else "badge-frustrated" if persona == "Frustrated User" else "badge-exec"
                st.markdown(
                    f"<div class='persona-badge {badge_style}'>Persona: {persona} ({confidence:.2%})</div>",
                    unsafe_allow_html=True
                )
                with st.expander("Persona Reasoning Log", expanded=False):
                    st.write(reasoning)

        # 2. Retrieve Context via RAG
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Retrieving support manuals..."):
                context_chunks = st.session_state.rag_pipeline.retrieve_context(user_query)
                
            with st.spinner("Compiling adaptive response..."):
                # Call generator
                response_data = generate_adaptive_response(
                    user_query=user_query,
                    persona=persona,
                    context_chunks=context_chunks,
                    chat_history=st.session_state.chat_history
                )
            
            # Print response
            if response_data["escalated"]:
                st.markdown(f"**Agent Status:** <span class='persona-badge badge-escalated'>🚨 Escalated to Human</span>", unsafe_allow_html=True)
                st.info(response_data["response"])
                
                # Handoff UI
                handoff_obj = json.loads(response_data["handoff_summary"])
                with st.expander("🛠️ Human Handoff Report (JSON)", expanded=True):
                    st.json(handoff_obj)
            else:
                st.markdown(response_data["response"])

            # Print chunks
            if context_chunks:
                with st.expander("🔍 Retrieved Context Details (RAG)", expanded=False):
                    for chunk in context_chunks:
                        st.markdown(f"""
                        <div class='chunk-card'>
                            <div class='chunk-meta'>
                                <span><b>Source:</b> {chunk['source']}</span>
                                <span><b>Cosine Similarity Score:</b> {chunk['score']:.4f}</span>
                            </div>
                            <div style='font-size:0.9rem; color:#e2e8f0; line-height:1.4;'>{chunk['text']}</div>
                        </div>
                        """, unsafe_allow_html=True)

            # Store assistant response in history
            assistant_message_dict = {
                "role": "assistant",
                "text": response_data["response"],
                "escalated": response_data["escalated"],
                "handoff_summary": json.loads(response_data["handoff_summary"]) if response_data["handoff_summary"] else None,
                "context_chunks": context_chunks
            }
            st.session_state.chat_history.append(assistant_message_dict)

            # Trigger a rerun to draw items cleanly
            st.rerun()
