
import os
import httpx

class LocalModelService:
    """Service for interacting with local models (Ollama)"""
    
    def __init__(self):
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model_name = os.getenv("LOCAL_MODEL_NAME", "llama2")
    
    async def chat(
        self, 
        message: str,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> str:
        """
        Send a chat message to local model
        
        Returns:
            Response text
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model_name,
                        "prompt": message,
                        "stream": False,
                        "options": {
                            "temperature": temperature,
                            "num_predict": max_tokens
                        }
                    },
                    timeout=60.0
                )
                response.raise_for_status()
                data = response.json()
                return data.get("response", "")
                
        except httpx.HTTPError as e:
            raise Exception(f"Local model error: {str(e)}")
        except Exception as e:
            raise Exception(f"Unexpected error: {str(e)}")
