import os
from groq import Groq
from core.config import GROQ_API_KEY, STT_MODEL
from core.logger import setup_logger

logger = setup_logger("SpeechAgent")
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

class SpeechAgent:
    def __init__(self):
        self.model = STT_MODEL
        
    def transcribe(self, audio_file_path: str) -> str:
        if not client:
            return "Error: GROQ_API_KEY is missing. Please configure it in .env"
            
        logger.info(f"Starting transcription for {audio_file_path}")
        try:
            with open(audio_file_path, "rb") as file:
                transcription = client.audio.transcriptions.create(
                    file=(os.path.basename(audio_file_path), file.read()),
                    model=self.model,
                    response_format="text"
                )
            logger.info("Transcription successful")
            return transcription
        except Exception as e:
            logger.error(f"Transcription failed: {str(e)}")
            return f"Error transcribing audio: {str(e)}"
