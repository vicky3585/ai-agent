
"""Agent-specific tools for the autonomous coding assistant"""

import asyncio
import subprocess
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from app.tools.base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class PlanTaskTool(BaseTool):
    """Tool for planning tasks - analyzes user prompt and creates execution plan"""
    
    @property
    def name(self) -> str:
        return "plan_task"
    
    @property
    def description(self) -> str:
        return """Analyze the user's task and create a detailed step-by-step execution plan.
        This should be called first to understand what needs to be done. 
        The plan should break down the task into actionable steps including:
        - What files need to be created or modified
        - What commands need to be run
        - What tests need to be written
        - Dependencies to install"""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "task_description": {
                    "type": "string",
                    "description": "The user's task/prompt to analyze"
                },
                "plan_steps": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of steps in the execution plan"
                }
            },
            "required": ["task_description", "plan_steps"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Create execution plan"""
        try:
            task_description = kwargs.get("task_description")
            plan_steps = kwargs.get("plan_steps", [])
            
            if not task_description:
                return ToolResult(
                    success=False,
                    output="",
                    error="Missing required parameter: task_description"
                )
            
            # Format the plan
            plan_output = f"📋 **Execution Plan**\n\n"
            plan_output += f"**Task**: {task_description}\n\n"
            plan_output += "**Steps**:\n"
            
            for i, step in enumerate(plan_steps, 1):
                plan_output += f"{i}. {step}\n"
            
            return ToolResult(
                success=True,
                output=plan_output,
                metadata={
                    "task": task_description,
                    "steps": plan_steps,
                    "step_count": len(plan_steps)
                }
            )
            
        except Exception as e:
            logger.error(f"Plan task tool error: {str(e)}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )


class ShellExecTool(BaseTool):
    """Tool for executing shell commands in the workspace"""
    
    def __init__(self, workspace_dir: str, timeout: int = 120):
        """
        Initialize shell execution tool
        
        Args:
            workspace_dir: Working directory for command execution
            timeout: Command timeout in seconds
        """
        self.workspace_dir = Path(workspace_dir)
        self.timeout = timeout
    
    @property
    def name(self) -> str:
        return "shell_exec"
    
    @property
    def description(self) -> str:
        return """Execute shell commands in the workspace directory.
        Use this to run build commands, install dependencies, start services, etc.
        Examples: 'npm install', 'npm run build', 'pip install -r requirements.txt'"""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The shell command to execute"
                },
                "working_dir": {
                    "type": "string",
                    "description": "Working directory relative to workspace (optional)"
                }
            },
            "required": ["command"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Execute shell command"""
        try:
            command = kwargs.get("command")
            working_dir = kwargs.get("working_dir", "")
            
            if not command:
                return ToolResult(
                    success=False,
                    output="",
                    error="Missing required parameter: command"
                )
            
            # Determine working directory
            if working_dir:
                cwd = self.workspace_dir / working_dir
            else:
                cwd = self.workspace_dir
            
            # Ensure working directory exists
            if not cwd.exists():
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Working directory does not exist: {cwd}"
                )
            
            logger.info(f"Executing command: {command} in {cwd}")
            
            # Execute command
            try:
                result = await asyncio.wait_for(
                    self._run_command(command, cwd),
                    timeout=self.timeout
                )
                return result
            except asyncio.TimeoutError:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Command timed out after {self.timeout} seconds"
                )
                
        except Exception as e:
            logger.error(f"Shell exec tool error: {str(e)}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    async def _run_command(self, command: str, cwd: Path) -> ToolResult:
        """Run shell command and capture output"""
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(cwd)
            )
            
            stdout, stderr = await process.communicate()
            
            stdout_text = stdout.decode('utf-8', errors='replace')
            stderr_text = stderr.decode('utf-8', errors='replace')
            
            output = ""
            if stdout_text:
                output += stdout_text
            if stderr_text:
                output += f"\n{stderr_text}"
            
            success = process.returncode == 0
            
            return ToolResult(
                success=success,
                output=output if output else f"Command executed (exit code: {process.returncode})",
                error=None if success else f"Command failed with exit code {process.returncode}",
                metadata={
                    "exit_code": process.returncode,
                    "command": command,
                    "cwd": str(cwd)
                }
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to execute command: {str(e)}"
            )


class TestsRunTool(BaseTool):
    """Tool for running tests (Jest, pytest, etc.)"""
    
    def __init__(self, workspace_dir: str, timeout: int = 180):
        """
        Initialize tests run tool
        
        Args:
            workspace_dir: Working directory for test execution
            timeout: Test timeout in seconds
        """
        self.workspace_dir = Path(workspace_dir)
        self.timeout = timeout
    
    @property
    def name(self) -> str:
        return "tests_run"
    
    @property
    def description(self) -> str:
        return """Run tests in the workspace.
        Automatically detects test framework (Jest, pytest, etc.) and runs appropriate command.
        Use this to verify that code changes work correctly."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "test_command": {
                    "type": "string",
                    "description": "Specific test command to run (e.g., 'npm test', 'pytest'). If not provided, will auto-detect."
                },
                "working_dir": {
                    "type": "string",
                    "description": "Working directory relative to workspace (optional)"
                }
            },
            "required": []
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Run tests"""
        try:
            test_command = kwargs.get("test_command")
            working_dir = kwargs.get("working_dir", "")
            
            # Determine working directory
            if working_dir:
                cwd = self.workspace_dir / working_dir
            else:
                cwd = self.workspace_dir
            
            if not cwd.exists():
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Working directory does not exist: {cwd}"
                )
            
            # Auto-detect test command if not provided
            if not test_command:
                test_command = self._detect_test_command(cwd)
            
            if not test_command:
                return ToolResult(
                    success=False,
                    output="",
                    error="Could not detect test framework. Please provide test_command parameter."
                )
            
            logger.info(f"Running tests: {test_command} in {cwd}")
            
            # Run tests
            try:
                result = await asyncio.wait_for(
                    self._run_tests(test_command, cwd),
                    timeout=self.timeout
                )
                return result
            except asyncio.TimeoutError:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Tests timed out after {self.timeout} seconds"
                )
                
        except Exception as e:
            logger.error(f"Tests run tool error: {str(e)}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    def _detect_test_command(self, cwd: Path) -> Optional[str]:
        """Auto-detect test command based on project files"""
        
        # Check for Node.js/Jest
        package_json = cwd / "package.json"
        if package_json.exists():
            try:
                with open(package_json) as f:
                    data = json.load(f)
                    if "scripts" in data and "test" in data["scripts"]:
                        return "npm test"
            except Exception:
                pass
        
        # Check for Python/pytest
        if (cwd / "pytest.ini").exists() or (cwd / "setup.py").exists():
            return "pytest"
        
        # Check for Python tests directory
        if (cwd / "tests").exists():
            return "pytest"
        
        return None
    
    async def _run_tests(self, command: str, cwd: Path) -> ToolResult:
        """Run test command and capture output"""
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(cwd)
            )
            
            stdout, stderr = await process.communicate()
            
            stdout_text = stdout.decode('utf-8', errors='replace')
            stderr_text = stderr.decode('utf-8', errors='replace')
            
            output = ""
            if stdout_text:
                output += stdout_text
            if stderr_text:
                output += f"\n{stderr_text}"
            
            success = process.returncode == 0
            
            # Parse test results
            metadata = {
                "exit_code": process.returncode,
                "command": command,
                "cwd": str(cwd)
            }
            
            # Try to extract test statistics
            if "tests" in output.lower():
                metadata["has_test_output"] = True
            
            return ToolResult(
                success=success,
                output=output if output else f"Tests executed (exit code: {process.returncode})",
                error=None if success else f"Tests failed with exit code {process.returncode}",
                metadata=metadata
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to run tests: {str(e)}"
            )


class FsOpsTool(BaseTool):
    """Wrapper for filesystem operations tool for agent use"""
    
    def __init__(self, workspace_dir: str):
        """
        Initialize fs_ops tool
        
        Args:
            workspace_dir: Base directory for file operations
        """
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
    
    @property
    def name(self) -> str:
        return "fs_ops"
    
    @property
    def description(self) -> str:
        return """Perform file system operations in the workspace.
        Operations: read, write, list, delete, mkdir.
        Use this to read existing code, create new files, modify files, and manage directories."""
    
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
                    "description": "The file or directory path (relative to workspace)"
                },
                "content": {
                    "type": "string",
                    "description": "Content to write (only for write operation)"
                }
            },
            "required": ["operation", "path"]
        }
    
    def _get_safe_path(self, path: str) -> Path:
        """Get safe path within workspace"""
        full_path = (self.workspace_dir / path).resolve()
        
        # Ensure path is within workspace
        if not str(full_path).startswith(str(self.workspace_dir)):
            raise ValueError(f"Path {path} is outside workspace directory")
        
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
            metadata={"size": len(content), "path": str(path.relative_to(self.workspace_dir))}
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
            output=f"✅ Successfully wrote {len(content)} characters to {path.relative_to(self.workspace_dir)}",
            metadata={"size": len(content), "path": str(path.relative_to(self.workspace_dir))}
        )
    
    async def _list_directory(self, path: Path) -> ToolResult:
        """List directory contents"""
        if not path.exists():
            # If listing workspace root and it doesn't exist, create it
            if path == self.workspace_dir:
                path.mkdir(parents=True, exist_ok=True)
                return ToolResult(
                    success=True,
                    output="[]",
                    metadata={"count": 0}
                )
            return ToolResult(
                success=False,
                output="",
                error=f"Directory not found: {path.name}"
            )
        
        if path.is_file():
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
            import shutil
            shutil.rmtree(path)
            return ToolResult(
                success=True,
                output=f"Successfully deleted directory: {path.name}"
            )
    
    async def _make_directory(self, path: Path) -> ToolResult:
        """Create directory"""
        path.mkdir(parents=True, exist_ok=True)
        return ToolResult(
            success=True,
            output=f"✅ Successfully created directory: {path.relative_to(self.workspace_dir)}",
            metadata={"path": str(path.relative_to(self.workspace_dir))}
        )
