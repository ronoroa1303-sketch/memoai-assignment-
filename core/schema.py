from pydantic import BaseModel, Field
from typing import List, Optional

class IntentCommand(BaseModel):
    intent: str = Field(description="A brief description of this specific sub-task or intent.")
    action: str = Field(description="The tool or action to execute. Must be one of: 'create_file', 'write_code', 'summarize_text', 'chat'.")
    file_name: Optional[str] = Field(None, description="The name of the file to create or read from, if applicable.")
    content: Optional[str] = Field(None, description="The content to write, the code to implement, or the text to summarize, if applicable.")

class IntentResponse(BaseModel):
    commands: List[IntentCommand] = Field(description="List of commands extracted from the user's input.")
