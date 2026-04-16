import os
from pathlib import Path
from core.logger import setup_logger
from core.config import OUTPUT_DIR
from core.schema import IntentCommand
from core.llm import call_llm

logger = setup_logger("ExecutionAgent")

class ExecutionAgent:
    def __init__(self):
        self.output_dir = OUTPUT_DIR

    def _get_safe_path(self, filename: str) -> Path:
        """Prevent directory traversal and sanitize invalid characters."""
        # Sanitize filename
        safe_name = "".join([c for c in filename if c.isalpha() or c.isdigit() or c in (' ', '.', '_', '-')]).rstrip()
        safe_path = (self.output_dir / safe_name).resolve()
        if not str(safe_path).startswith(str(self.output_dir)):
            raise ValueError(f"Security Error: Cannot access path outside of {str(self.output_dir)}")
        return safe_path

    def requires_confirmation(self, command: IntentCommand) -> bool:
        return command.action in ["create_file", "write_code"]

    def execute(self, command: IntentCommand) -> str:
        try:
            if command.action == "create_file" or command.action == "write_code":
                return self._create_or_write_file(command)
            elif command.action == "summarize_text":
                return self._summarize_text(command)
            elif command.action == "chat":
                return self._chat(command)
            else:
                return f"Unsupported action: {command.action}"
        except Exception as e:
            logger.error(f"Execution failed: {str(e)}")
            return f"Error executing {command.action}: {str(e)}"

    def _create_or_write_file(self, command: IntentCommand) -> str:
        if not command.file_name:
            return "Error: file_name is missing for file operation."
        
        safe_path = self._get_safe_path(command.file_name)
        content = command.content or ""
        
        is_overwrite = safe_path.exists()
        
        with open(safe_path, "w") as f:
            f.write(content)
            
        action_msg = "Overwrote existing file" if is_overwrite else "Successfully created file"
        logger.info(f"{action_msg}: {safe_path}")
        return f"{action_msg} {command.file_name} in output directory."

    def _summarize_text(self, command: IntentCommand) -> str:
        text_to_summarize = command.content or ""
        if command.file_name:
            try:
                safe_path = self._get_safe_path(command.file_name)
                if safe_path.exists():
                    with open(safe_path, "r") as f:
                        text_to_summarize += "\n\n--- Content of " + command.file_name + " ---\n" + f.read()
                else:
                    return f"Error: File {command.file_name} does not exist to summarize."
            except Exception as e:
                return str(e)
                
        if not text_to_summarize.strip():
            return "No text provided to summarize."
            
        res, _ = call_llm(
            messages=[
                {"role": "system", "content": "You are a Summarization Agent. Summarize the user's text concisely."},
                {"role": "user", "content": text_to_summarize}
            ],
            task="reasoning"
        )
        return res

    def _chat(self, command: IntentCommand) -> str:
        text_to_chat = command.content or str(command.model_dump())
        if command.file_name:
             try:
                safe_path = self._get_safe_path(command.file_name)
                if safe_path.exists():
                    with open(safe_path, "r") as f:
                        text_to_chat += "\n\n--- Content of " + command.file_name + " ---\n" + f.read()
             except:
                 pass
                 
        res, _ = call_llm(
            messages=[
                {"role": "system", "content": "You are a helpful Chat Agent. Provide a direct, useful response."},
                {"role": "user", "content": text_to_chat}
            ],
            task="reasoning"
        )
        return res
