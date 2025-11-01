"""Phase 5: Deployment API Endpoints"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path

from app.deployment.deployment_manager import deployment_manager
from app.db.phase5_db import phase5_db

router = APIRouter(prefix="/api/phase5/deployment", tags=["phase5-deployment"])


class DeploymentRequest(BaseModel):
    """Deployment request model"""
    run_id: str
    workspace_path: str
    environment: str = "staging"
    metadata: Optional[Dict[str, Any]] = None


class ApprovalResponse(BaseModel):
    """Approval response model"""
    approval_id: str
    approved: bool
    responded_by: str
    notes: Optional[str] = None


class RollbackRequest(BaseModel):
    """Rollback request model"""
    deployment_id: str
    script_id: str
    reason: str


@router.post("/request")
async def request_deployment(request: DeploymentRequest):
    """Request deployment with approval"""
    
    try:
        workspace_path = Path(request.workspace_path)
        
        if not workspace_path.exists():
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        result = await deployment_manager.request_deployment(
            run_id=request.run_id,
            workspace_path=workspace_path,
            environment=request.environment,
            metadata=request.metadata
        )
        
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('error'))
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/approve")
async def approve_deployment(response: ApprovalResponse, background_tasks: BackgroundTasks):
    """Approve or reject deployment"""
    
    try:
        result = await deployment_manager.approve_deployment(
            approval_id=response.approval_id,
            approved_by=response.responded_by,
            notes=response.notes
        )
        
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('error'))
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{deployment_id}")
async def get_deployment_status(deployment_id: str):
    """Get deployment status"""
    
    status = deployment_manager.get_deployment_status(deployment_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    return status


@router.get("/approvals/pending")
async def get_pending_approvals(run_id: Optional[str] = None):
    """Get pending deployment approvals"""
    
    approvals = phase5_db.get_pending_approvals(run_id)
    
    return {
        'success': True,
        'approvals': approvals,
        'count': len(approvals)
    }


@router.post("/rollback")
async def execute_rollback(request: RollbackRequest):
    """Execute deployment rollback"""
    
    try:
        result = await deployment_manager.execute_rollback(
            deployment_id=request.deployment_id,
            script_id=request.script_id,
            reason=request.reason
        )
        
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('error'))
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health/{deployment_id}")
async def get_health_status(deployment_id: str, limit: int = 10):
    """Get deployment health check history"""
    
    health_checks = phase5_db.get_recent_health_checks(deployment_id, limit)
    
    if not health_checks:
        raise HTTPException(status_code=404, detail="No health checks found")
    
    # Calculate health summary
    healthy_count = sum(1 for check in health_checks if check['status'] == 'healthy')
    health_percentage = (healthy_count / len(health_checks)) * 100
    
    return {
        'success': True,
        'deployment_id': deployment_id,
        'latest_check': health_checks[0] if health_checks else None,
        'health_percentage': health_percentage,
        'healthy_count': healthy_count,
        'total_checks': len(health_checks),
        'checks': health_checks
    }


@router.get("/list")
async def list_deployments(run_id: Optional[str] = None, limit: int = 50):
    """List deployments"""
    
    # For now, return from in-memory store
    # In production, this would query the database
    deployments = list(deployment_manager.deployments.values())
    
    if run_id:
        deployments = [d for d in deployments if d['run_id'] == run_id]
    
    deployments.sort(key=lambda x: x['created_at'], reverse=True)
    deployments = deployments[:limit]
    
    return {
        'success': True,
        'deployments': deployments,
        'count': len(deployments)
    }


@router.get("/rollback-script/{script_id}")
async def get_rollback_script(script_id: str):
    """Get rollback script details"""
    
    script = phase5_db.get_rollback_script(script_id)
    
    if not script:
        raise HTTPException(status_code=404, detail="Rollback script not found")
    
    return {
        'success': True,
        'script': script
    }


@router.get("/{deployment_id}/full")
async def get_deployment_details(deployment_id: str):
    """Get full deployment details including approvals and health checks"""
    
    # Get deployment
    deployment = deployment_manager.get_deployment_status(deployment_id)
    
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    # Get approvals
    approvals = phase5_db.get_pending_approvals(deployment.get('run_id'))
    
    # Get health checks
    health_checks = phase5_db.get_recent_health_checks(deployment_id, limit=10)
    
    # Get rollback script if available
    rollback_script = None
    if deployment.get('rollback_script_id'):
        rollback_script = phase5_db.get_rollback_script(deployment['rollback_script_id'])
    
    return {
        'success': True,
        'deployment': deployment,
        'approvals': approvals,
        'health_checks': health_checks,
        'rollback_script': rollback_script
    }
