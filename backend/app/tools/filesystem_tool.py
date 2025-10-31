
import os
import json
from pathlib import Path
from typing import Dict, Any
import logging

from .base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class FileSystemTool(BaseTool):
    """Tool for file system operations"""
    
    def __init__(self, base_dir: str = "/tmp/agent_files"):
        """
        Initialize filesystem tool
        
        Args:
            base_dir: Base directory for file operations (sandboxed)
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
    
    @property
    def name(self) -> str:
        return "filesystem"
    
    @property
    def description(self) -> str:
        return "Perform file system operations like reading, writing, listing, and deleting files. All operations are sandboxed to a specific directory."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["read", "write", "list", "delete", "mkdir"],
                    "description": "The file system operation to perform"
                },
                "path": {
                    "type": "string",
                    "description": "The file or directory path (relative to sandbox)"
                },
                "content": {
                    "type": "string",
                    "description": "Content to write (only for write operation)"
                }
            },
            "required": ["operation", "path"]
        }
    
    def _get_safe_path(self, path: str) -> Path:
        """
        Get safe path within sandbox
        
        Args:
            path: Relative path
            
        Returns:
            Absolute path within sandbox
            
        Raises:
            ValueError: If path tries to escape sandbox
        """
        full_path = (self.base_dir / path).resolve()
        
        # Ensure path is within sandbox
        if not str(full_path).startswith(str(self.base_dir)):
            raise ValueError(f"Path {path} is outside sandbox directory")
        
        return full_path
    
    async def execute(self, **kwargs) -> ToolResult:
        """Execute file system operation"""
        try:
            operation = kwargs.get("operation")
            path = kwargs.get("path")
            content = kwargs.get("content")
            
            if not operation or not path:
                return ToolResult(
                    success=False,
                    output="",
                    error="Missing required parameters: operation and path"
                )
            
            safe_path = self._get_safe_path(path)
            
            if operation == "read":
                return await self._read_file(safe_path)
            elif operation == "write":
                return await self._write_file(safe_path, content)
            elif operation == "list":
                return await self._list_directory(safe_path)
            elif operation == "delete":
                return await self._delete_file(safe_path)
            elif operation == "mkdir":
                return await self._make_directory(safe_path)
            else:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Unknown operation: {operation}"
                )
                
        except Exception as e:
            logger.error(f"Filesystem tool error: {str(e)}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    async def _read_file(self, path: Path) -> ToolResult:
        """Read file contents"""
        if not path.exists():
            return ToolResult(
                success=False,
                output="",
                error=f"File not found: {path.name}"
            )
        
        if not path.is_file():
            return ToolResult(
                success=False,
                output="",
                error=f"Path is not a file: {path.name}"
            )
        
        content = path.read_text()
        return ToolResult(
            success=True,
            output=content,
            metadata={"size": len(content), "path": str(path.relative_to(self.base_dir))}
        )
    
    async def _write_file(self, path: Path, content: str) -> ToolResult:
        """Write content to file"""
        if content is None:
            return ToolResult(
                success=False,
                output="",
                error="Content parameter is required for write operation"
            )
        
        # Create parent directories if needed
        path.parent.mkdir(parents=True, exist_ok=True)
        
        path.write_text(content)
        return ToolResult(
            success=True,
            output=f"Successfully wrote {len(content)} characters to {path.name}",
            metadata={"size": len(content), "path": str(path.relative_to(self.base_dir))}
        )
    
    async def _list_directory(self, path: Path) -> ToolResult:
        """List directory contents"""
        if not path.exists():
            return ToolResult(
                success=False,
                output="",
                error=f"Directory not found: {path.name}"
            )
        
        if path.is_file():
            # If it's a file, return info about the file
            return ToolResult(
                success=True,
                output=json.dumps([{
                    "name": path.name,
                    "type": "file",
                    "size": path.stat().st_size
                }], indent=2)
            )
        
        # List directory contents
        items = []
        for item in path.iterdir():
            items.append({
                "name": item.name,
                "type": "directory" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else None
            })
        
        return ToolResult(
            success=True,
            output=json.dumps(items, indent=2),
            metadata={"count": len(items)}
        )
    
    async def _delete_file(self, path: Path) -> ToolResult:
        """Delete file or directory"""
        if not path.exists():
            return ToolResult(
                success=False,
                output="",
                error=f"Path not found: {path.name}"
            )
        
        if path.is_file():
            path.unlink()
            return ToolResult(
                success=True,
                output=f"Successfully deleted file: {path.name}"
            )
        else:
            # For directories, only delete if empty
            if any(path.iterdir()):
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Directory not empty: {path.name}"
                )
            path.rmdir()
            return ToolResult(
                success=True,
                output=f"Successfully deleted directory: {path.name}"
            )
    
    async def _make_directory(self, path: Path) -> ToolResult:
        """Create directory"""
        path.mkdir(parents=True, exist_ok=True)
        return ToolResult(
            success=True,
            output=f"Successfully created directory: {path.name}",
            metadata={"path": str(path.relative_to(self.base_dir))}
        )
