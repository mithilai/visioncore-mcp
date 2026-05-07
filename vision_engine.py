import ollama
from PIL import Image
from memory_vault import MemoryVault
import io
import os
import sys

class VisionEngine:
    def __init__(self, model_name: str = "llava"): # Changed default to llava
        print(f"Initializing Vision Engine with Ollama ({model_name})...", file=sys.stderr)
        self.model_name = model_name
        self.memory = MemoryVault()
        print("Vision Engine Ready.", file=sys.stderr)

    def _pil_to_bytes(self, image: Image.Image) -> bytes:
        """Convert PIL image to bytes and save a debug frame."""
        # Save a debug image so the user can see what the AI sees
        try:
            image.save("debug_frame.jpg")
        except Exception as e:
            print(f"Debug image save failed: {e}", file=sys.stderr)
            
        buf = io.BytesIO()
        image.save(buf, format='JPEG', quality=95)
        return buf.getvalue()

    def get_current_insight(self, frame_pil: Image.Image, query: str) -> str:
        """
        Perform local VLM inference using Ollama.
        """
        try:
            image_bytes = self._pil_to_bytes(frame_pil)
            
            response = ollama.generate(
                model=self.model_name,
                prompt=query,
                images=[image_bytes],
                options={'temperature': 0}
            )
            return response['response'].strip()
        except Exception as e:
            error_msg = f"Error during Ollama vision reasoning: {str(e)}"
            print(error_msg, file=sys.stderr)
            return error_msg

    def update_temporal_memory(self, frame_pil: Image.Image):
        """
        Generate a periodic semantic description using Ollama.
        """
        prompt = "Describe the current state of the scene in one concise sentence."
        try:
            image_bytes = self._pil_to_bytes(frame_pil)
            response = ollama.generate(
                model=self.model_name,
                prompt=prompt,
                images=[image_bytes],
                options={'temperature': 0}
            )
            description = response['response'].strip()
            self.memory.add_state(description)
            return description
        except Exception as e:
            print(f"Failed to update temporal memory via Ollama: {e}", file=sys.stderr)
            return None

    def get_history(self, minutes: int = 5) -> str:
        """Retrieve temporal context from the memory vault."""
        return self.memory.get_summary(minutes)
