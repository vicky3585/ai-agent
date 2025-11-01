"""Git operations tool for version control and collaboration"""

import asyncio
import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from .base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class GitOpsTool(BaseTool):
    """Tool for Git operations: clone, branch, commit, push, and PR creation"""
    
    def __init__(self, workspace_dir: Optional[str] = None):
        """
        Initialize Git operations tool
        
        Args:
            workspace_dir: Working directory for Git operations (optional)
        """
        self.workspace_dir = Path(workspace_dir) if workspace_dir else None
    
    @property
    def name(self) -> str:
        return "git_ops"
    
    @property
    def description(self) -> str:
        return """Perform Git operations for version control and collaboration.
        Operations: clone, create_branch, switch_branch, commit, push, create_pr, status, diff.
        Use this tool to version control code changes, create branches, and open pull requests."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["clone", "create_branch", "switch_branch", "commit", "push", "create_pr", "status", "diff", "init"],
                    "description": "Git operation to perform"
                },
                "repo_url": {
                    "type": "string",
                    "description": "Repository URL (for clone operation)"
                },
                "branch_name": {
                    "type": "string",
                    "description": "Branch name (for create_branch, switch_branch, push)"
                },
                "base_branch": {
                    "type": "string",
                    "description": "Base branch name (for create_branch, create_pr). Default: main"
                },
                "message": {
                    "type": "string",
                    "description": "Commit message (for commit operation)"
                },
                "files": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Files to stage (for commit). Use '.' for all files"
                },
                "remote": {
                    "type": "string",
                    "description": "Remote name (default: origin)"
                },
                "pr_title": {
                    "type": "string",
                    "description": "Pull request title (for create_pr)"
                },
                "pr_body": {
                    "type": "string",
                    "description": "Pull request description (for create_pr)"
                },
                "target_dir": {
                    "type": "string",
                    "description": "Target directory for clone operation"
                }
            },
            "required": ["operation"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Execute Git operation"""
        try:
            operation = kwargs.get("operation")
            
            if not operation:
                return ToolResult(
                    success=False,
                    output="",
                    error="Missing required parameter: operation"
                )
            
            # Route to appropriate operation
            if operation == "clone":
                return await self._clone_repo(kwargs)
            elif operation == "create_branch":
                return await self._create_branch(kwargs)
            elif operation == "switch_branch":
                return await self._switch_branch(kwargs)
            elif operation == "commit":
                return await self._commit_changes(kwargs)
            elif operation == "push":
                return await self._push_changes(kwargs)
            elif operation == "create_pr":
                return await self._create_pr(kwargs)
            elif operation == "status":
                return await self._get_status(kwargs)
            elif operation == "diff":
                return await self._get_diff(kwargs)
            elif operation == "init":
                return await self._init_repo(kwargs)
            else:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Unknown operation: {operation}"
                )
                
        except Exception as e:
            logger.error(f"Git ops tool error: {str(e)}", exc_info=True)
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    def _get_working_dir(self, kwargs: Dict[str, Any]) -> Path:
        """Get working directory for Git operations"""
        target_dir = kwargs.get("target_dir")
        if target_dir:
            return Path(target_dir)
        elif self.workspace_dir:
            return self.workspace_dir
        else:
            return Path.cwd()
    
    async def _run_git_command(
        self,
        command: str,
        cwd: Path,
        timeout: int = 60
    ) -> ToolResult:
        """Run a Git command and return result"""
        try:
            logger.info(f"Running Git command: {command} in {cwd}")
            
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(cwd)
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Command timed out after {timeout} seconds"
                )
            
            stdout_text = stdout.decode('utf-8', errors='replace').strip()
            stderr_text = stderr.decode('utf-8', errors='replace').strip()
            
            # Git sometimes outputs to stderr even on success
            success = process.returncode == 0
            output = stdout_text if stdout_text else stderr_text
            
            return ToolResult(
                success=success,
                output=output if output else "Command executed successfully",
                error=stderr_text if not success else None,
                metadata={
                    "exit_code": process.returncode,
                    "command": command
                }
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to run Git command: {str(e)}"
            )
    
    async def _init_repo(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Initialize a Git repository"""
        cwd = self._get_working_dir(kwargs)
        
        # Initialize repo
        result = await self._run_git_command("git init", cwd)
        if not result.success:
            return result
        
        # Set default branch to main
        await self._run_git_command("git branch -M main", cwd)
        
        return ToolResult(
            success=True,
            output=f"✅ Initialized Git repository in {cwd}",
            metadata={"path": str(cwd)}
        )
    
    async def _clone_repo(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Clone a repository"""
        repo_url = kwargs.get("repo_url")
        if not repo_url:
            return ToolResult(
                success=False,
                output="",
                error="Missing required parameter: repo_url"
            )
        
        cwd = self._get_working_dir(kwargs)
        target_dir = kwargs.get("target_dir", cwd)
        
        # Ensure parent directory exists
        Path(target_dir).parent.mkdir(parents=True, exist_ok=True)
        
        command = f"git clone {repo_url} {target_dir}"
        result = await self._run_git_command(command, Path(target_dir).parent, timeout=300)
        
        if result.success:
            return ToolResult(
                success=True,
                output=f"✅ Successfully cloned repository to {target_dir}",
                metadata={
                    "repo_url": repo_url,
                    "target_dir": str(target_dir)
                }
            )
        
        return result
    
    async def _create_branch(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Create a new branch"""
        branch_name = kwargs.get("branch_name")
        if not branch_name:
            return ToolResult(
                success=False,
                output="",
                error="Missing required parameter: branch_name"
            )
        
        cwd = self._get_working_dir(kwargs)
        base_branch = kwargs.get("base_branch", "main")
        
        # Ensure we're on the base branch
        await self._run_git_command(f"git checkout {base_branch}", cwd)
        
        # Pull latest changes
        await self._run_git_command(f"git pull origin {base_branch}", cwd)
        
        # Create and switch to new branch
        command = f"git checkout -b {branch_name}"
        result = await self._run_git_command(command, cwd)
        
        if result.success:
            return ToolResult(
                success=True,
                output=f"✅ Created and switched to branch: {branch_name}",
                metadata={
                    "branch_name": branch_name,
                    "base_branch": base_branch
                }
            )
        
        return result
    
    async def _switch_branch(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Switch to an existing branch"""
        branch_name = kwargs.get("branch_name")
        if not branch_name:
            return ToolResult(
                success=False,
                output="",
                error="Missing required parameter: branch_name"
            )
        
        cwd = self._get_working_dir(kwargs)
        command = f"git checkout {branch_name}"
        result = await self._run_git_command(command, cwd)
        
        if result.success:
            return ToolResult(
                success=True,
                output=f"✅ Switched to branch: {branch_name}",
                metadata={"branch_name": branch_name}
            )
        
        return result
    
    async def _commit_changes(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Commit changes to the repository"""
        message = kwargs.get("message")
        if not message:
            return ToolResult(
                success=False,
                output="",
                error="Missing required parameter: message"
            )
        
        cwd = self._get_working_dir(kwargs)
        files = kwargs.get("files", ["."])
        
        # Stage files
        for file_path in files:
            stage_result = await self._run_git_command(f"git add {file_path}", cwd)
            if not stage_result.success:
                return stage_result
        
        # Commit changes
        command = f'git commit -m "{message}"'
        result = await self._run_git_command(command, cwd)
        
        if result.success:
            return ToolResult(
                success=True,
                output=f"✅ Successfully committed changes: {message}",
                metadata={
                    "message": message,
                    "files": files
                }
            )
        
        # Check if there are no changes to commit
        if "nothing to commit" in result.error or "nothing to commit" in result.output:
            return ToolResult(
                success=True,
                output="ℹ️ No changes to commit",
                metadata={"message": message}
            )
        
        return result
    
    async def _push_changes(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Push changes to remote repository"""
        cwd = self._get_working_dir(kwargs)
        remote = kwargs.get("remote", "origin")
        branch_name = kwargs.get("branch_name")
        
        # Get current branch if not specified
        if not branch_name:
            branch_result = await self._run_git_command("git branch --show-current", cwd)
            if not branch_result.success:
                return branch_result
            branch_name = branch_result.output.strip()
        
        # Push to remote
        command = f"git push {remote} {branch_name}"
        result = await self._run_git_command(command, cwd, timeout=180)
        
        if result.success:
            return ToolResult(
                success=True,
                output=f"✅ Successfully pushed changes to {remote}/{branch_name}",
                metadata={
                    "remote": remote,
                    "branch": branch_name
                }
            )
        
        # If branch doesn't exist on remote, try with --set-upstream
        if "has no upstream branch" in result.error or "does not exist" in result.error:
            command = f"git push --set-upstream {remote} {branch_name}"
            result = await self._run_git_command(command, cwd, timeout=180)
            
            if result.success:
                return ToolResult(
                    success=True,
                    output=f"✅ Successfully pushed and set upstream: {remote}/{branch_name}",
                    metadata={
                        "remote": remote,
                        "branch": branch_name,
                        "upstream_set": True
                    }
                )
        
        return result
    
    async def _create_pr(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Create a pull request (requires GitHub CLI or similar tool)"""
        pr_title = kwargs.get("pr_title")
        pr_body = kwargs.get("pr_body", "")
        
        if not pr_title:
            return ToolResult(
                success=False,
                output="",
                error="Missing required parameter: pr_title"
            )
        
        cwd = self._get_working_dir(kwargs)
        base_branch = kwargs.get("base_branch", "main")
        
        # Get current branch
        branch_result = await self._run_git_command("git branch --show-current", cwd)
        if not branch_result.success:
            return branch_result
        
        head_branch = branch_result.output.strip()
        
        # Check if GitHub CLI is available
        gh_check = await self._run_git_command("which gh", cwd)
        
        if gh_check.success:
            # Use GitHub CLI to create PR
            command = f'gh pr create --title "{pr_title}" --body "{pr_body}" --base {base_branch} --head {head_branch}'
            result = await self._run_git_command(command, cwd)
            
            if result.success:
                return ToolResult(
                    success=True,
                    output=f"✅ Successfully created pull request: {pr_title}\n{result.output}",
                    metadata={
                        "title": pr_title,
                        "body": pr_body,
                        "base": base_branch,
                        "head": head_branch,
                        "pr_url": result.output
                    }
                )
            
            return result
        else:
            # GitHub CLI not available - provide manual instructions
            return ToolResult(
                success=True,
                output=f"""ℹ️ GitHub CLI not found. Please create PR manually:
                
**Branch**: {head_branch} → {base_branch}
**Title**: {pr_title}
**Description**: {pr_body}

Push your changes first:
  git push origin {head_branch}

Then visit your repository on GitHub to create the pull request.""",
                metadata={
                    "title": pr_title,
                    "body": pr_body,
                    "base": base_branch,
                    "head": head_branch,
                    "manual": True
                }
            )
    
    async def _get_status(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Get Git status"""
        cwd = self._get_working_dir(kwargs)
        
        result = await self._run_git_command("git status", cwd)
        
        if result.success:
            return ToolResult(
                success=True,
                output=result.output,
                metadata={"status": result.output}
            )
        
        return result
    
    async def _get_diff(self, kwargs: Dict[str, Any]) -> ToolResult:
        """Get Git diff"""
        cwd = self._get_working_dir(kwargs)
        
        result = await self._run_git_command("git diff", cwd)
        
        # Also get staged diff
        staged_result = await self._run_git_command("git diff --staged", cwd)
        
        output = ""
        if result.output:
            output += "**Unstaged changes:**\n" + result.output
        
        if staged_result.output:
            if output:
                output += "\n\n"
            output += "**Staged changes:**\n" + staged_result.output
        
        if not output:
            output = "No changes to show"
        
        return ToolResult(
            success=True,
            output=output,
            metadata={
                "unstaged": result.output,
                "staged": staged_result.output
            }
        )
