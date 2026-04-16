import json
from core.logger import setup_logger
from core.schema import IntentResponse
from core.llm import call_llm

logger = setup_logger("IntentAgent")

class IntentAgent:
    def understand(self, text: str) -> IntentResponse:
        logger.info(f"Analyzing intent for text: {text[:50]}...")
        
        system_prompt = '''You are an Intent Understanding Agent. 
Your job is to take the user's input text and break it down into a list of specific, actionable commands.
The available actions are: 'create_file', 'write_code', 'summarize_text', 'chat'.

You MUST output your response in valid JSON format exactly matching this JSON schema:
{
  "commands": [
    {
      "intent": "Brief string description of the sub-task",
      "action": "One of the exactly 4 allowed actions",
      "file_name": "filename.txt or null if not applicable",
      "content": "Content string if applicable, else null"
    }
  ]
}

If the user gives multiple instructions, return multiple items in the commands list in the logical execution order.
For example, "create a file called test.py with hello world, then summarize it" becomes:
[
  {"intent": "Create python file", "action": "write_code", "file_name": "test.py", "content": "print('hello world')"},
  {"intent": "Summarize python file", "action": "summarize_text", "file_name": "test.py", "content": null}
]
'''
        if not text or not text.strip():
            logger.info("Empty audio transcription received. Defaulting to chat action.")
            return IntentResponse(
                commands=[{
                    "intent": "Handle empty transcription",
                    "action": "chat",
                    "file_name": None,
                    "content": "No transcription detected. Are you there?"
                }]
            )
            
        try:
            raw_response, metadata = call_llm(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text}
                ],
                task="intent",
                require_json=True
            )
            parsed_data = json.loads(raw_response)
            
            # Pre-sanitize Groq LLM `null` literal returns before strict Pydantic validation
            for cmd in parsed_data.get("commands", []):
                if not cmd.get("intent"):
                    cmd["intent"] = "Conversational Request"
                if not cmd.get("action") or cmd.get("action") not in ["create_file", "write_code", "summarize_text", "chat"]:
                    cmd["action"] = "chat"
                    if not cmd.get("content"):
                        cmd["content"] = text
                        
            response_obj = IntentResponse(**parsed_data)
            
            if len(response_obj.commands) == 0:
                logger.warning("LLM mapped 0 commands. Defaulting to conversational chat action.")
                response_obj = IntentResponse(
                    commands=[{
                        "intent": "Conversational Request",
                        "action": "chat",
                        "file_name": None,
                        "content": text
                    }]
                )
                
            logger.info(f"Successfully mapped intent to {len(response_obj.commands)} commands.")
            return response_obj
            
        except Exception as e:
            logger.error(f"Intent parsing completely failed: {str(e)}")
            return IntentResponse(
                commands=[{
                    "intent": "System Error Handle",
                    "action": "chat",
                    "file_name": None,
                    "content": f"I encountered a systemic error trying to process your command: {str(e)}"
                }]
            )
