import asyncio
from typing import Dict
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory queues for streaming logs to clients.
# Maps job_id -> list of asyncio.Queue
job_queues: Dict[str, list[asyncio.Queue]] = {}

def broadcast_log(job_id: str, message: str):
    """Push a log message to all connected clients for a specific job."""
    if job_id in job_queues:
        for q in job_queues[job_id]:
            # Use put_nowait so we don't block the caller (e.g. logging handler)
            try:
                q.put_nowait(message)
            except asyncio.QueueFull:
                pass


@router.websocket("/review/{job_id}/logs")
async def websocket_logs(websocket: WebSocket, job_id: str):
    await websocket.accept()
    
    # Create a new queue for this specific client
    client_queue = asyncio.Queue(maxsize=1000)
    
    if job_id not in job_queues:
        job_queues[job_id] = []
    job_queues[job_id].append(client_queue)
    
    try:
        # Send an initial connection message
        await websocket.send_text("Connected to Agent Terminal...\n")
        
        while True:
            # Wait for a log message to be pushed into the queue
            message = await client_queue.get()
            await websocket.send_text(message)
    except WebSocketDisconnect:
        logger.info(f"Client disconnected from logs for job {job_id}")
    finally:
        # Cleanup
        if job_id in job_queues and client_queue in job_queues[job_id]:
            job_queues[job_id].remove(client_queue)
            if not job_queues[job_id]:
                del job_queues[job_id]
