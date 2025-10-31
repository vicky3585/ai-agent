
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # API Settings
    API_TITLE: str = "AI Agent Framework"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "A complete AI agent framework with tool calling capabilities"
    
    # Server Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    RELOAD: bool = True
    
    # OpenAI Settings
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_TEMPERATURE: float = 0.7
    OPENAI_MAX_TOKENS: int = 4096
    
    # Database Settings
    DATABASE_PATH: str = "data/agent.db"
    
    # CORS Settings
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:5173", "http://localhost:8080"]
    
    # Tool Settings
    ENABLE_FILE_OPERATIONS: bool = True
    ENABLE_CODE_EXECUTION: bool = True
    ENABLE_WEB_SEARCH: bool = True
    
    # Sandbox Settings for Code Execution
    CODE_EXECUTION_TIMEOUT: int = 30
    SANDBOX_WORKING_DIR: str = "/tmp/agent_sandbox"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
