import time
from collections import deque
from typing import List, Dict, Optional
import json
import sqlite3
import os
import sys

class MemoryVault:
    def __init__(self, window_size_minutes: int = 5, db_name: str = "vision_memory.db"):
        # Use an absolute path for the database to avoid "unable to open database file"
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.db_path = os.path.join(base_dir, db_name)
        
        self.window_size_seconds = window_size_minutes * 60
        self.buffer = deque() # Stores (timestamp, state_description)
        self._init_db()

    def _init_db(self):
        """Initialize SQLite for long-term event storage."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    event_type TEXT,
                    description TEXT,
                    metadata TEXT
                )
            ''')
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Database error: {e}", file=sys.stderr)

    def add_state(self, description: str):
        """Add a new semantic state to the sliding window."""
        now = time.time()
        self.buffer.append((now, description))
        self._cleanup()

    def _cleanup(self):
        """Remove states older than the window size."""
        now = time.time()
        while self.buffer and (now - self.buffer[0][0]) > self.window_size_seconds:
            self.buffer.popleft()

    def get_summary(self, minutes: int = 5) -> str:
        """Retrieve a temporal summary of the scene."""
        now = time.time()
        cutoff = now - (minutes * 60)
        
        relevant_states = [state for ts, state in self.buffer if ts >= cutoff]
        
        if not relevant_states:
            return "No recent memory available for this time period."
            
        summary = f"Temporal Summary (Last {minutes} minutes):\n"
        for i, state in enumerate(relevant_states):
            summary += f"- {state}\n"
        
        return summary

    def log_event(self, event_type: str, description: str, metadata: Optional[Dict] = None):
        """Log a significant event to long-term storage."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO events (timestamp, event_type, description, metadata)
                VALUES (?, ?, ?, ?)
            ''', (time.time(), event_type, description, json.dumps(metadata) if metadata else None))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Failed to log event: {e}", file=sys.stderr)

    def get_recent_events(self, limit: int = 10) -> List[Dict]:
        """Fetch recent notable events from SQLite."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM events ORDER BY timestamp DESC LIMIT ?', (limit,))
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"Failed to fetch events: {e}", file=sys.stderr)
            return []
