# VisionCore Architecture

VisionCore-MCP follows a "Memory-First" architecture for spatial reasoning. Unlike traditional computer vision systems that treat frames as isolated events, VisionCore maintains a semantic narrative of the environment.

## System Flow

```mermaid
graph TD
    A[Camera Feed / RTSP] -->|60fps| B[Stream Handler]
    B -->|Periodic Sampling| C[Vision Engine]
    C -->|Moondream VLM| D[Semantic State]
    D --> E[Memory Vault]
    E -->|Sliding Window| F[Temporal Buffer]
    E -->|Significant Events| G[SQLite]
    
    H[Claude / MCP Client] -->|Tool Call| I[FastMCP Server]
    I -->|Query| C
    I -->|History Request| E
    C -->|Inference| I
    E -->|Summary| I
```

## Core Components

### 1. Ingestion Layer (`stream_handler.py`)
Uses OpenCV to maintain a high-frequency capture loop. It decouples frame acquisition from processing to ensure the VLM inference (which is slower) doesn't block the stream.

### 2. Reasoning Layer (`vision_engine.py`)
Utilizes **Moondream3 (Photon)**. It converts raw pixels into natural language descriptions (Semantic States). By using local weights, it ensures privacy and low latency (<50ms for query-response).

### 3. Memory Layer (`memory_vault.py`)
The "Chronicle." It uses a `collections.deque` to maintain a sliding window of the last $N$ minutes. This allows the agent to answer questions like "Where did I put my keys?" by scrubbing through the semantic history rather than the raw video data.

### 4. Interface Layer (`server.py`)
Built on **FastMCP**, it maps Python functions to MCP Tools.
- `check_environment`: Real-time "eyes" for the LLM.
- `get_temporal_context`: The LLM's "memory."

## Data Privacy
All processing happens locally. No video frames or semantic descriptions are sent to a cloud vision provider. Only the natural language tools interface with the LLM (Claude).
