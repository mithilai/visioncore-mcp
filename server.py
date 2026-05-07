from mcp.server.fastmcp import FastMCP
from vision_engine import VisionEngine
from stream_handler import StreamHandler
import asyncio
import os
import sys
from contextlib import asynccontextmanager

# Global instances
engine = VisionEngine()
stream = StreamHandler(source=0) # Default to first webcam

# Define lifespan for startup/shutdown
@asynccontextmanager
async def app_lifespan(server: FastMCP):
    """Manage the lifecycle of the vision stream."""
    print("VisionCore MCP Server Starting...", file=sys.stderr)
    stream.start(on_sample=engine.update_temporal_memory)
    try:
        yield
    finally:
        print("VisionCore MCP Server Shutting Down...", file=sys.stderr)
        stream.stop()

# Initialize FastMCP with lifespan
mcp = FastMCP("VisionCore", lifespan=app_lifespan)

@mcp.tool()
async def check_environment(query: str) -> str:
    """
    Ask a question about the current physical surroundings.
    Example: 'Is there anyone in the room?' or 'What color is the object on the table?'
    """
    # Wait up to 2 seconds for a frame if the camera is warming up
    for _ in range(20):
        frame = stream.get_latest_frame_pil()
        if frame is not None:
            break
        await asyncio.sleep(0.1)
    
    if frame is None:
        return "Error: No live video feed available. The camera might be in use by another application."
    
    return engine.get_current_insight(frame, query)

@mcp.tool()
def list_cameras() -> str:
    """
    List all available camera indices on the system. 
    Use this if the default camera (0) is not working.
    """
    from stream_handler import list_available_cameras
    indices = list_available_cameras()
    if not indices:
        return "No cameras detected on this system."
    return f"Available camera indices: {indices}. Try changing 'source' in server.py to one of these."

@mcp.tool()
def get_temporal_context(minutes: int = 5) -> str:
    """
    Retrieve a summary of what has changed in the scene over the last X minutes.
    Useful for understanding sequences of events or finding lost objects.
    """
    return engine.memory.get_summary(minutes)

@mcp.tool()
def set_alert(condition: str):
    """
    (Placeholder) Set a natural language condition to alert the user.
    Example: 'Tell me if the cat jumps on the counter.'
    """
    return f"Alert set for condition: '{condition}'. Monitoring active (Simulation)."

if __name__ == "__main__":
    mcp.run()
