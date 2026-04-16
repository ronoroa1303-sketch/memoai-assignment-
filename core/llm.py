import json
import time
from typing import List, Dict, Tuple, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from google import genai
from google.genai import types
from google.genai.errors import APIError
from groq import Groq

from core.config import GEMINI_API_KEY, FAST_MODELS, HIGH_QUALITY_MODELS, GROQ_API_KEY
from core.logger import setup_logger

logger = setup_logger("LLM_Core")

# Initialize modern clients natively
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

class LLMFallbackExhaustedError(Exception):
    """Raised when all models in the fallback chain fail."""
    pass

class JSONParseValidationError(Exception):
    """Raised when the LLM response fails JSON validation."""
    pass

def _format_messages_for_gemini(messages: List[Dict[str, str]]) -> str:
    """Consolidates complex arrays into a flat string for the fastest generation bounds."""
    prompt = ""
    for msg in messages:
        role = "System Instructions" if msg["role"] == "system" else msg["role"].upper()
        prompt += f"--- {role} ---\n{msg['content']}\n\n"
    return prompt

def _attempt_call_with_model(
    messages: List[Dict[str, str]], 
    model_name: str, 
    require_json: bool
) -> str:
    """Directly calls Gemini or Groq based on model name."""
        
    start_time = time.time()
    logger.debug(f"Calling model: {model_name} (JSON_mode={require_json})")
    
    if "llama" in model_name:
        if not groq_client:
            raise ValueError("GROQ_API_KEY missing for fallback routing.")
        try:
            # Need to ensure system instructions are valid format for Groq
            valid_msgs = [{"role": m["role"], "content": m["content"]} for m in messages]
            kwargs = {}
            if require_json:
                kwargs["response_format"] = {"type": "json_object"}
                
            response = groq_client.chat.completions.create(
                model=model_name,
                messages=valid_msgs,
                **kwargs
            )
            raw_output = response.choices[0].message.content
            latency = time.time() - start_time
        except Exception as e:
            logger.warning(f"[{model_name}] Groq Fallback Network Error: {str(e)}")
            raise e
            
    else:
        if not client:
            raise ValueError("GEMINI_API_KEY is not set.")
            
        prompt = _format_messages_for_gemini(messages)
        generation_config = types.GenerateContentConfig()
        if require_json:
            generation_config.response_mime_type = "application/json"
            
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=generation_config
            )
            raw_output = response.text
            latency = time.time() - start_time
        except APIError as e:
            logger.warning(f"[{model_name}] Transitory API Error: {str(e)}")
            raise # passes to tenacity up the chain
        except Exception as e:
            logger.error(f"[{model_name}] General failure: {str(e)}")
            raise
    
    # Verify JSON natively for both
    if require_json:
        # Strip potential markdown wrapper backticks typical of Llama models
        if raw_output.startswith("```json"):
            raw_output = raw_output[7:].strip()
        if raw_output.startswith("```"):
            raw_output = raw_output[3:].strip()
        if raw_output.endswith("```"):
            raw_output = raw_output[:-3].strip()
            
        try:
            json.loads(raw_output) 
        except json.JSONDecodeError as e:
            logger.warning(f"[{model_name}] Failed JSON mapping. Output: {raw_output}")
            raise JSONParseValidationError(f"Invalid JSON produced: {str(e)}")
            
    logger.info(f"[{model_name}] Success. Latency: {latency:.2f}s")
    return raw_output
# Wrap with Tenacity for transient API/Network retries
_retryable_call = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((APIError, JSONParseValidationError)),
    reraise=True
)(_attempt_call_with_model)

def call_llm(messages: List[Dict[str, str]], task: str = "general", require_json: bool = False) -> Tuple[str, dict]:
    """
    Production-entry point. Handles routing string ('intent' vs 'code') and array fallback logic.
    never crashes directly on a single model failure. Returns (text, metadata)
    """
    if not client:
        raise ValueError("GEMINI API Client is uninitialized (missing API Key).")
        
    models_to_try = HIGH_QUALITY_MODELS + ["llama-3.3-70b-versatile"]
    if task == "intent":
        models_to_try = FAST_MODELS + ["llama-3.1-8b-instant"]
        
    logger.debug(f"Routing request for task={task}. Selected Models: {models_to_try}")
    
    last_error = None
    fallback_triggered = False
    
    for i, model in enumerate(models_to_try):
        if i > 0:
            fallback_triggered = True
        try:
            result = _retryable_call(messages=messages, model_name=model, require_json=require_json)
            return result, {"model_used": model, "fallback_triggered": fallback_triggered}
        except Exception as e:
            logger.warning(f"Model [{model}] completely failed. Moving to fallback. Error: {str(e)}")
            last_error = e
            
    logger.error("All models in the fallback chain exhausted. Raising Error.")
    raise LLMFallbackExhaustedError(f"Task {task} failed. Last caught exception: {str(last_error)}")
