import cv2
import asyncio
import time
from PIL import Image
from typing import Optional, Callable
import threading
import sys
import platform

class StreamHandler:
    def __init__(self, source: int = 0, sample_rate_seconds: int = 2):
        self.source = source
        self.sample_rate = sample_rate_seconds
        self.cap = None
        self.latest_frame = None
        self.running = False
        self._lock = threading.Lock()

    def start(self, on_sample: Optional[Callable[[Image.Image], None]] = None):
        """Start the capture loop."""
        if self.running:
            return
            
        print(f"Opening camera source {self.source}...", file=sys.stderr)
        
        # On Windows, cv2.CAP_DSHOW is often much more reliable
        if platform.system() == "Windows":
            self.cap = cv2.VideoCapture(self.source, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.source)
        
        if not self.cap.isOpened():
            print(f"ERROR: Could not open camera {self.source}", file=sys.stderr)
            return

        # Set higher resolution for better AI detail
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        self.running = True
        thread = threading.Thread(target=self._capture_loop, args=(on_sample,), daemon=True)
        thread.start()
        print(f"Stream Handler thread active.", file=sys.stderr)

    def _capture_loop(self, on_sample):
        last_sample_time = 0
        
        while self.running:
            if self.cap is None or not self.cap.isOpened():
                time.sleep(1)
                continue

            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.5)
                continue

            with self._lock:
                self.latest_frame = frame

            now = time.time()
            if now - last_sample_time >= self.sample_rate:
                if on_sample:
                    try:
                        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        pil_img = Image.fromarray(rgb_frame)
                        on_sample(pil_img)
                    except Exception as e:
                        print(f"VLM Sampling Error: {e}", file=sys.stderr)
                last_sample_time = now

            time.sleep(0.01)

    def get_latest_frame_pil(self) -> Optional[Image.Image]:
        with self._lock:
            if self.latest_frame is None:
                return None
            try:
                rgb_frame = cv2.cvtColor(self.latest_frame, cv2.COLOR_BGR2RGB)
                return Image.fromarray(rgb_frame)
            except Exception as e:
                return None

    def stop(self):
        self.running = False
        if self.cap and self.cap.isOpened():
            self.cap.release()
        print("Stream Handler stopped.", file=sys.stderr)

def list_available_cameras(max_to_test: int = 5):
    available = []
    for i in range(max_to_test):
        # Use DSHOW here too for consistency on Windows
        if platform.system() == "Windows":
            temp_cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        else:
            temp_cap = cv2.VideoCapture(i)
            
        if temp_cap.isOpened():
            available.append(i)
            temp_cap.release()
    return available
