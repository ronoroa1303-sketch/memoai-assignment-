import os
import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.schema import IntentCommand, IntentResponse
from agents.intent_agent import IntentAgent
from agents.execution_agent import ExecutionAgent

class TestAgentPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.intent_agent = IntentAgent()
        cls.execution_agent = ExecutionAgent()
        cls.output_dir = Path(__file__).parent.parent / "output"
        os.makedirs(cls.output_dir, exist_ok=True)
        
    def test_01_chat_intent_and_execute(self):
        """Test simple chat logic from end-to-end"""
        # 1. Intent Mapping
        text = "Hello, what is the capital of France?"
        resp = self.intent_agent.understand(text)
        
        self.assertIsInstance(resp, IntentResponse)
        self.assertEqual(len(resp.commands), 1)
        self.assertEqual(resp.commands[0].action, "chat")
        
        # 2. Execution
        result = self.execution_agent.execute(resp.commands[0])
        self.assertIn("Paris", result)

    def test_02_create_file_intent_and_execute(self):
        """Test creating a file safely in the output directory"""
        text = "Create a file named notes.txt and write 'Meeting at 5pm' inside it."
        resp = self.intent_agent.understand(text)
        
        self.assertEqual(resp.commands[0].action, "create_file")
        self.assertEqual(resp.commands[0].file_name, "notes.txt")
        
        # Execution
        result = self.execution_agent.execute(resp.commands[0])
        self.assertIn("Successfully created", result)
        
        file_path = self.output_dir / "notes.txt"
        self.assertTrue(file_path.exists())
        
        with open(file_path, "r") as f:
            content = f.read()
            self.assertIn("5pm", content)
            
    def test_03_write_code_intent_and_execute(self):
        """Test writing python code to a file"""
        text = "Write a python script called hello.py that prints hello world"
        resp = self.intent_agent.understand(text)
        
        self.assertEqual(resp.commands[0].action, "write_code")
        self.assertEqual(resp.commands[0].file_name, "hello.py")
        
        # Execution
        result = self.execution_agent.execute(resp.commands[0])
        
        file_path = self.output_dir / "hello.py"
        self.assertTrue(file_path.exists())
        
        with open(file_path, "r") as f:
            content = f.read()
            self.assertIn("print", content)
            self.assertIn("hello", content.lower())

    def test_04_summarize_intent_and_execute(self):
        """Test summarization logic using a pre-existing file"""
        # Create dummy file first
        target_file = self.output_dir / "long_text.txt"
        with open(target_file, "w") as f:
            f.write("Artificial intelligence is a branch of computer science. It aims to create machines that act intelligently.")
            
        cmd = IntentCommand(
            intent="Summarize long text",
            action="summarize_text",
            file_name="long_text.txt",
            content=None
        )
        
        result = self.execution_agent.execute(cmd)
        self.assertTrue(len(result) > 0)
        self.assertTrue(isinstance(result, str))

if __name__ == "__main__":
    unittest.main()
