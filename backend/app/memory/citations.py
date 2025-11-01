
"""
Citation mechanism for FVS-Agent.

Tracks and formats citations from retrieved documents and memory.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Any, Optional
import json


@dataclass
class Citation:
    """Represents a citation from retrieved context."""
    source_table: str
    source_id: int
    content: str
    relevance_score: float
    timestamp: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def to_markdown(self) -> str:
        """Format citation as markdown."""
        time_str = ""
        if self.timestamp:
            time_str = f", {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
        
        return (
            f"**[Source: {self.source_table}/{self.source_id}"
            f"{time_str}, score: {self.relevance_score:.3f}]**"
        )
    
    def to_inline(self) -> str:
        """Format citation for inline use."""
        return (
            f"[{self.source_table}:{self.source_id}, "
            f"score={self.relevance_score:.2f}]"
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'source_table': self.source_table,
            'source_id': self.source_id,
            'content': self.content,
            'relevance_score': self.relevance_score,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'metadata': self.metadata or {}
        }


class CitationManager:
    """
    Manages citations for the agent.
    
    Tracks retrieved documents and formats them for agent use.
    """
    
    def __init__(self):
        """Initialize citation manager."""
        self.citations: List[Citation] = []
        self._citation_index: Dict[str, Citation] = {}
    
    def add_citation(
        self,
        source_table: str,
        source_id: int,
        content: str,
        relevance_score: float,
        timestamp: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Citation:
        """
        Add a citation.
        
        Args:
            source_table: Source table name
            source_id: Source record ID
            content: Citation content
            relevance_score: Relevance score
            timestamp: Timestamp of source
            metadata: Additional metadata
            
        Returns:
            Created citation
        """
        citation = Citation(
            source_table=source_table,
            source_id=source_id,
            content=content,
            relevance_score=relevance_score,
            timestamp=timestamp,
            metadata=metadata
        )
        
        # Create unique key
        key = f"{source_table}:{source_id}"
        
        # Avoid duplicates
        if key not in self._citation_index:
            self.citations.append(citation)
            self._citation_index[key] = citation
        
        return citation
    
    def add_from_search_results(self, search_results: List[Any]) -> List[Citation]:
        """
        Add citations from search results.
        
        Args:
            search_results: List of SearchResult objects
            
        Returns:
            List of created citations
        """
        added = []
        for result in search_results:
            citation = self.add_citation(
                source_table=result.table,
                source_id=result.id,
                content=result.content,
                relevance_score=result.similarity_score,
                timestamp=result.timestamp,
                metadata=result.metadata
            )
            added.append(citation)
        
        return added
    
    def get_citations_by_table(self, table: str) -> List[Citation]:
        """Get citations from a specific table."""
        return [c for c in self.citations if c.source_table == table]
    
    def get_top_citations(self, n: int = 5) -> List[Citation]:
        """Get top N citations by relevance score."""
        sorted_citations = sorted(
            self.citations,
            key=lambda c: c.relevance_score,
            reverse=True
        )
        return sorted_citations[:n]
    
    def format_for_prompt(
        self,
        max_citations: int = 5,
        include_content: bool = True
    ) -> str:
        """
        Format citations for inclusion in agent prompt.
        
        Args:
            max_citations: Maximum number of citations to include
            include_content: Whether to include full content
            
        Returns:
            Formatted string for prompt
        """
        if not self.citations:
            return "No relevant context found in memory."
        
        top_citations = self.get_top_citations(max_citations)
        
        lines = ["## Retrieved Context from Memory\n"]
        
        for i, citation in enumerate(top_citations, 1):
            lines.append(f"### {i}. {citation.to_markdown()}")
            
            if include_content:
                # Truncate long content
                content = citation.content
                if len(content) > 500:
                    content = content[:500] + "..."
                lines.append(f"```\n{content}\n```\n")
            
            if citation.metadata:
                lines.append(f"**Metadata:** {json.dumps(citation.metadata, indent=2)}\n")
        
        return "\n".join(lines)
    
    def format_citation_list(self) -> str:
        """Format all citations as a numbered list."""
        if not self.citations:
            return "No citations."
        
        lines = ["### Citations\n"]
        for i, citation in enumerate(self.citations, 1):
            lines.append(
                f"{i}. {citation.to_inline()} - "
                f"{citation.content[:100]}..."
            )
        
        return "\n".join(lines)
    
    def export_to_dict(self) -> Dict[str, Any]:
        """Export all citations to dictionary."""
        return {
            'total_citations': len(self.citations),
            'citations': [c.to_dict() for c in self.citations]
        }
    
    def export_to_json(self) -> str:
        """Export citations to JSON."""
        return json.dumps(self.export_to_dict(), indent=2)
    
    def clear(self):
        """Clear all citations."""
        self.citations.clear()
        self._citation_index.clear()
