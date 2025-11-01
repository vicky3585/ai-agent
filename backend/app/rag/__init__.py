
"""
RAG (Retrieval Augmented Generation) system for FVS-Agent.

Provides document retrieval and context injection for the agent.
"""

from .retrieve_docs import RetrieveDocsTool

__all__ = ['RetrieveDocsTool']
