"""API routes for approval operations"""

from fastapi import APIRouter, HTTPException
from typing import Optional
import logging

from app.models.approval import (
    ApprovalModel,
    ApprovalResponseModel,
    ApprovalListResponse,
    ApprovalStatus
)
from app.tools.approval_gate_tool import approval_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


@router.get("/", response_model=ApprovalListResponse)
async def list_approvals(
    run_id: Optional[str] = None,
    status: Optional[str] = None
):
    """
    List all approval requests, optionally filtered by run_id and/or status
    """
    try:
        # Get all requests
        if status == "pending":
            requests = approval_manager.get_pending_requests(run_id)
        else:
            requests = approval_manager.get_all_requests(run_id)
        
        # Filter by status if specified
        if status and status != "pending":
            try:
                status_enum = ApprovalStatus(status)
                requests = [req for req in requests if req.status == status_enum]
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        
        # Convert to response format
        approvals = [req.to_dict() for req in requests]
        
        # Sort by created_at (newest first)
        approvals.sort(key=lambda x: x["created_at"], reverse=True)
        
        pending_count = sum(1 for req in requests if req.status == ApprovalStatus.PENDING)
        
        return ApprovalListResponse(
            approvals=approvals,
            total=len(approvals),
            pending=pending_count
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing approvals: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{approval_id}")
async def get_approval(approval_id: str):
    """
    Get a specific approval request by ID
    """
    try:
        request = approval_manager.get_request(approval_id)
        
        if not request:
            raise HTTPException(status_code=404, detail="Approval request not found")
        
        return request.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting approval: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{approval_id}/respond")
async def respond_to_approval(
    approval_id: str,
    response: ApprovalResponseModel
):
    """
    Approve or reject an approval request
    """
    try:
        request = approval_manager.get_request(approval_id)
        
        if not request:
            raise HTTPException(status_code=404, detail="Approval request not found")
        
        if request.status != ApprovalStatus.PENDING:
            raise HTTPException(
                status_code=400,
                detail=f"Approval request already {request.status.value}"
            )
        
        # Approve or reject
        if response.approved:
            approval_manager.approve_request(approval_id, response.approved_by)
            logger.info(f"Approval {approval_id} approved by {response.approved_by}")
        else:
            approval_manager.reject_request(approval_id, response.approved_by)
            logger.info(f"Approval {approval_id} rejected by {response.approved_by}")
        
        return request.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error responding to approval: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{approval_id}")
async def cancel_approval(approval_id: str):
    """
    Cancel a pending approval request
    """
    try:
        request = approval_manager.get_request(approval_id)
        
        if not request:
            raise HTTPException(status_code=404, detail="Approval request not found")
        
        if request.status != ApprovalStatus.PENDING:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot cancel approval that is {request.status.value}"
            )
        
        # Reject the request
        approval_manager.reject_request(approval_id, "system")
        
        return {"message": "Approval request cancelled", "id": approval_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling approval: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/run/{run_id}/pending")
async def get_pending_approvals_for_run(run_id: str):
    """
    Get all pending approval requests for a specific run
    """
    try:
        requests = approval_manager.get_pending_requests(run_id)
        approvals = [req.to_dict() for req in requests]
        
        return {
            "run_id": run_id,
            "approvals": approvals,
            "count": len(approvals)
        }
        
    except Exception as e:
        logger.error(f"Error getting pending approvals for run: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cleanup")
async def cleanup_old_approvals(max_age_hours: int = 24):
    """
    Clean up old resolved approval requests
    """
    try:
        approval_manager.cleanup_old_requests(max_age_hours)
        return {"message": f"Cleaned up approvals older than {max_age_hours} hours"}
        
    except Exception as e:
        logger.error(f"Error cleaning up approvals: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
