from typing import List, Dict

class Memory:
    def __init__(self):
        self.history: List[Dict[str, str]] = []

    def add_interaction(self, role: str, content: str):
        """
        Role can be 'user', 'assistant', 'system', 'tool'
        """
        self.history.append({"role": role, "content": content})

    def get_history(self) -> List[Dict[str, str]]:
        return self.history

    def get_formatted_history(self) -> str:
        formatted = ""
        for item in self.history:
            formatted += f"{item['role'].capitalize()}: {item['content']}\n"
        return formatted

# Global memory instance for the session (Streamlit will maintain its own in session_state, but we can use this for the python backend if needed)
session_memory = Memory()
