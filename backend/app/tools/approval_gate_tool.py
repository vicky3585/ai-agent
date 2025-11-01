"""Approval gate system for blocking critical operations until approved"""

import asyncio
import logging
import uuid
from typing import Dict, Any, Optional, Callable
from datetime import datetime
from enum import Enum

from .base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class ApprovalStatus(str, Enum):
    """Approval request status"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ApprovalRequest:
    """Represents an approval request"""
    
    def __init__(
        self,
        id: str,
        operation: str,
        description: str,
        details: Dict[str, Any],
        run_id: str
    ):
        self.id = id
        self.operation = operation
        self.description = description
        self.details = details
        self.run_id = run_id
        self.status = ApprovalStatus.PENDING
        self.created_at = datetime.utcnow()
        self.resolved_at: Optional[datetime] = None
        self.resolved_by: Optional[str] = None
        self.response_event = asyncio.Event()
    
    def approve(self, approved_by: str = "user"):
        """Approve the request"""
        self.status = ApprovalStatus.APPROVED
        self.resolved_at = datetime.utcnow()
        self.resolved_by = approved_by
        self.response_event.set()
    
    def reject(self, rejected_by: str = "user"):
        """Reject the request"""
        self.status = ApprovalStatus.REJECTED
        self.resolved_at = datetime.utcnow()
        self.resolved_by = rejected_by
        self.response_event.set()
    
    async def wait_for_response(self, timeout: Optional[float] = None) -> bool:
        """
        Wait for approval/rejection response
        
        Args:
            timeout: Optional timeout in seconds
            
        Returns:
            True if approved, False if rejected or timed out
        """
        try:
            if timeout:
                await asyncio.wait_for(self.response_event.wait(), timeout=timeout)
            else:
                await self.response_event.wait()
            
            return self.status == ApprovalStatus.APPROVED
        except asyncio.TimeoutError:
            self.status = ApprovalStatus.EXPIRED
            return False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "operation": self.operation,
            "description": self.description,
            "details": self.details,
            "run_id": self.run_id,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "resolved_by": self.resolved_by
        }


class ApprovalGateManager:
    """Manages approval requests and gates"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ApprovalGateManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.requests: Dict[str, ApprovalRequest] = {}
        self.approval_callback: Optional[Callable] = None
        self._initialized = True
        logger.info("ApprovalGateManager initialized")
    
    def set_approval_callback(self, callback: Callable):
        """Set callback function to notify UI of new approval requests"""
        self.approval_callback = callback
    
    async def request_approval(
        self,
        operation: str,
        description: str,
        details: Dict[str, Any],
        run_id: str,
        timeout: Optional[float] = None
    ) -> bool:
        """
        Request approval for an operation
        
        Args:
            operation: Operation type (e.g., "push_to_main", "deploy")
            description: Human-readable description
            details: Additional details about the operation
            run_id: Associated run ID
            timeout: Optional timeout in seconds
            
        Returns:
            True if approved, False otherwise
        """
        request_id = str(uuid.uuid4())
        request = ApprovalRequest(
            id=request_id,
            operation=operation,
            description=description,
            details=details,
            run_id=run_id
        )
        
        self.requests[request_id] = request
        
        logger.info(f"Approval request created: {request_id} for operation: {operation}")
        
        # Notify UI via callback
        if self.approval_callback:
            try:
                await self.approval_callback(request)
            except Exception as e:
                logger.error(f"Error in approval callback: {str(e)}")
        
        # Wait for response
        approved = await request.wait_for_response(timeout)
        
        logger.info(f"Approval request {request_id} resolved: {'approved' if approved else 'rejected/expired'}")
        
        return approved
    
    def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        """Get approval request by ID"""
        return self.requests.get(request_id)
    
    def get_pending_requests(self, run_id: Optional[str] = None) -> list:
        """Get all pending approval requests, optionally filtered by run_id"""
        pending = [
            req for req in self.requests.values()
            if req.status == ApprovalStatus.PENDING
        ]
        
        if run_id:
            pending = [req for req in pending if req.run_id == run_id]
        
        return pending
    
    def get_all_requests(self, run_id: Optional[str] = None) -> list:
        """Get all approval requests, optionally filtered by run_id"""
        requests = list(self.requests.values())
        
        if run_id:
            requests = [req for req in requests if req.run_id == run_id]
        
        return requests
    
    def approve_request(self, request_id: str, approved_by: str = "user") -> bool:
        """Approve a request"""
        request = self.get_request(request_id)
        if not request:
            return False
        
        request.approve(approved_by)
        return True
    
    def reject_request(self, request_id: str, rejected_by: str = "user") -> bool:
        """Reject a request"""
        request = self.get_request(request_id)
        if not request:
            return False
        
        request.reject(rejected_by)
        return True
    
    def cleanup_old_requests(self, max_age_hours: int = 24):
        """Remove old resolved requests"""
        now = datetime.utcnow()
        to_remove = []
        
        for request_id, request in self.requests.items():
            if request.status != ApprovalStatus.PENDING and request.resolved_at:
                age_hours = (now - request.resolved_at).total_seconds() / 3600
                if age_hours > max_age_hours:
                    to_remove.append(request_id)
        
        for request_id in to_remove:
            del self.requests[request_id]
        
        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old approval requests")


# Global instance
approval_manager = ApprovalGateManager()


class ApprovalGateTool(BaseTool):
    """Tool for requesting approvals for critical operations"""
    
    def __init__(self, run_id: Optional[str] = None):
        """
        Initialize approval gate tool
        
        Args:
            run_id: Associated run ID
        """
        self.run_id = run_id
    
    @property
    def name(self) -> str:
        return "approval_gate"
    
    @property
    def description(self) -> str:
        return """Request approval for critical operations before executing them.
        Use this before performing operations like:
        - Pushing to main/master branch
        - Running database migrations
        - Deploying to production
        - Deleting important resources
        The agent execution will pause until the user approves or rejects the operation."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "description": "Operation type identifier (e.g., 'push_to_main', 'deploy', 'db_migration')"
                },
                "description": {
                    "type": "string",
                    "description": "Human-readable description of what will be done"
                },
                "details": {
                    "type": "object",
                    "description": "Additional details about the operation",
                    "properties": {
                        "branch": {"type": "string"},
                        "files": {"type": "array", "items": {"type": "string"}},
                        "commands": {"type": "array", "items": {"type": "string"}},
                        "target": {"type": "string"},
                        "risk_level": {"type": "string", "enum": ["low", "medium", "high"]}
                    }
                },
                "timeout": {
                    "type": "number",
                    "description": "Timeout in seconds to wait for approval (default: 300)"
                }
            },
            "required": ["operation", "description"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Request approval and wait for response"""
        try:
            operation = kwargs.get("operation")
            description = kwargs.get("description")
            details = kwargs.get("details", {})
            timeout = kwargs.get("timeout", 300)  # Default 5 minutes
            
            if not operation or not description:
                return ToolResult(
                    success=False,
                    output="",
                    error="Missing required parameters: operation and description"
                )
            
            if not self.run_id:
                return ToolResult(
                    success=False,
                    output="",
                    error="Approval gate tool requires a run_id"
                )
            
            logger.info(f"Requesting approval for operation: {operation}")
            
            # Request approval
            approved = await approval_manager.request_approval(
                operation=operation,
                description=description,
                details=details,
                run_id=self.run_id,
                timeout=timeout
            )
            
            if approved:
                return ToolResult(
                    success=True,
                    output=f"✅ Operation approved: {description}",
                    metadata={
                        "operation": operation,
                        "approved": True
                    }
                )
            else:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"❌ Operation rejected or timed out: {description}",
                    metadata={
                        "operation": operation,
                        "approved": False
                    }
                )
            
        except Exception as e:
            logger.error(f"Approval gate tool error: {str(e)}", exc_info=True)
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )


def check_requires_approval(operation: str, details: Dict[str, Any]) -> bool:
    """
    Check if an operation requires approval
    
    Args:
        operation: Operation type
        details: Operation details
        
    Returns:
        True if approval is required
    """
    # Define operations that require approval
    critical_operations = {
        "push_to_main",
        "push_to_master",
        "deploy",
        "db_migration",
        "delete_resource",
        "production_change"
    }
    
    if operation in critical_operations:
        return True
    
    # Check for pushing to protected branches
    if operation == "git_push":
        branch = details.get("branch", "")
        if branch in ["main", "master", "production"]:
            return True
    
    # Check for deployment operations
    if "deploy" in operation.lower():
        return True
    
    # Check for database operations
    if "migration" in operation.lower() or "database" in operation.lower():
        return True
    
    return False
