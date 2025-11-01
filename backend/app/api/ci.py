
"""CI API endpoints"""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.ci import CIConfig, CIRunner
from app.agent.workspace import WorkspaceManager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ci", tags=["ci"])

# Global workspace manager
workspace_manager = WorkspaceManager()


class CIRunRequest(BaseModel):
    """Request to run CI checks"""
    run_id: str
    required_only: bool = False


class CIConfigUpdate(BaseModel):
    """Update CI configuration"""
    check_name: str
    updates: dict


@router.post("/run")
async def run_ci_checks(request: CIRunRequest):
    """
    Run CI checks for a workspace
    """
    try:
        # Get workspace
        workspace_path = workspace_manager.get_workspace(request.run_id)
        if not workspace_path or not workspace_path.exists():
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Load CI config
        ci_config = CIConfig(workspace_path)
        
        # Run CI
        ci_runner = CIRunner(ci_config)
        
        if request.required_only:
            summary = await ci_runner.run_required_checks_only(request.run_id)
        else:
            summary = await ci_runner.run_all_checks(request.run_id)
        
        return {
            "success": True,
            "summary": summary.to_dict()
        }
    
    except Exception as e:
        logger.error(f"Error running CI checks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/config/{run_id}")
async def get_ci_config(run_id: str):
    """
    Get CI configuration for a workspace
    """
    try:
        workspace_path = workspace_manager.get_workspace(run_id)
        if not workspace_path or not workspace_path.exists():
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        ci_config = CIConfig(workspace_path)
        
        return {
            "success": True,
            "config": ci_config.to_dict()
        }
    
    except Exception as e:
        logger.error(f"Error getting CI config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/config/{run_id}/update")
async def update_ci_config(run_id: str, update: CIConfigUpdate):
    """
    Update CI configuration
    """
    try:
        workspace_path = workspace_manager.get_workspace(run_id)
        if not workspace_path or not workspace_path.exists():
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        ci_config = CIConfig(workspace_path)
        success = ci_config.update_check(update.check_name, update.updates)
        
        if not success:
            raise HTTPException(status_code=404, detail="Check not found")
        
        return {
            "success": True,
            "config": ci_config.to_dict()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating CI config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/config/{run_id}/validate")
async def validate_ci_config(run_id: str):
    """
    Validate CI configuration
    """
    try:
        workspace_path = workspace_manager.get_workspace(run_id)
        if not workspace_path or not workspace_path.exists():
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        ci_config = CIConfig(workspace_path)
        issues = ci_config.validate()
        
        return {
            "success": len(issues) == 0,
            "valid": len(issues) == 0,
            "issues": issues
        }
    
    except Exception as e:
        logger.error(f"Error validating CI config: {e}")
        raise HTTPException(status_code=500, detail=str(e))
