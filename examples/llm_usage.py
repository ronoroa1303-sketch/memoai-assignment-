import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.llm import call_llm, LLMFallbackExhaustedError, JSONParseValidationError

def example_intent():
    print("--- Intent Classification Example ---")
    messages = [
        {"role": "system", "content": 'You are an Intent parser. Output JSON like the following: {"commands": [{"intent":"...", "action":"..."}]}'},
        {"role": "user", "content": "Create a file called text.py"}
    ]
    try:
        # We set require_json=True to force strict parsing 
        # By setting task="intent", it maps to FAST_MODELS to save latency
        response = call_llm(messages, task="intent", require_json=True)
        print("Success:\n", response)
    except Exception as e:
        print("Failed:", e)

def example_code_generation():
    print("\n--- Code Generation Example ---")
    messages = [
        {"role": "system", "content": 'You are a staff engineer. Output only working python code.'},
        {"role": "user", "content": "Write a quicksort function in 10 lines"}
    ]
    try:
        # Defaults to task="code" which routes automatically to HIGH_QUALITY_MODELS
        response = call_llm(messages, task="code")
        print("Success:\n", response)
    except Exception as e:
        print("Failed:", e)
        
def example_error_handling():
    print("\n--- Error Handling Example ---")
    messages = [{"role": "system", "content": "Hello. I don't follow instructions."}]
    # Force JSON requirement on a model providing invalid JSON to trigger the tenacity retry mechanism
    try:
        # Tenacity will retry this 3 times before raising
        response = call_llm(messages, task="intent", require_json=True)
        print(response)
    except Exception as e:
        print("Exception gracefully caught by user handling:", e)

if __name__ == "__main__":
    example_intent()
    example_code_generation()
    # Uncomment to test retries: 
    # example_error_handling()
