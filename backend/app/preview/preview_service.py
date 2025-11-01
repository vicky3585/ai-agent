
"""Preview Service - High-level preview operations"""

import logging
from typing import Optional, Dict, Any
from pathlib import Path

from .preview_manager import PreviewManager, PreviewInstance, PreviewStatus

logger = logging.getLogger(__name__)


class PreviewService:
    """High-level preview service"""
    
    def __init__(self, preview_manager: PreviewManager):
        """
        Initialize preview service
        
        Args:
            preview_manager: Preview manager instance
        """
        self.manager = preview_manager
    
    async def create_and_start(
        self,
        run_id: str,
        workspace_path: str
    ) -> Dict[str, Any]:
        """
        Create and start a preview instance
        
        Args:
            run_id: Run ID
            workspace_path: Workspace path
            
        Returns:
            Result dictionary with instance details
        """
        try:
            # Check if preview already exists for this run
            existing = self.manager.get_instance_by_run_id(run_id)
            if existing:
                if existing.status == PreviewStatus.RUNNING:
                    logger.info(f"Preview already running for run {run_id}")
                    return {
                        "success": True,
                        "action": "existing",
                        "instance": existing.to_dict()
                    }
                else:
                    # Clean up old instance
                    await self.manager.cleanup_instance(existing.id)
            
            # Create new instance
            instance = await self.manager.create_preview(run_id, workspace_path)
            
            # Start it
            started = await self.manager.start_preview(instance.id)
            
            if started:
                logger.info(f"✅ Preview started for run {run_id}: {instance.preview_url}")
                return {
                    "success": True,
                    "action": "created",
                    "instance": instance.to_dict(),
                    "preview_url": instance.preview_url
                }
            else:
                return {
                    "success": False,
                    "error": instance.error or "Failed to start preview",
                    "instance": instance.to_dict()
                }
        
        except Exception as e:
            logger.error(f"Error creating preview for run {run_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def stop(self, run_id: str) -> Dict[str, Any]:
        """
        Stop preview for a run
        
        Args:
            run_id: Run ID
            
        Returns:
            Result dictionary
        """
        instance = self.manager.get_instance_by_run_id(run_id)
        if not instance:
            return {
                "success": False,
                "error": "No preview found for this run"
            }
        
        stopped = await self.manager.stop_preview(instance.id)
        
        return {
            "success": stopped,
            "instance_id": instance.id
        }
    
    async def get_status(self, run_id: str) -> Dict[str, Any]:
        """
        Get preview status for a run
        
        Args:
            run_id: Run ID
            
        Returns:
            Status dictionary
        """
        instance = self.manager.get_instance_by_run_id(run_id)
        if not instance:
            return {
                "exists": False,
                "status": "not_found"
            }
        
        health = await self.manager.get_health_status(instance.id)
        
        return {
            "exists": True,
            "instance": instance.to_dict(),
            "health": health
        }
    
    async def get_logs(self, run_id: str, tail: int = 100) -> Dict[str, Any]:
        """
        Get preview logs for a run
        
        Args:
            run_id: Run ID
            tail: Number of lines to return
            
        Returns:
            Logs dictionary
        """
        instance = self.manager.get_instance_by_run_id(run_id)
        if not instance:
            return {
                "success": False,
                "error": "No preview found for this run"
            }
        
        logs = await self.manager.get_logs(instance.id, tail)
        
        return {
            "success": True,
            "logs": logs,
            "total_lines": len(logs)
        }
    
    async def restart(self, run_id: str) -> Dict[str, Any]:
        """
        Restart a preview instance
        
        Args:
            run_id: Run ID
            
        Returns:
            Result dictionary
        """
        instance = self.manager.get_instance_by_run_id(run_id)
        if not instance:
            return {
                "success": False,
                "error": "No preview found for this run"
            }
        
        # Stop
        await self.manager.stop_preview(instance.id)
        
        # Start again
        started = await self.manager.start_preview(instance.id)
        
        return {
            "success": started,
            "instance": instance.to_dict()
        }
    
    def list_all(self) -> Dict[str, Any]:
        """
        List all preview instances
        
        Returns:
            Dictionary with all instances
        """
        instances = self.manager.list_instances()
        
        return {
            "total": len(instances),
            "instances": [inst.to_dict() for inst in instances]
        }
