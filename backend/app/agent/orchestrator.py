"""Agent orchestrator - main agent loop with OpenAI integration"""

import asyncio
import logging
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable
from pathlib import Path

from openai import AsyncOpenAI

from app.core.config import settings
from app.agent.tools import PlanTaskTool, ShellExecTool, TestsRunTool, FsOpsTool
from app.agent.workspace import WorkspaceManager
from app.tools.git_ops_tool import GitOpsTool
from app.tools.approval_gate_tool import ApprovalGateTool
from app.tools.ci_tool import CITool
from app.tools.preview_tool import PreviewTool
from app.preview import PreviewManager
from app.models.report import (
    RunReport, ExecutionStep, FileDiff, TestResult, RetryAttempt,
    StepStatus, report_manager
)
from app.tools.base import ToolResult
from app.analytics import analytics_tracker

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Main agent orchestrator that manages the Plan → Edit → Run → Test cycle"""
    
    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        max_iterations: int = 30,
        max_retries: int = 3,
        preview_manager: Optional[PreviewManager] = None
    ):
        """
        Initialize agent orchestrator
        
        Args:
            workspace_manager: Workspace manager instance
            max_iterations: Maximum number of agent iterations
            max_retries: Maximum retry attempts for failures
            preview_manager: Optional preview manager (created if not provided)
        """
        self.workspace_manager = workspace_manager
        self.max_iterations = max_iterations
        self.max_retries = max_retries
        
        # Initialize preview manager
        self.preview_manager = preview_manager or PreviewManager()
        
        # Initialize OpenAI client
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not configured")
        
        self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        
        # Tools will be initialized per run with workspace-specific paths
        self.tools: Dict[str, Any] = {}
        
        # Agent state
        self.current_run_id: Optional[str] = None
        self.current_report: Optional[RunReport] = None
        self.retry_count: int = 0
        
        # Log callback for streaming
        self.log_callback: Optional[Callable] = None
        
        logger.info(f"AgentOrchestrator initialized with model: {self.model}")
    
    def _initialize_tools(self, workspace_path: Path) -> Dict[str, Any]:
        """Initialize tools for a specific workspace"""
        tools = {
            "plan_task": PlanTaskTool(),
            "fs_ops": FsOpsTool(str(workspace_path)),
            "shell_exec": ShellExecTool(str(workspace_path)),
            "tests_run": TestsRunTool(str(workspace_path)),
            "git_ops": GitOpsTool(str(workspace_path)),
            "approval_gate": ApprovalGateTool(self.current_run_id),
            "ci_check": CITool(str(workspace_path)),
            "preview": PreviewTool(str(workspace_path), self.preview_manager)
        }
        return tools
    
    def _get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Get OpenAI tool definitions for function calling"""
        return [tool.to_openai_function() for tool in self.tools.values()]
    
    async def _execute_tool(
        self,
        tool_name: str,
        tool_input: Dict[str, Any]
    ) -> ToolResult:
        """Execute a tool and return result"""
        if tool_name not in self.tools:
            return ToolResult(
                success=False,
                output="",
                error=f"Unknown tool: {tool_name}"
            )
        
        tool = self.tools[tool_name]
        
        try:
            result = await tool.execute(**tool_input)
            return result
        except Exception as e:
            logger.error(f"Tool execution error ({tool_name}): {str(e)}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    async def _log(self, level: str, message: str, metadata: Optional[Dict[str, Any]] = None):
        """Send log message via callback"""
        if self.log_callback:
            await self.log_callback(level, message, metadata)
    
    async def run(
        self,
        run_id: str,
        prompt: str,
        log_callback: Optional[Callable] = None
    ) -> RunReport:
        """
        Execute the main agent loop
        
        Args:
            run_id: Unique run identifier
            prompt: User task prompt
            log_callback: Callback function for logging (level, message, metadata)
            
        Returns:
            RunReport with execution details
        """
        self.current_run_id = run_id
        self.log_callback = log_callback
        self.retry_count = 0
        
        # Create workspace
        workspace_path = self.workspace_manager.create_workspace(run_id)
        await self._log("info", f"🚀 Starting agent execution in workspace: {workspace_path}")
        
        # Initialize tools with workspace
        self.tools = self._initialize_tools(workspace_path)
        
        # Create report
        self.current_report = report_manager.create_report(run_id, prompt)
        self.current_report.model_used = self.model
        
        try:
            # Start agent loop
            await self._log("info", "🤖 Initializing AI agent...")
            result = await self._agent_loop(prompt)
            
            # Complete report
            if result:
                self.current_report.complete("success")
                await self._log("success", "✅ Agent execution completed successfully!")
            else:
                self.current_report.complete("failed", "Agent loop failed to complete")
                await self._log("error", "❌ Agent execution failed")
            
        except Exception as e:
            logger.error(f"Agent execution error: {str(e)}", exc_info=True)
            self.current_report.complete("failed", str(e))
            await self._log("error", f"❌ Error: {str(e)}")
        
        # Save report
        report_manager.update_report(run_id, self.current_report)
        
        # Track analytics
        await self._track_analytics()
        
        return self.current_report
    
    async def _agent_loop(self, prompt: str) -> bool:
        """
        Main agent loop implementing Plan → Edit → Run → Test cycle
        
        Args:
            prompt: User task prompt
            
        Returns:
            True if successful, False otherwise
        """
        # Initialize conversation with system prompt
        messages = [
            {
                "role": "system",
                "content": self._get_system_prompt()
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        iteration = 0
        last_error: Optional[str] = None
        
        while iteration < self.max_iterations:
            iteration += 1
            await self._log("info", f"🔄 Iteration {iteration}/{self.max_iterations}")
            
            try:
                # Call OpenAI with tools
                response = await self.openai_client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=self._get_tool_definitions(),
                    tool_choice="auto",
                    temperature=0.7
                )
                
                assistant_message = response.choices[0].message
                
                # Check if agent wants to use tools
                if assistant_message.tool_calls:
                    await self._log("tool", f"🔧 Agent calling {len(assistant_message.tool_calls)} tool(s)...")
                    
                    # Add assistant message to conversation
                    messages.append({
                        "role": "assistant",
                        "content": assistant_message.content,
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": tc.type,
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments
                                }
                            }
                            for tc in assistant_message.tool_calls
                        ]
                    })
                    
                    # Execute each tool call
                    for tool_call in assistant_message.tool_calls:
                        tool_name = tool_call.function.name
                        tool_args = json.loads(tool_call.function.arguments)
                        
                        await self._log(
                            "tool",
                            f"📞 Calling tool: **{tool_name}**",
                            {"tool": tool_name, "args": tool_args}
                        )
                        
                        # Create execution step
                        step = ExecutionStep(
                            id=str(uuid.uuid4()),
                            step_number=len(self.current_report.execution_steps) + 1,
                            description=f"Execute {tool_name}",
                            tool_name=tool_name,
                            tool_input=tool_args,
                            status=StepStatus.RUNNING,
                            started_at=datetime.utcnow()
                        )
                        self.current_report.add_step(step)
                        
                        # Execute tool
                        result = await self._execute_tool(tool_name, tool_args)
                        
                        # Update step
                        step.status = StepStatus.COMPLETED if result.success else StepStatus.FAILED
                        step.completed_at = datetime.utcnow()
                        step.tool_output = result.output
                        step.error = result.error
                        
                        # Track file operations
                        if tool_name == "fs_ops" and result.success:
                            await self._track_file_change(tool_args, result)
                        
                        # Track test results
                        if tool_name == "tests_run":
                            await self._track_test_result(tool_args, result)
                        
                        # Track commands
                        if tool_name == "shell_exec":
                            self.current_report.commands_executed += 1
                        
                        # Log result
                        if result.success:
                            output_preview = result.output[:200] + "..." if len(result.output) > 200 else result.output
                            await self._log("success", f"✅ {tool_name}: {output_preview}")
                        else:
                            await self._log("error", f"❌ {tool_name} failed: {result.error}")
                            last_error = result.error
                        
                        # Add tool result to conversation
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": json.dumps({
                                "success": result.success,
                                "output": result.output,
                                "error": result.error,
                                "metadata": result.metadata
                            })
                        })
                    
                    # Check if we should retry on failure
                    if last_error and self.retry_count < self.max_retries:
                        should_retry = await self._should_retry(last_error)
                        if should_retry:
                            continue
                
                else:
                    # No more tool calls - agent is done
                    if assistant_message.content:
                        await self._log("info", f"💬 Agent: {assistant_message.content}")
                    
                    # Check if task is complete
                    if self._is_task_complete(assistant_message.content or ""):
                        await self._log("success", "✅ Task completed!")
                        return True
                    
                    # Add assistant message and continue
                    messages.append({
                        "role": "assistant",
                        "content": assistant_message.content
                    })
                
            except Exception as e:
                logger.error(f"Agent loop error: {str(e)}", exc_info=True)
                await self._log("error", f"❌ Error in agent loop: {str(e)}")
                
                # Try to recover
                if self.retry_count < self.max_retries:
                    self.retry_count += 1
                    await self._log("warning", f"⚠️ Retrying... (attempt {self.retry_count}/{self.max_retries})")
                    await asyncio.sleep(2)
                    continue
                else:
                    return False
        
        await self._log("warning", "⚠️ Reached maximum iterations")
        return False
    
    async def _track_file_change(self, tool_args: Dict[str, Any], result: ToolResult):
        """Track file changes for report"""
        operation = tool_args.get("operation")
        path = tool_args.get("path")
        
        if operation == "write":
            # Check if file existed before
            file_path = self.workspace_manager.get_workspace(self.current_run_id) / path
            operation_type = "modified" if file_path.exists() else "created"
            
            diff = FileDiff(
                path=path,
                operation=operation_type,
                new_content=tool_args.get("content", ""),
                lines_added=len(tool_args.get("content", "").split("\n"))
            )
            self.current_report.add_file_diff(diff)
        
        elif operation == "delete":
            diff = FileDiff(
                path=path,
                operation="deleted"
            )
            self.current_report.add_file_diff(diff)
    
    async def _track_test_result(self, tool_args: Dict[str, Any], result: ToolResult):
        """Track test results for report"""
        test_result = TestResult(
            command=tool_args.get("test_command", "auto-detect"),
            passed=result.success,
            output=result.output,
            error=result.error
        )
        
        # Try to parse test framework from output
        output_lower = result.output.lower()
        if "jest" in output_lower:
            test_result.framework = "jest"
        elif "pytest" in output_lower:
            test_result.framework = "pytest"
        
        self.current_report.add_test_result(test_result)
    
    async def _should_retry(self, error: str) -> bool:
        """Determine if we should retry after an error"""
        self.retry_count += 1
        
        if self.retry_count > self.max_retries:
            return False
        
        await self._log(
            "warning",
            f"⚠️ Retry attempt {self.retry_count}/{self.max_retries} due to error"
        )
        
        # Record retry attempt
        retry = RetryAttempt(
            attempt_number=self.retry_count,
            reason=error,
            changes_made=["Analyzing error and attempting fix"]
        )
        self.current_report.add_retry_attempt(retry)
        
        return True
    
    def _is_task_complete(self, message: str) -> bool:
        """Check if task appears to be complete based on agent message"""
        completion_indicators = [
            "task completed",
            "successfully completed",
            "finished",
            "done",
            "all set",
            "ready to use",
            "working correctly"
        ]
        
        message_lower = message.lower()
        return any(indicator in message_lower for indicator in completion_indicators)
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for the agent"""
        return """You are an autonomous AI coding assistant that can plan, edit, run, test code, and manage version control.

Your goal is to complete the user's task by:
1. Planning the steps needed
2. Reading/writing files as needed
3. Running commands (install dependencies, build, etc.)
4. Running tests to verify everything works
5. Using Git for version control
6. Requesting approval for critical operations
7. Fixing any issues that arise

**Available Tools:**

- **plan_task**: Create a step-by-step plan for the task. Call this first to organize your approach.
- **fs_ops**: File operations (read, write, list, mkdir, delete). Use this to work with files.
- **shell_exec**: Execute shell commands (npm install, pip install, etc.). Use this to run commands.
- **tests_run**: Run tests (auto-detects Jest, pytest, etc.). Use this to verify your changes work.
- **git_ops**: Git operations (init, clone, create_branch, commit, push, create_pr, status, diff). Use this for version control.
- **approval_gate**: Request approval for critical operations. Use before pushing to main, deploying, or other risky operations.
- **ci_check**: Run CI checks (lint, build, test) before deployment. Use to verify code quality.
- **preview**: Start, stop, and manage preview instances to test the application live.

**Workflow:**

1. **Plan**: Call `plan_task` to break down the task into steps
2. **Edit**: Use `fs_ops` to read existing files and write new/modified files
3. **Run**: Use `shell_exec` to install dependencies or build
4. **Test**: Use `tests_run` to run tests and verify functionality
5. **CI Checks**: Use `ci_check` to run lint, build, and tests as a final validation
6. **Preview**: Use `preview` to start a live preview of the application
7. **Version Control**: Use `git_ops` to commit changes and create PRs
8. **Approval**: Use `approval_gate` before critical operations
9. **Iterate**: If tests/CI fail, analyze errors and fix issues

**Version Control Best Practices:**

- Initialize Git if not already done: `git_ops(operation="init")`
- Create a feature branch: `git_ops(operation="create_branch", branch_name="feature/xyz")`
- Commit changes: `git_ops(operation="commit", message="Clear description", files=["."])`
- Push changes: `git_ops(operation="push")`
- Create PR: `git_ops(operation="create_pr", pr_title="Feature XYZ", pr_body="Description")`

**Critical Operations Requiring Approval:**

Before performing these operations, call `approval_gate`:
- Pushing to main/master branch
- Deploying to production
- Running database migrations
- Deleting important resources

Example:
```
approval_gate(
    operation="push_to_main",
    description="Push feature changes to main branch",
    details={"branch": "main", "files": ["app.js", "test.js"], "risk_level": "medium"}
)
```

**CI and Preview Usage:**

Run CI checks after code changes:
```
ci_check(operation="run_all", run_id="current_run_id")
```

Check if deployment is allowed:
```
ci_check(operation="check_deploy_gate", run_id="current_run_id")
```

Start a preview to test the app:
```
preview(operation="start", run_id="current_run_id")
```

Get preview status and URL:
```
preview(operation="status", run_id="current_run_id")
```

View preview logs:
```
preview(operation="logs", run_id="current_run_id", tail=50)
```

**Important:**

- Always start by planning the task
- Read existing files before modifying them
- Create complete, working code (no placeholders)
- Run tests to verify everything works
- Run CI checks before deploying (lint, build, test)
- Use preview to test the application live
- Use Git to track changes
- Request approval before critical operations
- If something fails, analyze the error and try to fix it
- When the task is complete, say "Task completed successfully!"

**Example Flow with Git:**

User: "Add a /health route to the Express app and create a PR"

1. Call plan_task to plan steps
2. Call git_ops(operation="status") to check Git status
3. Call git_ops(operation="create_branch", branch_name="feature/health-route")
4. Call fs_ops(operation="read") to read app.js
5. Call fs_ops(operation="write") to add the /health route
6. Call fs_ops(operation="write") to create a test file
7. Call shell_exec to install dependencies if needed
8. Call tests_run to run tests
9. If tests pass:
   - Call git_ops(operation="commit", message="Add health route", files=["."])
   - Call git_ops(operation="push", branch_name="feature/health-route")
   - Call git_ops(operation="create_pr", pr_title="Add health route", pr_body="Adds a /health endpoint for monitoring")
10. Respond with "Task completed successfully!"

Be autonomous and complete the entire task without asking for permission (except for critical operations requiring approval).
"""
    
    async def _track_analytics(self):
        """Track analytics for the current run"""
        if not self.current_report:
            return
        
        try:
            # Calculate metrics
            status = "success" if self.current_report.status == "success" else "failure"
            build_time = self.current_report.duration_seconds
            
            # Calculate test pass rate
            test_pass_rate = None
            if self.current_report.test_results:
                total_tests = self.current_report.test_results.total
                if total_tests > 0:
                    test_pass_rate = (self.current_report.test_results.passed / total_tests) * 100
            
            # Count token usage (estimate from steps)
            token_usage = 0
            avg_latency = None
            latencies = []
            for step in self.current_report.steps:
                # Estimate ~500 tokens per step (rough estimate)
                token_usage += 500
                if step.duration_seconds:
                    latencies.append(step.duration_seconds * 1000)  # Convert to ms
            
            if latencies:
                avg_latency = sum(latencies) / len(latencies)
            
            # Track analytics
            analytics_tracker.track_run(
                run_id=self.current_report.run_id,
                status=status,
                build_time=build_time,
                test_pass_rate=test_pass_rate,
                retry_count=self.current_report.retry_attempts,
                token_usage=token_usage,
                avg_latency=avg_latency,
                steps_completed=len(self.current_report.steps),
                metadata={
                    "model": self.current_report.model_used,
                    "workspace": str(self.current_report.workspace_path)
                }
            )
            
            logger.info(f"✅ Analytics tracked for run: {self.current_report.run_id}")
        
        except Exception as e:
            logger.warning(f"Failed to track analytics: {e}")
    
    def cancel(self):
        """Cancel current execution"""
        logger.info(f"Cancelling run: {self.current_run_id}")
        if self.current_report:
            self.current_report.complete("cancelled", "Run was cancelled by user")
