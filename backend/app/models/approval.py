"""Approval models for database persistence"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class ApprovalStatus(str, Enum):
    """Approval request status"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ApprovalModel(BaseModel):
    """Approval request model for database"""
    id: str
    run_id: str
    operation: str
    description: str
    details: Dict[str, Any] = Field(default_factory=dict)
    status: ApprovalStatus = ApprovalStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    
    class Config:
        use_enum_values = True


class ApprovalRequestModel(BaseModel):
    """Request model for creating approval"""
    operation: str
    description: str
    details: Dict[str, Any] = Field(default_factory=dict)
    timeout: Optional[int] = 300  # 5 minutes default


class ApprovalResponseModel(BaseModel):
    """Request model for approving/rejecting"""
    approved: bool
    approved_by: Optional[str] = "user"


class ApprovalListResponse(BaseModel):
    """Response model for listing approvals"""
    approvals: list
    total: int
    pending: int
