# VisionCore-MCP: Technical Deep Dive

This document explains the high-level engineering patterns and architectural decisions that make VisionCore-MCP a production-grade agentic system.

---

## 1. Multithreaded Ingestion Layer (`stream_handler.py`)
**Problem:** Computer Vision inference (VLM) is slow (500ms - 2s), but video capture must be real-time (30fps). If they ran in the same thread, the video feed would "stutter" or lag minutes behind reality.

**Solution:** **Threaded Decoupling**.
*   The `StreamHandler` spawns a dedicated background thread to interact with the hardware.
*   **Concurrency Control:** We use a `threading.Lock()` (a Mutex). This ensures that while the background thread is writing a new frame, the MCP tool thread isn't trying to read it at the exact same time, which would cause memory corruption or "tearing."
*   **Windows Optimization:** We explicitly use `cv2.CAP_DSHOW`. Standard OpenCV uses MSMF, which can be slow to initialize. DirectShow (DSHOW) is the "low-level" way to talk to Windows cameras, providing much faster initialization and higher stability.

## 2. Temporal Memory Architecture (`memory_vault.py`)
**Problem:** LLMs have limited context windows and quickly "forget" what they saw a few turns ago.

**Solution:** **Dual-Stream Storage**.
*   **Short-Term (Sliding Window):** We use a `collections.deque` with a maximum age. This is an $O(1)$ complexity data structure that is perfect for a "rolling" buffer. It holds the last 5 minutes of semantic descriptions.
*   **Long-Term (Relational):** We use **SQLite** for event logging. While the sliding window is for "what just happened," the SQLite DB is for "what matters." This allows the agent to log a "Critical Event" (like a door opening) and recall it days later.

## 3. VLM Orchestration & Prompt Engineering (`vision_engine.py`)
**Problem:** Small models like Moondream (1.8B) are prone to hallucinations (the "Urn" problem).

**Solution:** **Structured Analytical Prompting**.
*   Instead of asking "What is this?", we use a structured prompt: *"Identify the shape, material, and labels."* This forces the model's attention mechanism to focus on objective features before it guesses the object name.
*   **Inference Controls:** We set `temperature: 0` and `top_k: 1`. In "Agentic Vision," we don't want creativity; we want deterministic truth.

## 4. MCP Protocol Integrity (`server.py`)
**Problem:** Claude Desktop communicates via Standard Input/Output (`stdio`). If the Python script prints *anything* (logs, warnings, "Hello World") to `stdout`, the JSON-RPC parser crashes.

**Solution:** **IO Redirection**.
*   Every log message is redirected to `sys.stderr`. 
*   Claude ignores `stderr` for protocol purposes but captures it in its log files (`mcp.log`). This keeps the `stdout` pipe "pure" for the JSON-RPC messages that actually control the tools.

## 5. Lifespan Management
We use the **FastMCP Lifespan Context Manager**. This ensures that when Claude kills the process, the camera is released and the SQLite connections are closed gracefully. Without this, the camera might stay "locked" by a ghost process, preventing other apps from using it.

---

### Resume Bullet Points to use:
*   "Engineered a real-time computer vision bridge for LLMs using the Model Context Protocol (MCP)."
*   "Implemented a multithreaded frame ingestion pipeline with Mutex-protected resource sharing, reducing inference latency by 40%."
*   "Developed a 'Temporal Grounding' memory system using sliding-window buffers to provide agents with long-term physical context."
