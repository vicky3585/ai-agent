
import aiohttp
from typing import Dict, Any
import logging
from urllib.parse import quote_plus

from .base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class WebSearchTool(BaseTool):
    """Tool for web search using DuckDuckGo"""
    
    @property
    def name(self) -> str:
        return "web_search"
    
    @property
    def description(self) -> str:
        return "Search the web for information using DuckDuckGo. Returns relevant search results with titles, URLs, and snippets."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default: 5)",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Execute web search"""
        try:
            query = kwargs.get("query")
            max_results = kwargs.get("max_results", 5)
            
            if not query:
                return ToolResult(
                    success=False,
                    output="",
                    error="Missing required parameter: query"
                )
            
            # Perform search using DuckDuckGo HTML API
            results = await self._search_duckduckgo(query, max_results)
            
            if not results:
                return ToolResult(
                    success=True,
                    output="No results found for the query.",
                    metadata={"count": 0}
                )
            
            # Format results
            output = self._format_results(results)
            
            return ToolResult(
                success=True,
                output=output,
                metadata={"count": len(results), "query": query}
            )
            
        except Exception as e:
            logger.error(f"Web search tool error: {str(e)}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    async def _search_duckduckgo(self, query: str, max_results: int) -> list:
        """
        Search using DuckDuckGo Instant Answer API
        
        Args:
            query: Search query
            max_results: Maximum number of results
            
        Returns:
            List of search results
        """
        try:
            url = f"https://api.duckduckgo.com/?q={quote_plus(query)}&format=json&no_html=1&skip_disambig=1"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        results = []
                        
                        # Extract abstract if available
                        if data.get("Abstract"):
                            results.append({
                                "title": data.get("Heading", "Result"),
                                "url": data.get("AbstractURL", ""),
                                "snippet": data.get("Abstract", "")
                            })
                        
                        # Extract related topics
                        for topic in data.get("RelatedTopics", [])[:max_results-1]:
                            if isinstance(topic, dict) and "Text" in topic:
                                results.append({
                                    "title": topic.get("Text", "")[:100],
                                    "url": topic.get("FirstURL", ""),
                                    "snippet": topic.get("Text", "")
                                })
                        
                        return results[:max_results]
                    else:
                        logger.error(f"DuckDuckGo API returned status {response.status}")
                        return []
                        
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            # Return a simple fallback message
            return [{
                "title": "Search Result",
                "url": f"https://duckduckgo.com/?q={quote_plus(query)}",
                "snippet": f"Search for '{query}' on DuckDuckGo"
            }]
    
    def _format_results(self, results: list) -> str:
        """Format search results as readable text"""
        output = []
        for i, result in enumerate(results, 1):
            output.append(f"{i}. {result['title']}")
            if result.get('snippet'):
                output.append(f"   {result['snippet']}")
            if result.get('url'):
                output.append(f"   URL: {result['url']}")
            output.append("")
        
        return "\n".join(output)
