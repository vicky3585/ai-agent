
"""Preview Tool - Create and manage preview instances from the agent"""

import logging
from typing import Dict, Any
from pathlib import Path

from .base import BaseTool, ToolResult
from app.preview import PreviewManager, PreviewService

logger = logging.getLogger(__name__)


class PreviewTool(BaseTool):
    """Tool for managing preview instances"""
    
    def __init__(self, workspace_path: str, preview_manager: PreviewManager):
        """
        Initialize Preview tool
        
        Args:
            workspace_path: Path to workspace directory
            preview_manager: Preview manager instance
        """
        self.workspace_path = Path(workspace_path)
        self.preview_manager = preview_manager
        self.preview_service = PreviewService(preview_manager)
        logger.info(f"Preview tool initialized for {workspace_path}")
    
    @property
    def name(self) -> str:
        return "preview"
    
    @property
    def description(self) -> str:
        return "Create, start, stop, and manage preview instances of the application"
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["start", "stop", "restart", "status", "logs", "health"],
                    "description": "Preview operation to perform"
                },
                "run_id": {
                    "type": "string",
                    "description": "Run ID for the preview instance"
                },
                "tail": {
                    "type": "integer",
                    "description": "Number of log lines to retrieve (for logs operation)",
                    "default": 50
                }
            },
            "required": ["operation", "run_id"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Execute preview operation"""
        operation = kwargs.get("operation")
        run_id = kwargs.get("run_id")
        tail = kwargs.get("tail", 50)
        
        try:
            if operation == "start":
                return await self._start_preview(run_id)
            
            elif operation == "stop":
                return await self._stop_preview(run_id)
            
            elif operation == "restart":
                return await self._restart_preview(run_id)
            
            elif operation == "status":
                return await self._get_status(run_id)
            
            elif operation == "logs":
                return await self._get_logs(run_id, tail)
            
            elif operation == "health":
                return await self._get_health(run_id)
            
            else:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Unknown operation: {operation}"
                )
        
        except Exception as e:
            logger.error(f"Preview tool error: {e}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    async def _start_preview(self, run_id: str) -> ToolResult:
        """Start a preview instance"""
        logger.info(f"Starting preview for {run_id}")
        
        result = await self.preview_service.create_and_start(
            run_id,
            str(self.workspace_path)
        )
        
        if result["success"]:
            instance = result["instance"]
            output = f"✅ Preview Started!\n\n"
            output += f"  🌐 URL: {instance['preview_url']}\n"
            output += f"  📦 Container: {instance['container_name']}\n"
            output += f"  🔌 Port: {instance['port']}\n"
            output += f"  📂 App Type: {instance['metadata'].get('app_type', 'unknown')}\n\n"
            output += f"The application is now running and accessible at {instance['preview_url']}\n"
            
            return ToolResult(
                success=True,
                output=output,
                metadata=result
            )
        else:
            return ToolResult(
                success=False,
                output="Failed to start preview",
                error=result.get("error", "Unknown error")
            )
    
    async def _stop_preview(self, run_id: str) -> ToolResult:
        """Stop a preview instance"""
        logger.info(f"Stopping preview for {run_id}")
        
        result = await self.preview_service.stop(run_id)
        
        if result["success"]:
            return ToolResult(
                success=True,
                output="✅ Preview stopped successfully"
            )
        else:
            return ToolResult(
                success=False,
                output="Failed to stop preview",
                error=result.get("error", "Unknown error")
            )
    
    async def _restart_preview(self, run_id: str) -> ToolResult:
        """Restart a preview instance"""
        logger.info(f"Restarting preview for {run_id}")
        
        result = await self.preview_service.restart(run_id)
        
        if result["success"]:
            instance = result["instance"]
            output = f"✅ Preview Restarted!\n"
            output += f"  URL: {instance['preview_url']}\n"
            
            return ToolResult(
                success=True,
                output=output,
                metadata=result
            )
        else:
            return ToolResult(
                success=False,
                output="Failed to restart preview",
                error=result.get("error", "Unknown error")
            )
    
    async def _get_status(self, run_id: str) -> ToolResult:
        """Get preview status"""
        result = await self.preview_service.get_status(run_id)
        
        if not result["exists"]:
            return ToolResult(
                success=False,
                output="No preview instance found for this run"
            )
        
        instance = result["instance"]
        health = result["health"]
        
        output = f"Preview Status:\n"
        output += f"  Status: {instance['status']}\n"
        output += f"  URL: {instance['preview_url']}\n"
        output += f"  Health: {'✅ Healthy' if health['healthy'] else '❌ Unhealthy'}\n"
        
        if health.get('uptime'):
            output += f"  Uptime: {health['uptime']:.0f}s\n"
        
        if not health['healthy']:
            output += f"  Reason: {health['reason']}\n"
        
        return ToolResult(
            success=health['healthy'],
            output=output,
            metadata=result
        )
    
    async def _get_logs(self, run_id: str, tail: int) -> ToolResult:
        """Get preview logs"""
        result = await self.preview_service.get_logs(run_id, tail)
        
        if not result["success"]:
            return ToolResult(
                success=False,
                output="Failed to get logs",
                error=result.get("error", "Unknown error")
            )
        
        logs = result["logs"]
        
        output = f"Preview Logs (last {len(logs)} lines):\n"
        output += "=" * 60 + "\n"
        
        if logs:
            output += "\n".join(logs)
        else:
            output += "(No logs yet)"
        
        output += "\n" + "=" * 60
        
        return ToolResult(
            success=True,
            output=output,
            metadata={"total_lines": len(logs)}
        )
    
    async def _get_health(self, run_id: str) -> ToolResult:
        """Get preview health"""
        instance = self.preview_manager.get_instance_by_run_id(run_id)
        
        if not instance:
            return ToolResult(
                success=False,
                output="No preview instance found"
            )
        
        health = await self.preview_manager.get_health_status(instance.id)
        
        output = f"Preview Health Check:\n"
        output += f"  Status: {'✅ Healthy' if health['healthy'] else '❌ Unhealthy'}\n"
        
        if health.get('uptime'):
            output += f"  Uptime: {health['uptime']:.0f}s\n"
        
        if not health['healthy']:
            output += f"  Issue: {health['reason']}\n"
        
        return ToolResult(
            success=health['healthy'],
            output=output,
            metadata=health
        )
