

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class RunStatus(str, Enum):
    """Run status enumeration"""
    IDLE = "idle"
    RUNNING = "running" 
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"
    WAITING_APPROVAL = "waiting_approval"


class LogLevel(str, Enum):
    """Log level enumeration"""
    INFO = "info"
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    TOOL = "tool"


class LogMessage(BaseModel):
    """Log message model"""
    id: str
    run_id: str
    level: LogLevel
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None

    class Config:
        use_enum_values = True


class Run(BaseModel):
    """Run model for tracking execution runs"""
    id: str
    prompt: str
    status: RunStatus = RunStatus.IDLE
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    files: Optional[Dict[str, Any]] = None
    
    class Config:
        use_enum_values = True


class FileNode(BaseModel):
    """File tree node model"""
    name: str
    path: str
    type: str  # "file" or "directory"
    size: Optional[int] = None
    modified_at: Optional[datetime] = None
    children: Optional[list] = None  # For directories


class StartRunRequest(BaseModel):
    """Request model for starting a new run"""
    prompt: str
    files: Optional[Dict[str, Any]] = None


class ApprovalRequest(BaseModel):
    """Request model for run approval"""
    approved: bool

