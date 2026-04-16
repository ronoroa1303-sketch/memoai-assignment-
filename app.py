import streamlit as st
import os
import tempfile
import traceback
from core.config import GEMINI_API_KEY, GROQ_API_KEY, HIGH_QUALITY_MODELS, FAST_MODELS, STT_MODEL
from agents.speech_agent import SpeechAgent
from agents.intent_agent import IntentAgent
from agents.execution_agent import ExecutionAgent
from core.memory import Memory
from core.error_parser import parse_llm_error

st.set_page_config(page_title="Production Multi-Agent System", layout="wide", page_icon="🤖")

# Custom CSS for nicer spacing and premium dark mode
st.markdown("""
<style>
.stApp { background-color: #0e1117; color: #fafafa; }
.agent-thinking { padding: 10px; border-radius: 8px; background-color: #1a1c23; color: #00ffcc; font-family: monospace; border: 1px solid #2e303e; }
div[data-testid="stSidebar"] { background-color: #12141c; }
</style>
""", unsafe_allow_html=True)

st.title("🤖 Enterprise Voice AI Agent")

# Ensure API Key is present
if not GEMINI_API_KEY:
    st.error("⚠️ GEMINI_API_KEY is not set in `.env` file. Please configure for intent/code generation.")
    st.stop()
if not GROQ_API_KEY:
    st.warning("⚠️ GROQ_API_KEY is missing. Voice/Audio commands (STT) will fail.")

# Initialize Agents & State
if "memory" not in st.session_state:
    st.session_state.memory = Memory()
if "speech_agent" not in st.session_state:
    st.session_state.speech_agent = SpeechAgent()
if "intent_agent" not in st.session_state:
    st.session_state.intent_agent = IntentAgent()
if "execution_agent" not in st.session_state:
    st.session_state.execution_agent = ExecutionAgent()
if "pending_commands" not in st.session_state:
    st.session_state.pending_commands = []
if "ui_logs" not in st.session_state:
    st.session_state.ui_logs = []
if "thinking_steps" not in st.session_state:
    st.session_state.thinking_steps = ["⏳ Ready and awaiting instruction..."]

def add_log(msg: str):
    st.session_state.ui_logs.append(msg)

def set_thinking(step_text: str):
    st.session_state.thinking_steps.pop(0) if st.session_state.thinking_steps and "Ready" in st.session_state.thinking_steps[0] else None
    st.session_state.thinking_steps.append(f"✔ {step_text}")

def display_error_card(error_msg: str, model_name: str = "Gemini API"):
    err_data = parse_llm_error(error_msg, model_name)
    with st.container(border=True):
        st.markdown(f"### ❌ {err_data['title']}")
        st.markdown(f"🧠 **Model:** `{err_data['model']}`")
        
        st.markdown("📄 **What happened:**")
        st.error(err_data['explanation'], icon="🚨")
        
        st.markdown("🔧 **What you can do:**")
        for fix in err_data['fixes']:
            st.markdown(f"• {fix}")
            
        st.markdown("🔗 **Helpful links:**")
        for link in err_data['links']:
            st.markdown(f"- {link}")
            
        st.caption(f"🕒 Raised at: {err_data['timestamp']}")

# --- Agent Thinking / Logs UX Sidebar ---
with st.sidebar:
    st.subheader("🧠 Agent Thinking")
    st.markdown('<div class="agent-thinking">', unsafe_allow_html=True)
    for step in st.session_state.thinking_steps:
        st.markdown(f"> {step}")
    
    st.markdown("<hr/>", unsafe_allow_html=True)
    llm_str = f"LLM Layer: `{HIGH_QUALITY_MODELS[0]}` / `{FAST_MODELS[0]}`"
    stt_str = f"STT Layer: `{STT_MODEL.title()} (Groq)`"
    st.markdown(f"⚡ **Model Info:**<br/>{llm_str}<br/>{stt_str}", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
    
    st.divider()

    st.subheader("System Console 📝")
    with st.container(height=300):
        for log in st.session_state.ui_logs:
            st.text(f"➜ {log}")


# --- Display memory/chat history ---
for msg in st.session_state.memory.get_history():
    with st.chat_message(msg["role"]):
        st.write(msg["content"])


# --- Global Try-Catch for overall stability ---
try:
    # --- Input Handling ---
    audio_bytes = st.audio_input("🎤 Record verbal instruction:")
    text_input = st.chat_input("⌨️ Or type your command here...")

    input_text = None
    
    if text_input:
        input_text = text_input
        add_log("Received text input.")
        set_thinking("Text command received.")
        
    elif audio_bytes is not None and getattr(st.session_state, "last_audio", None) != audio_bytes:
        st.session_state.last_audio = audio_bytes
        add_log("Received audio input. Transcribing...")
        set_thinking("Transcribing audio...")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(audio_bytes.getvalue())
            tmp_path = tmp.name
        
        with st.spinner("Transcribing with Whisper..."):
            input_text = st.session_state.speech_agent.transcribe(tmp_path)
            
        os.unlink(tmp_path)
        add_log(f"Transcription: {input_text}")
        set_thinking("Transcription complete.")
        
    # --- Process Input ---
    if input_text:
        st.session_state.memory.add_interaction("user", input_text)
        with st.chat_message("user"):
            st.write(f"**Command:** {input_text}")
            
        add_log("Detecting intention via Gemini...")
        set_thinking("Analyzing intent...")
        with st.status("Analyzing intent...", expanded=True) as status:
            intent_resp = st.session_state.intent_agent.understand(input_text)
            status.update(label="Intent Parsed Successfully!", state="complete")
            
        st.session_state.pending_commands.extend(intent_resp.commands)
        for cmd in intent_resp.commands:
            add_log(f"Parsed Intent: {cmd.indent if hasattr(cmd, 'indent') else cmd.intent} (Action: {cmd.action})")
        set_thinking("Intent detected and structured.")
        st.rerun()

    # --- Execution Handling ---
    if st.session_state.pending_commands:
        current_cmd = st.session_state.pending_commands[0]
        
        with st.expander(f"⚙️ Execution Pipeline: {current_cmd.action.upper()}", expanded=True):
            st.code(f"Intent Mapping:\n{current_cmd.model_dump_json(indent=2)}", language="json")
            
            # Check for confirmation
            if st.session_state.execution_agent.requires_confirmation(current_cmd):
                st.warning(f"⚠️ Sandboxed Modification Warning: [{current_cmd.action}] over [/output/{current_cmd.file_name}]")
                
                col1, col2 = st.columns(2)
                if col1.button("✅ Confirm Execution"):
                    set_thinking(f"Executing action: {current_cmd.action}...")
                    add_log(f"Executing Action: {current_cmd.action}...")
                    with st.spinner(f"Generating output..."):
                        result = st.session_state.execution_agent.execute(current_cmd)
                    
                    if str(result).startswith("Error executing"):
                        display_error_card(result)
                        add_log(f"Action Failed.")
                        set_thinking("Execution failed safely.")
                        st.session_state.pending_commands.pop(0)
                        st.rerun()
                    else:
                        add_log(f"Result: {result}")
                        set_thinking("Action executed successfully.")
                        st.session_state.memory.add_interaction("assistant", result)
                        st.session_state.pending_commands.pop(0)
                        st.success(result)
                        st.rerun()
                    
                if col2.button("❌ Reject Action"):
                    add_log("User manually rejected the action.")
                    st.session_state.memory.add_interaction("assistant", f"Operation aborted: {current_cmd.action}")
                    st.session_state.pending_commands.pop(0)
                    st.error("Action rejected.")
                    st.rerun()
            else:
                # Safe auto-execute
                set_thinking(f"Auto-executing non-destructive action: {current_cmd.action}...")
                add_log(f"Executing Action: {current_cmd.action}...")
                with st.spinner(f"Processing..."):
                    result = st.session_state.execution_agent.execute(current_cmd)
                    
                if str(result).startswith("Error executing"):
                    display_error_card(result)
                    add_log(f"Action Failed.")
                    set_thinking("Execution failed safely.")
                    st.session_state.pending_commands.pop(0)
                    st.rerun()
                else:
                    add_log(f"Result: {result}")
                    set_thinking("Action executed successfully.")
                    st.session_state.memory.add_interaction("assistant", result)
                    st.session_state.pending_commands.pop(0)
                    st.rerun()

except Exception as e:
    add_log(f"System Error: {str(e)}")
    display_error_card(str(e))
    st.write(traceback.format_exc())
