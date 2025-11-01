
import os
from openai import AsyncOpenAI
from typing import Tuple

class OpenAIService:
    """Service for interacting with OpenAI API"""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set in environment")
        self.client = AsyncOpenAI(api_key=api_key)
    
    async def chat(
        self, 
        message: str, 
        model: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> Tuple[str, int]:
        """
        Send a chat message to OpenAI
        
        Returns:
            Tuple of (response_text, tokens_used)
        """
        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": message}],
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            response_text = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            
            return response_text, tokens_used
            
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")
