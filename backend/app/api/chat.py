
import json
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.api.agent import AIAgent
from app.db.database import Database
from app.models.conversation import Message
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Global instances
db = Database()
agent = None  # Will be initialized on first use

def get_agent() -> AIAgent:
    """Get or create Flying Venture System agent instance"""
    global agent
    if agent is None:
        agent = AIAgent()
    return agent


class ChatRequest(BaseModel):
    """Chat request model"""
    conversation_id: int
    message: str


class ChatResponse(BaseModel):
    """Chat response model"""
    conversation_id: int
    message: Message
    tool_results: Optional[list] = None


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a chat message and get AI response
    
    This endpoint:
    1. Saves user message to database
    2. Retrieves conversation history
    3. Sends to OpenAI with tool calling
    4. Executes any requested tool calls
    5. Gets final response from AI
    6. Saves assistant response to database
    """
    try:
        # Get agent instance
        agent = get_agent()
        
        # Validate conversation exists
        conversation = db.get_conversation(request.conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Save user message
        user_message = db.add_message(
            conversation_id=request.conversation_id,
            role="user",
            content=request.message
        )
        
        # Get conversation history
        messages = db.get_conversation_messages(request.conversation_id)
        
        # Get AI response
        response = await agent.chat(messages)
        
        # Loop to handle multiple rounds of tool calling
        max_iterations = 10  # Prevent infinite loops
        iteration = 0
        all_tool_results = []
        
        while response.get("tool_calls") and iteration < max_iterations:
            iteration += 1
            logger.info(f"Tool calling iteration {iteration}")
            
            # Save assistant message with tool calls
            assistant_message = db.add_message(
                conversation_id=request.conversation_id,
                role="assistant",
                content=response["content"] or "",
                tool_calls=response["tool_calls"]
            )
            
            # Execute tool calls
            tool_results = await agent.execute_tool_calls(response["tool_calls"])
            all_tool_results.extend(tool_results)
            
            # Save tool results as messages
            for result in tool_results:
                db.add_message(
                    conversation_id=request.conversation_id,
                    role="tool",
                    content=result["content"],
                    tool_call_id=result["tool_call_id"],
                    name=result["name"]
                )
            
            # Get updated messages and request next response
            messages = db.get_conversation_messages(request.conversation_id)
            response = await agent.chat(messages)
        
        # Save final response (without tool calls)
        final_message = db.add_message(
            conversation_id=request.conversation_id,
            role="assistant",
            content=response["content"] or ""
        )
        
        return ChatResponse(
            conversation_id=request.conversation_id,
            message=final_message,
            tool_results=all_tool_results if all_tool_results else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
