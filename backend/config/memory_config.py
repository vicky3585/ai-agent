
"""
Configuration for FVS-Agent memory system.

Centralized configuration for short-term and long-term memory settings.
"""

import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


@dataclass
class PostgresConfig:
    """PostgreSQL database configuration."""
    host: str = os.getenv('POSTGRES_HOST', 'localhost')
    port: int = int(os.getenv('POSTGRES_PORT', '5432'))
    database: str = os.getenv('POSTGRES_DB', 'fvs_agent')
    user: str = os.getenv('POSTGRES_USER', 'postgres')
    password: str = os.getenv('POSTGRES_PASSWORD', '')
    pool_size: int = int(os.getenv('POSTGRES_POOL_SIZE', '5'))
    
    def get_connection_string(self) -> str:
        """Get PostgreSQL connection string."""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


@dataclass
class MemoryConfig:
    """Memory system configuration."""
    
    # Short-term memory settings
    enable_short_term: bool = os.getenv('ENABLE_SHORT_TERM_MEMORY', 'true').lower() == 'true'
    export_session_logs: bool = os.getenv('EXPORT_SESSION_LOGS', 'true').lower() == 'true'
    session_log_dir: str = os.getenv('SESSION_LOG_DIR', 'logs/sessions')
    
    # Long-term memory settings
    enable_long_term: bool = os.getenv('ENABLE_LONG_TERM_MEMORY', 'true').lower() == 'true'
    retention_days_events: int = int(os.getenv('MEMORY_RETENTION_DAYS', '90'))
    retention_days_decisions: int = int(os.getenv('DECISION_RETENTION_DAYS', '90'))
    retention_days_code: int = int(os.getenv('CODE_CHUNK_RETENTION_DAYS', '180'))
    
    # RAG settings
    enable_rag: bool = os.getenv('ENABLE_RAG', 'true').lower() == 'true'
    max_retrieve_results: int = int(os.getenv('MAX_RETRIEVE_RESULTS', '10'))
    similarity_threshold: float = float(os.getenv('SIMILARITY_THRESHOLD', '0.5'))
    enable_citation_tracking: bool = os.getenv('ENABLE_CITATION_TRACKING', 'true').lower() == 'true'
    
    # Embedding settings
    embedding_model: str = os.getenv('EMBEDDING_MODEL', 'text-embedding-ada-002')
    embedding_dimensions: int = int(os.getenv('EMBEDDING_DIMENSIONS', '1536'))
    
    # Database maintenance
    auto_cleanup: bool = os.getenv('AUTO_CLEANUP_MEMORY', 'true').lower() == 'true'
    cleanup_schedule: str = os.getenv('CLEANUP_SCHEDULE', '0 2 * * *')  # Daily at 2 AM
    max_db_size_gb: float = float(os.getenv('MAX_MEMORY_SIZE_GB', '10.0'))
    
    # Documentation paths for RAG
    docs_paths: list = os.getenv('DOCS_PATHS', '').split(',') if os.getenv('DOCS_PATHS') else []
    
    # Performance settings
    batch_insert_size: int = int(os.getenv('BATCH_INSERT_SIZE', '100'))
    enable_caching: bool = os.getenv('ENABLE_MEMORY_CACHING', 'true').lower() == 'true'
    cache_ttl_seconds: int = int(os.getenv('CACHE_TTL_SECONDS', '300'))


@dataclass
class Phase3Config:
    """Complete Phase 3 configuration."""
    postgres: PostgresConfig
    memory: MemoryConfig
    
    @classmethod
    def from_env(cls) -> 'Phase3Config':
        """Create configuration from environment variables."""
        return cls(
            postgres=PostgresConfig(),
            memory=MemoryConfig()
        )
    
    def validate(self) -> bool:
        """Validate configuration."""
        errors = []
        
        # Validate PostgreSQL config
        if not self.postgres.host:
            errors.append("POSTGRES_HOST is required")
        if not self.postgres.database:
            errors.append("POSTGRES_DB is required")
        if not self.postgres.user:
            errors.append("POSTGRES_USER is required")
        
        # Validate memory config
        if self.memory.retention_days_events < 1:
            errors.append("MEMORY_RETENTION_DAYS must be >= 1")
        if self.memory.max_retrieve_results < 1:
            errors.append("MAX_RETRIEVE_RESULTS must be >= 1")
        if not (0 <= self.memory.similarity_threshold <= 1):
            errors.append("SIMILARITY_THRESHOLD must be between 0 and 1")
        
        if errors:
            print("Configuration validation errors:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        return True
    
    def get_summary(self) -> dict:
        """Get configuration summary."""
        return {
            'postgres': {
                'host': self.postgres.host,
                'port': self.postgres.port,
                'database': self.postgres.database,
                'pool_size': self.postgres.pool_size,
            },
            'memory': {
                'short_term_enabled': self.memory.enable_short_term,
                'long_term_enabled': self.memory.enable_long_term,
                'rag_enabled': self.memory.enable_rag,
                'retention_days': self.memory.retention_days_events,
                'max_retrieve_results': self.memory.max_retrieve_results,
                'similarity_threshold': self.memory.similarity_threshold,
            }
        }


# Global configuration instance
config = Phase3Config.from_env()
