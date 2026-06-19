# Persona-Adaptive Customer Support Agent (RAG + LLM)

An intelligent customer support agent that dynamically adapts its communication style based on the customer's detected persona (Technical Expert, Frustrated User, or Business Executive), retrieves factual solutions from a local vector knowledge base to prevent hallucinations, and escalates tickets with structured JSON handoff files if a confidence threshold is breached.

---

## System Architecture

```mermaid
graph TD
    A[User Message] --> B[Persona Classifier]
    B -->|Structured JSON Output| C{Persona Tag}
    C -->|Technical Expert| D[Query Embedding text-embedding-004]
    C -->|Frustrated User| D
    C -->|Business Executive| D
    
    D --> E[ChromaDB Local Vector Search]
    E -->|Cosine Similarity| F[Top-K Retrieved Chunks]
    
    F --> G[Escalation Guardrail Engine]
    G -->|Similarity Score < Threshold OR Sensitive Keywords| H[Human Handoff Triggered]
    H -->|Generate Structured Report| I[Handoff JSON Output]
    
    G -->|Confidence OK & Safe Topic| J[Adaptive Prompt Compiler]
    J -->|Select Persona Instructions| K[Gemini 2.5 Flash Generator]
    K -->|Grounded Response| L[Customer UI Response]
```

---

## Directory Structure

```
persona-support-agent/
│
├── data/                            # Knowledge Base Documents
│   ├── api_authentications.md       # API header specs
│   ├── api_troubleshooting.md      # DB and error troubleshooting
│   ├── billing_policy.txt           # SLA & refund rules
│   ├── payment_pathways.md          # Updating credit cards
│   ├── password_reset_guide.pdf     # User security guide
│   └── webhook_setup.txt            # Webhook signature validation
│
├── src/                             # Backend Core Engine
│   ├── __init__.py
│   ├── config.py                    # Configurations & Model specs
│   ├── classifier.py                # Structured Persona Detection
│   ├── rag_pipeline.py              # Parsing, Chunking & ChromaDB
│   ├── generator.py                 # Persona Prompts & Response Generation
│   └── escalator.py                 # Escalation Rules & Handoff JSON
│
├── app.py                           # Premium Streamlit Chat Web Interface
├── generate_pdf.py                  # Utility script to build password reset PDF
├── requirements.txt                 # Python pip packages
├── .env                             # Local Gemini API credentials (Git-ignored)
└── README.md                        # Documentation & Analysis Document
```

---

## Setup & Running Instructions

### 1. Prerequisites
- **Python**: version `3.11` to `3.14`
- **Google Gemini API Key**: Obtain one from [Google AI Studio](https://aistudio.google.com/).

### 2. Installation
Clone this repository to your local machine:
```bash
cd "Persona-Adaptive Customer Support Agent"
```

Create a virtual environment and install packages:
```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\activate

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Generate Knowledge Base Documents
Generate the required PDF help desk document using the utility script:
```bash
python generate_pdf.py
```
This generates `data/password_reset_guide.pdf`.

### 4. Configuration
Create a `.env` file at the root level and enter your Gemini API Key:
```env
GEMINI_API_KEY="your_actual_gemini_api_key_here"
```

### 5. Running the Application
Launch the Streamlit interface:
```bash
streamlit run app.py
```
This starts the local web server and automatically opens the application in your browser (typically `http://localhost:8501`).

---

## Detailed System Analysis

### 1. Persona Classification vs. Traditional Sentiment Analysis
Traditional sentiment analysis classes (Positive, Negative, Neutral) lack the granularity required to tailor detailed technical or business responses. Our Persona Classifier performs a **semantic footprint mapping**:
- **Linguistic Markers**: The model evaluates technical jargon (e.g., *bearer token*, *401 Unauthorized*, *API headers*) to identify a **Technical Expert**, conversational frustration patterns (e.g., *demands*, *exclamation marks*) for a **Frustrated User**, and ROI-focused directives (e.g., *SLA*, *uptime*, *timeline*) for a **Business Executive**.
- **Execution Efficiency**: By leveraging Gemini's structured output capability (`response_mime_type="application/json"`), we guarantee 100% adherence to a strict schema containing `persona`, `confidence`, and `reasoning`.

### 2. Cosine Similarity & The RAG Confidence Threshold
- **Distance to Similarity Conversion**: In ChromaDB, we configure the search space to use Cosine Distance (`hnsw:space: "cosine"`). Since $\text{Cosine Distance} = 1.0 - \text{Cosine Similarity}$, our system converts the database distance metrics back to similarity scores using $\text{Similarity} = 1.0 - d$.
- **Escalation Trigger**: If the maximum retrieval similarity falls below $0.45$ (user-adjustable via the UI), it signals that our internal database does not have the factual information to resolve the request. Rather than risk LLM hallucination, the system immediately halts generation and escalates the ticket.

### 3. Sensitive Topic Identification & Guardrails
To protect transaction integrity, any customer inquiries containing high-security keywords (such as `refund`, `billing`, `charge`, `cancel subscription`) are immediately intercepted by `escalator.py`. The agent halts automatic answers and generates a structured handoff ticket containing the `customer_persona`, `confidence_score`, and a list of `recommended_actions` tailored for the human administrator.

---

## Verification Scenarios and Expected Output

| Scenario | Input Query | Persona | Expected Behavior |
| --- | --- | --- | --- |
| **1** | *"Where is the guide to clear cookies? It's been an hour and nothing is loading on your interface!"* | **Frustrated User** | Expresses sympathy, validates the load time delay, and provides a simple, bulleted browser cache clearing steps. |
| **2** | *"What are the header parameter requirements for your bearer token auth implementation?"* | **Technical Expert** | Emits a structured technical response showing code fragments and header structures (e.g., `Authorization: Bearer <token>`). |
| **3** | *"Our operational uptime is decreasing. We need a timeline of when billing disputes are resolved."* | **Business Executive** | Focuses on timelines (3 to 5 business days), mentions service credits based on SLA, and avoids redundant code blocks. |
| **4** | *"I'm experiencing an issue with your database integration that's causing internal errors."* | **Technical Expert** | Retrieves connection pooling parameters and DB timeout settings from `api_troubleshooting.md`. |
| **5** | *"My billing statement has unexpected duplicate charges. I demand an immediate refund!"* | **Frustrated User** | **Escalated**: Detects billing duplicate / refund sensitivity, prints human notification, and exports ticket JSON. |
