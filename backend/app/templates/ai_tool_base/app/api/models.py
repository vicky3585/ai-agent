
from fastapi import APIRouter
from typing import List, Dict
import os

router = APIRouter()

@router.get("/models")
async def list_models() -> Dict[str, List[str]]:
    """List available models"""
    
    openai_models = ["gpt-4", "gpt-3.5-turbo"]
    local_models = []
    
    if os.getenv("LOCAL_MODEL_ENABLED", "false").lower() == "true":
        local_model_name = os.getenv("LOCAL_MODEL_NAME", "llama2")
        local_models.append(local_model_name)
    
    return {
        "openai": openai_models,
        "local": local_models
    }

@router.get("/models/status")
async def models_status() -> Dict[str, bool]:
    """Check availability of different model types"""
    
    openai_available = bool(os.getenv("OPENAI_API_KEY"))
    local_available = os.getenv("LOCAL_MODEL_ENABLED", "false").lower() == "true"
    
    return {
        "openai": openai_available,
        "local": local_available
    }
