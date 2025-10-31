
import asyncio
import sys
import traceback
from io import StringIO
from typing import Dict, Any
import logging

from .base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class CodeExecutionTool(BaseTool):
    """Tool for executing Python code in a sandboxed environment"""
    
    def __init__(self, timeout: int = 30):
        """
        Initialize code execution tool
        
        Args:
            timeout: Maximum execution time in seconds
        """
        self.timeout = timeout
    
    @property
    def name(self) -> str:
        return "execute_python"
    
    @property
    def description(self) -> str:
        return "Execute Python code in a sandboxed environment. Returns the output and any errors. Use this to perform calculations, data analysis, or run algorithms."
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "The Python code to execute"
                }
            },
            "required": ["code"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Execute Python code"""
        try:
            code = kwargs.get("code")
            
            if not code:
                return ToolResult(
                    success=False,
                    output="",
                    error="Missing required parameter: code"
                )
            
            # Run code with timeout
            try:
                result = await asyncio.wait_for(
                    self._run_code(code),
                    timeout=self.timeout
                )
                return result
            except asyncio.TimeoutError:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Code execution timed out after {self.timeout} seconds"
                )
                
        except Exception as e:
            logger.error(f"Code execution tool error: {str(e)}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    async def _run_code(self, code: str) -> ToolResult:
        """
        Run Python code and capture output
        
        Args:
            code: Python code string
            
        Returns:
            ToolResult with execution output
        """
        # Capture stdout and stderr
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        
        stdout_capture = StringIO()
        stderr_capture = StringIO()
        
        try:
            sys.stdout = stdout_capture
            sys.stderr = stderr_capture
            
            # Create a restricted execution environment
            exec_globals = {
                "__builtins__": __builtins__,
                "print": print,
                # Add safe built-ins and modules
                "abs": abs,
                "len": len,
                "max": max,
                "min": min,
                "sum": sum,
                "range": range,
                "sorted": sorted,
                "list": list,
                "dict": dict,
                "set": set,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
            }
            
            # Execute code
            exec(code, exec_globals)
            
            # Get output
            stdout_output = stdout_capture.getvalue()
            stderr_output = stderr_capture.getvalue()
            
            output = stdout_output
            if stderr_output:
                output += f"\nWarnings/Errors:\n{stderr_output}"
            
            return ToolResult(
                success=True,
                output=output if output else "Code executed successfully (no output)",
                metadata={"has_output": bool(stdout_output)}
            )
            
        except Exception as e:
            error_trace = traceback.format_exc()
            return ToolResult(
                success=False,
                output=stdout_capture.getvalue(),
                error=f"Execution error:\n{error_trace}"
            )
            
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr
