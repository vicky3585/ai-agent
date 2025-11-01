
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

from app.services.openai_service import OpenAIService
from app.services.local_model_service import LocalModelService

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    model: str = "gpt-3.5-turbo"
    temperature: float = 0.7
    max_tokens: int = 1000

class ChatResponse(BaseModel):
    response: str
    model: str
    tokens_used: Optional[int] = None

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message to the AI model"""
    
    try:
        # Determine which service to use
        if request.model.startswith("gpt"):
            # Use OpenAI
            openai_service = OpenAIService()
            response, tokens = await openai_service.chat(
                message=request.message,
                model=request.model,
                temperature=request.temperature,
                max_tokens=request.max_tokens
            )
            return ChatResponse(
                response=response,
                model=request.model,
                tokens_used=tokens
            )
        elif request.model == "local":
            # Use local model
            if os.getenv("LOCAL_MODEL_ENABLED", "false").lower() != "true":
                raise HTTPException(status_code=400, detail="Local models not enabled")
            
            local_service = LocalModelService()
            response = await local_service.chat(
                message=request.message,
                temperature=request.temperature,
                max_tokens=request.max_tokens
            )
            return ChatResponse(
                response=response,
                model=os.getenv("LOCAL_MODEL_NAME", "local"),
                tokens_used=None
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unknown model: {request.model}")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
