
from typing import Dict, List, Optional
import logging

from .base import BaseTool, ToolResult
from .filesystem_tool import FileSystemTool
from .code_execution_tool import CodeExecutionTool
from .web_search_tool import WebSearchTool
from .git_ops_tool import GitOpsTool
from .template_generator_tool import TemplateGeneratorTool

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registry for managing available tools"""
    
    def __init__(self):
        """Initialize tool registry"""
        self.tools: Dict[str, BaseTool] = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Register default tools"""
        self.register_tool(FileSystemTool())
        self.register_tool(CodeExecutionTool())
        self.register_tool(WebSearchTool())
        self.register_tool(GitOpsTool())
        self.register_tool(TemplateGeneratorTool())
        logger.info("Default tools registered")
    
    def register_tool(self, tool: BaseTool):
        """
        Register a tool
        
        Args:
            tool: Tool instance to register
        """
        self.tools[tool.name] = tool
        logger.info(f"Registered tool: {tool.name}")
    
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """
        Get a tool by name
        
        Args:
            name: Tool name
            
        Returns:
            Tool instance or None if not found
        """
        return self.tools.get(name)
    
    def get_all_tools(self) -> List[BaseTool]:
        """
        Get all registered tools
        
        Returns:
            List of tool instances
        """
        return list(self.tools.values())
    
    def get_tools_for_openai(self) -> List[Dict]:
        """
        Get all tools in OpenAI function calling format
        
        Returns:
            List of tool definitions for OpenAI
        """
        return [tool.to_openai_function() for tool in self.tools.values()]
    
    async def execute_tool(self, name: str, **kwargs) -> ToolResult:
        """
        Execute a tool by name
        
        Args:
            name: Tool name
            **kwargs: Tool parameters
            
        Returns:
            ToolResult object
        """
        tool = self.get_tool(name)
        
        if not tool:
            return ToolResult(
                success=False,
                output="",
                error=f"Tool not found: {name}"
            )
        
        try:
            return await tool.execute(**kwargs)
        except Exception as e:
            logger.error(f"Tool execution error for {name}: {str(e)}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
