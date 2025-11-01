
"""Preview API endpoints"""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import asyncio

from app.preview import PreviewManager, PreviewService, LogStreamer
from app.agent.workspace import WorkspaceManager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/preview", tags=["preview"])

# Global instances
workspace_manager = WorkspaceManager()
preview_manager = PreviewManager()
preview_service = PreviewService(preview_manager)
log_streamer = LogStreamer(preview_manager)


class PreviewStartRequest(BaseModel):
    """Request to start a preview"""
    run_id: str


class PreviewStopRequest(BaseModel):
    """Request to stop a preview"""
    run_id: str


@router.post("/start")
async def start_preview(request: PreviewStartRequest):
    """
    Start a preview instance for a workspace
    """
    try:
        # Get workspace
        workspace_path = workspace_manager.get_workspace(request.run_id)
        if not workspace_path or not workspace_path.exists():
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Create and start preview
        result = await preview_service.create_and_start(
            request.run_id,
            str(workspace_path)
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=500, detail=result.get("error", "Failed to start preview"))
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting preview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop")
async def stop_preview(request: PreviewStopRequest):
    """
    Stop a preview instance
    """
    try:
        result = await preview_service.stop(request.run_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=404, detail=result.get("error", "Preview not found"))
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error stopping preview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{run_id}")
async def get_preview_status(run_id: str):
    """
    Get status of a preview instance
    """
    try:
        result = await preview_service.get_status(run_id)
        return result
    
    except Exception as e:
        logger.error(f"Error getting preview status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs/{run_id}")
async def get_preview_logs(run_id: str, tail: int = 100):
    """
    Get logs from a preview instance
    """
    try:
        result = await preview_service.get_logs(run_id, tail)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=404, detail=result.get("error", "Preview not found"))
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting preview logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/restart")
async def restart_preview(request: PreviewStartRequest):
    """
    Restart a preview instance
    """
    try:
        result = await preview_service.restart(request.run_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=500, detail=result.get("error", "Failed to restart"))
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error restarting preview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_previews():
    """
    List all preview instances
    """
    try:
        result = preview_service.list_all()
        return result
    
    except Exception as e:
        logger.error(f"Error listing previews: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.websocket("/logs/stream/{run_id}")
async def stream_preview_logs(websocket: WebSocket, run_id: str):
    """
    WebSocket endpoint for streaming preview logs
    """
    await websocket.accept()
    
    try:
        # Get preview instance
        instance = preview_manager.get_instance_by_run_id(run_id)
        if not instance:
            await websocket.send_json({"error": "Preview not found"})
            await websocket.close()
            return
        
        # Stream logs
        async def send_log(log_line: str):
            try:
                await websocket.send_json({"log": log_line})
            except:
                pass
        
        # Start streaming in background
        stream_task = asyncio.create_task(
            log_streamer.start_streaming(instance.id, send_log)
        )
        
        # Keep connection alive
        try:
            while True:
                # Wait for client messages (for keep-alive)
                data = await websocket.receive_text()
                if data == "ping":
                    await websocket.send_json({"pong": True})
        
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected for run {run_id}")
        
        finally:
            # Stop streaming
            await log_streamer.stop_streaming(instance.id)
            stream_task.cancel()
    
    except Exception as e:
        logger.error(f"Error in WebSocket streaming: {e}")
        try:
            await websocket.send_json({"error": str(e)})
        except:
            pass
        finally:
            await websocket.close()


@router.get("/health/{run_id}")
async def get_preview_health(run_id: str):
    """
    Get health status of a preview instance
    """
    try:
        instance = preview_manager.get_instance_by_run_id(run_id)
        if not instance:
            raise HTTPException(status_code=404, detail="Preview not found")
        
        health = await preview_manager.get_health_status(instance.id)
        
        return {
            "run_id": run_id,
            "instance_id": instance.id,
            "health": health
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting preview health: {e}")
        raise HTTPException(status_code=500, detail=str(e))
