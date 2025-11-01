
"""
retrieve_docs tool for semantic search across README files, API docs, and prior run logs.
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import re
from datetime import datetime

from ..memory.long_term import LongTermMemory, SearchResult
from ..memory.citations import CitationManager, Citation


class RetrieveDocsTool:
    """
    Tool for retrieving relevant documents using semantic search.
    
    Searches across:
    - Long-term memory (events, code_chunks, decisions)
    - README files
    - API documentation
    - Prior run logs
    """
    
    def __init__(
        self,
        long_term_memory: LongTermMemory,
        docs_paths: Optional[List[str]] = None,
        max_results: int = 10
    ):
        """
        Initialize retrieve_docs tool.
        
        Args:
            long_term_memory: Long-term memory instance
            docs_paths: Additional document paths to search
            max_results: Maximum results to return
        """
        self.ltm = long_term_memory
        self.docs_paths = docs_paths or []
        self.max_results = max_results
        
        # Cache for README and doc files
        self._docs_cache: Dict[str, str] = {}
        self._load_documentation()
    
    def _load_documentation(self):
        """Load README and documentation files into cache."""
        # Common documentation file patterns
        doc_patterns = [
            'README.md',
            'README.txt',
            'ARCHITECTURE.md',
            'API.md',
            'DOCS.md',
            '*.md'
        ]
        
        # Search in current directory and docs_paths
        search_paths = [Path.cwd()] + [Path(p) for p in self.docs_paths]
        
        for search_path in search_paths:
            if not search_path.exists():
                continue
            
            # Find markdown files
            for pattern in doc_patterns:
                for file_path in search_path.rglob(pattern):
                    if file_path.is_file():
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                                self._docs_cache[str(file_path)] = content
                        except Exception as e:
                            print(f"Error loading {file_path}: {e}")
    
    def _search_documentation(
        self,
        query: str,
        top_k: int = 5
    ) -> List[SearchResult]:
        """
        Search documentation files using keyword matching.
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of search results
        """
        results = []
        query_lower = query.lower()
        query_words = set(re.findall(r'\w+', query_lower))
        
        for file_path, content in self._docs_cache.items():
            content_lower = content.lower()
            
            # Calculate relevance score based on keyword matches
            matches = sum(1 for word in query_words if word in content_lower)
            
            if matches > 0:
                # Calculate normalized score
                score = matches / len(query_words)
                
                # Extract relevant snippet
                snippet = self._extract_snippet(content, query, max_length=500)
                
                results.append(SearchResult(
                    table='documentation',
                    id=hash(file_path) % 1000000,
                    content=snippet,
                    metadata={
                        'file_path': file_path,
                        'full_content_length': len(content),
                        'match_count': matches
                    },
                    timestamp=None,
                    similarity_score=score
                ))
        
        # Sort by relevance score
        results.sort(key=lambda x: x.similarity_score, reverse=True)
        
        return results[:top_k]
    
    def _extract_snippet(
        self,
        content: str,
        query: str,
        max_length: int = 500
    ) -> str:
        """
        Extract relevant snippet from content.
        
        Args:
            content: Full content
            query: Search query
            max_length: Maximum snippet length
            
        Returns:
            Relevant snippet
        """
        query_lower = query.lower()
        content_lower = content.lower()
        
        # Find first occurrence of any query word
        best_pos = -1
        for word in re.findall(r'\w+', query_lower):
            pos = content_lower.find(word)
            if pos != -1 and (best_pos == -1 or pos < best_pos):
                best_pos = pos
        
        if best_pos == -1:
            # No match found, return beginning
            return content[:max_length] + "..." if len(content) > max_length else content
        
        # Extract snippet around the match
        start = max(0, best_pos - max_length // 2)
        end = min(len(content), best_pos + max_length // 2)
        
        snippet = content[start:end]
        
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."
        
        return snippet
    
    def retrieve(
        self,
        query: str,
        search_memory: bool = True,
        search_docs: bool = True,
        memory_tables: Optional[List[str]] = None,
        top_k: int = None,
        similarity_threshold: float = 0.5
    ) -> Dict[str, Any]:
        """
        Retrieve relevant documents based on query.
        
        Args:
            query: Search query
            search_memory: Whether to search long-term memory
            search_docs: Whether to search documentation
            memory_tables: Specific memory tables to search
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score
            
        Returns:
            Dictionary with results and citations
        """
        top_k = top_k or self.max_results
        all_results = []
        
        # Search long-term memory
        if search_memory:
            memory_results = self.ltm.semantic_search(
                query=query,
                tables=memory_tables,
                top_k=top_k,
                similarity_threshold=similarity_threshold
            )
            all_results.extend(memory_results)
        
        # Search documentation
        if search_docs:
            doc_results = self._search_documentation(query, top_k=top_k)
            all_results.extend(doc_results)
        
        # Sort by relevance score
        all_results.sort(key=lambda x: x.similarity_score, reverse=True)
        
        # Limit results
        top_results = all_results[:top_k]
        
        # Create citations
        citation_manager = CitationManager()
        citations = citation_manager.add_from_search_results(top_results)
        
        return {
            'query': query,
            'total_results': len(top_results),
            'results': [r.to_dict() for r in top_results],
            'citations': [c.to_dict() for c in citations],
            'formatted_context': citation_manager.format_for_prompt(
                max_citations=top_k,
                include_content=True
            )
        }
    
    def retrieve_similar_errors(
        self,
        error_message: str,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Retrieve similar past errors and their solutions.
        
        Args:
            error_message: Error message to search for
            top_k: Number of results
            
        Returns:
            Dictionary with results
        """
        # Search specifically in events with error type
        results = self.ltm.semantic_search(
            query=f"error: {error_message}",
            tables=['events', 'decisions'],
            top_k=top_k,
            similarity_threshold=0.3
        )
        
        # Filter for error-related events
        error_results = [
            r for r in results
            if 'error' in r.metadata.get('event_type', '').lower() or
               'error' in r.content.lower()
        ]
        
        citation_manager = CitationManager()
        citations = citation_manager.add_from_search_results(error_results)
        
        return {
            'error_query': error_message,
            'similar_errors_found': len(error_results),
            'results': [r.to_dict() for r in error_results],
            'citations': [c.to_dict() for c in citations],
            'formatted_context': citation_manager.format_for_prompt(
                max_citations=top_k,
                include_content=True
            )
        }
    
    def retrieve_code_examples(
        self,
        description: str,
        language: Optional[str] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Retrieve relevant code examples.
        
        Args:
            description: Description of code needed
            language: Programming language filter
            top_k: Number of results
            
        Returns:
            Dictionary with code examples
        """
        results = self.ltm.semantic_search(
            query=description,
            tables=['code_chunks'],
            top_k=top_k * 2,  # Get more initially
            similarity_threshold=0.4
        )
        
        # Filter by language if specified
        if language:
            results = [
                r for r in results
                if r.metadata.get('language', '').lower() == language.lower()
            ]
        
        # Limit to top_k
        results = results[:top_k]
        
        citation_manager = CitationManager()
        citations = citation_manager.add_from_search_results(results)
        
        return {
            'query': description,
            'language_filter': language,
            'examples_found': len(results),
            'results': [r.to_dict() for r in results],
            'citations': [c.to_dict() for c in citations],
            'formatted_context': citation_manager.format_for_prompt(
                max_citations=top_k,
                include_content=True
            )
        }
    
    def retrieve_past_decisions(
        self,
        context: str,
        decision_type: Optional[str] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Retrieve similar past decisions.
        
        Args:
            context: Decision context
            decision_type: Type of decision to filter
            top_k: Number of results
            
        Returns:
            Dictionary with past decisions
        """
        results = self.ltm.semantic_search(
            query=context,
            tables=['decisions'],
            top_k=top_k * 2,
            similarity_threshold=0.4
        )
        
        # Filter by decision type if specified
        if decision_type:
            results = [
                r for r in results
                if r.metadata.get('decision_type') == decision_type
            ]
        
        # Limit to top_k
        results = results[:top_k]
        
        citation_manager = CitationManager()
        citations = citation_manager.add_from_search_results(results)
        
        return {
            'query': context,
            'decision_type_filter': decision_type,
            'decisions_found': len(results),
            'results': [r.to_dict() for r in results],
            'citations': [c.to_dict() for c in citations],
            'formatted_context': citation_manager.format_for_prompt(
                max_citations=top_k,
                include_content=True
            )
        }
    
    def get_tool_description(self) -> Dict[str, Any]:
        """Get tool description for agent."""
        return {
            'name': 'retrieve_docs',
            'description': (
                'Retrieve relevant documents, code examples, past decisions, '
                'and error solutions from memory and documentation using semantic search.'
            ),
            'parameters': {
                'query': {
                    'type': 'string',
                    'description': 'Search query describing what information you need'
                },
                'search_memory': {
                    'type': 'boolean',
                    'description': 'Whether to search long-term memory (default: true)',
                    'default': True
                },
                'search_docs': {
                    'type': 'boolean',
                    'description': 'Whether to search documentation files (default: true)',
                    'default': True
                },
                'top_k': {
                    'type': 'integer',
                    'description': 'Number of results to return (default: 10)',
                    'default': 10
                }
            },
            'returns': 'Dictionary with search results, citations, and formatted context'
        }
