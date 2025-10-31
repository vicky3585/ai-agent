
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class Message(BaseModel):
    """Message model for storing conversation messages"""
    id: Optional[int] = None
    conversation_id: int
    role: str  # 'user', 'assistant', 'system', 'tool'
    content: str
    tool_calls: Optional[str] = None  # JSON string of tool calls
    tool_call_id: Optional[str] = None
    name: Optional[str] = None  # Tool name for tool responses
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True


class Conversation(BaseModel):
    """Conversation model for storing conversation metadata"""
    id: Optional[int] = None
    title: str = "New Conversation"
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True


class ConversationWithMessages(Conversation):
    """Conversation model with messages included"""
    messages: List[Message] = []
