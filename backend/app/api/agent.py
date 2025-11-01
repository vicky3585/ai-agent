
import json
import logging
from typing import List, Dict, Any, Optional
from openai import AsyncOpenAI

from app.core.config import settings
from app.tools.tool_registry import ToolRegistry
from app.models.conversation import Message

logger = logging.getLogger(__name__)


class AIAgent:
    """Flying Venture System Agent with OpenAI integration and tool calling"""
    
    def __init__(self):
        """Initialize AI agent"""
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set")
        
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.tool_registry = ToolRegistry()
        self.model = settings.OPENAI_MODEL
        self.temperature = settings.OPENAI_TEMPERATURE
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        
        logger.info(f"Flying Venture System Agent initialized with model: {self.model}")
    
    def _messages_to_openai_format(self, messages: List[Message]) -> List[Dict[str, Any]]:
        """
        Convert database messages to OpenAI format
        
        Args:
            messages: List of Message objects
            
        Returns:
            List of messages in OpenAI format
        """
        openai_messages = []
        
        # Prepend system prompt at the beginning if not already present
        has_system_message = any(msg.role == "system" for msg in messages)
        if not has_system_message:
            openai_messages.append({
                "role": "system",
                "content": settings.SYSTEM_PROMPT
            })
        
        for msg in messages:
            message_dict = {
                "role": msg.role,
                "content": msg.content
            }
            
            # Add tool calls if present
            if msg.tool_calls:
                try:
                    tool_calls = json.loads(msg.tool_calls)
                    message_dict["tool_calls"] = tool_calls
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse tool_calls for message {msg.id}")
            
            # Add tool call ID for tool responses
            if msg.tool_call_id:
                message_dict["tool_call_id"] = msg.tool_call_id
            
            # Add name for tool responses
            if msg.name:
                message_dict["name"] = msg.name
            
            openai_messages.append(message_dict)
        
        return openai_messages
    
    async def chat(
        self,
        messages: List[Message],
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Send chat request to OpenAI with tool calling support
        
        Args:
            messages: List of conversation messages
            stream: Whether to stream the response
            
        Returns:
            Response dictionary with content and tool calls
        """
        try:
            # Convert messages to OpenAI format
            openai_messages = self._messages_to_openai_format(messages)
            
            # Get tools for function calling
            tools = self.tool_registry.get_tools_for_openai()
            
            # Make API call
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                tools=tools if tools else None,
                tool_choice="auto" if tools else None,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=stream
            )
            
            if stream:
                return {"stream": response}
            
            # Extract response
            message = response.choices[0].message
            
            result = {
                "content": message.content or "",
                "role": message.role,
                "tool_calls": None,
                "finish_reason": response.choices[0].finish_reason
            }
            
            # Extract tool calls if present
            if message.tool_calls:
                result["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in message.tool_calls
                ]
            
            return result
            
        except Exception as e:
            logger.error(f"Error in chat: {str(e)}")
            raise
    
    async def execute_tool_calls(
        self,
        tool_calls: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Execute tool calls and return results
        
        Args:
            tool_calls: List of tool calls from OpenAI
            
        Returns:
            List of tool execution results
        """
        results = []
        
        for tool_call in tool_calls:
            try:
                function_name = tool_call["function"]["name"]
                arguments = json.loads(tool_call["function"]["arguments"])
                
                logger.info(f"Executing tool: {function_name} with args: {arguments}")
                
                # Execute tool
                result = await self.tool_registry.execute_tool(function_name, **arguments)
                
                results.append({
                    "tool_call_id": tool_call["id"],
                    "name": function_name,
                    "content": result.output if result.success else f"Error: {result.error}",
                    "success": result.success
                })
                
            except Exception as e:
                logger.error(f"Error executing tool call: {str(e)}")
                results.append({
                    "tool_call_id": tool_call["id"],
                    "name": tool_call["function"]["name"],
                    "content": f"Error: {str(e)}",
                    "success": False
                })
        
        return results
