import asyncio
import base64
import json
import logging
import os
from io import BytesIO

import websockets
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """You are a desktop automation agent. You analyze screenshots and decide what action to take.

When given a screenshot, respond with a JSON object containing your action:
{
    "thought": "Your reasoning about what you see and what to do",
    "action": {
        "type": "mouse_move" | "click" | "type" | "done",
        "x": <number>,  // for mouse_move
        "y": <number>,  // for mouse_move  
        "text": "<string>"  // for type
    }
}

If the task is complete, use action type "done".
Always respond with valid JSON only."""


async def analyze_screenshot(screenshot_b64: str, width: int, height: int, task: str) -> dict:
    """Send screenshot to VLM and get action decision."""
    try:
        # Convert BGRA to RGB and create PNG
        bgra_data = base64.b64decode(screenshot_b64)
        img = Image.frombytes('RGBA', (width, height), bgra_data, 'raw', 'BGRA')
        
        # Convert to base64 PNG for API
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        png_b64 = base64.b64encode(buffer.getvalue()).decode()
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Task: {task}\n\nAnalyze this screenshot and decide what action to take."},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{png_b64}"}}
                    ]
                }
            ],
            max_tokens=500
        )
        
        result = response.choices[0].message.content
        logging.info(f"VLM Response: {result}")
        
        # Parse JSON from response
        return json.loads(result)
    except Exception as e:
        logging.error(f"VLM Error: {e}")
        return {"thought": f"Error: {e}", "action": {"type": "done"}}


async def handler(websocket):
    """Handle WebSocket connections from Client."""
    logging.info("Client connected")
    current_task = None
    
    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                msg_type = data.get("type")
                
                if msg_type == "handshake":
                    await websocket.send(json.dumps({"status": "ready"}))
                    
                elif msg_type == "set_task":
                    current_task = data.get("task", "")
                    logging.info(f"Task set: {current_task}")
                    await websocket.send(json.dumps({"status": "task_set", "task": current_task}))
                    
                elif msg_type == "screenshot":
                    if not current_task:
                        await websocket.send(json.dumps({"error": "No task set"}))
                        continue
                        
                    # Analyze screenshot with VLM
                    width = data.get("width", 1920)
                    height = data.get("height", 1080)
                    screenshot_b64 = data.get("data", "")
                    
                    logging.info(f"Received screenshot: {width}x{height}")
                    
                    result = await analyze_screenshot(screenshot_b64, width, height, current_task)
                    
                    # Send action back to client
                    await websocket.send(json.dumps({
                        "type": "action",
                        "thought": result.get("thought", ""),
                        "action": result.get("action", {"type": "done"})
                    }))
                    
                elif msg_type == "describe":
                    # Simple describe mode - just describe what's on screen
                    width = data.get("width", 1920)
                    height = data.get("height", 1080)
                    screenshot_b64 = data.get("data", "")
                    
                    result = await analyze_screenshot(
                        screenshot_b64, width, height,
                        "Describe what you see on this screen in 2-3 sentences."
                    )
                    
                    await websocket.send(json.dumps({
                        "type": "description",
                        "content": result.get("thought", "Unable to describe")
                    }))
                    
            except json.JSONDecodeError:
                logging.error("Invalid JSON received")
                await websocket.send(json.dumps({"error": "Invalid JSON"}))
                
    except websockets.exceptions.ConnectionClosed:
        logging.info("Client disconnected")


async def main():
    async with websockets.serve(handler, "0.0.0.0", 8765, max_size=50_000_000):
        logging.info("VLM Service started on ws://0.0.0.0:8765")
        logging.info("API Key configured: " + ("Yes" if os.getenv("OPENAI_API_KEY") else "No"))
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
