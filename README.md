# 🤖 Enterprise Voice AI Agent

A production-grade, modular, architecture-first Voice AI Agent that seamlessly acts as your digital companion. 
This project bridges the gap between raw auditory input, intent extraction, and actual sandboxed execution using state-of-the-art LLMs. 

## ✨ Key Features
- **Modular Multi-Agent Architecture**: Discrete controllers for intent mapping, tool execution, and voice processing.
- **Robust LLM Routing**: Implemented via `core/llm.py`, gracefully handling transient network errors via `tenacity` exponential back-off and fallbacks down a cascading model tier (Gemini Pro -> Gemini Flash).
- **Strict JSON Intent Mapping**: The `intent_agent` utilizes structured prompting and error safety nets to parse commands strictly into JSON schemas (`create_file`, `write_code`, `chat`, `summarize_text`).
- **Sandboxed Execution**: Modifying file events are rigidly scoped to an `/output` directory to prevent directory traversal payloads. Overwrite attempts trigger explicit frontend confirmation bounds.
- **Streamlit Agent UI**: Complete overhaul allowing users to inspect the exact "Agent Thinking" parameters, model utilization metrics, and complete session history natively in a unified interface.

## 🏗️ Architecture

```text
Audio Source (Mic/WAV)
      │
      ▼
Whisper STT (Groq)  ──► Transcription String
      │
      ▼
Intent Agent (Gemini)──► Extracted Action List (JSON)  [Action, Target_File, Content]
      │
      ▼
Execution Agent      ──► Safe File System IO / Response Generation
      │
      ▼
   Global UI         ──► Step-by-Step logs and Output Visuals
```

## 🛠️ Setup Instructions

**1. Create a Virtual Environment**
```bash
python3 -m venv venv
source venv/bin/activate
```

**2. Install Dependencies**
```bash
pip install -r requirements.txt
```

**3. Configure API Keys**
Copy the template to your environment and add your tokens:
```bash
cp .env.example .env
```
Ensure both `GEMINI_API_KEY` (for intent/execution) and `GROQ_API_KEY` (for STT) are configured.

**4. Run Application**
```bash
streamlit run app.py
```

## 🧠 Design Decisions & Tech Debt Migrations

### The Groq to Gemini Migration
Originally, the reasoning models utilized Groq (e.g., `llama-3.1-70b-versatile`). However, to ensure production stability, adherence strictly to unstructured JSON `response_mime_type`, and reduce downtime risks, the core `call_llm` orchestrator was migrated to utilize `google.generativeai` APIs. 
To ensure maximum responsiveness for STT, `whisper-large-v3` was purposefully kept on Groq’s extremely efficient inference platform. Continuous failures in the Gemini pipeline auto-route down via `FallbackExhausted` handler schemas to fallback models, significantly increasing uptime guarantees. 

## 🧪 Testing
Includes an automated pipeline checker script resolving all distinct path mappings and validating LLM response bounds:
```bash
python3 tests/test_pipeline.py
```
