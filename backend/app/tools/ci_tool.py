
"""CI Tool - Run CI checks from the agent"""

import logging
from typing import Dict, Any
from pathlib import Path

from .base import BaseTool, ToolResult
from app.ci import CIConfig, CIRunner, DeployGate

logger = logging.getLogger(__name__)


class CITool(BaseTool):
    """Tool for running CI checks"""
    
    def __init__(self, workspace_path: str):
        """
        Initialize CI tool
        
        Args:
            workspace_path: Path to workspace directory
        """
        self.workspace_path = Path(workspace_path)
        self.ci_config = CIConfig(self.workspace_path)
        self.ci_runner = CIRunner(self.ci_config)
        self.deploy_gate = DeployGate(self.ci_config)
        logger.info(f"CI tool initialized for {workspace_path}")
    
    @property
    def name(self) -> str:
        return "ci_check"
    
    @property
    def description(self) -> str:
        return "Run CI checks (lint, build, test) before deployment"
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["run_all", "run_required", "check_deploy_gate", "get_config", "get_status"],
                    "description": "CI operation to perform"
                },
                "run_id": {
                    "type": "string",
                    "description": "Run ID for the CI checks"
                }
            },
            "required": ["operation", "run_id"]
        }
    
    async def execute(self, **kwargs) -> ToolResult:
        """Execute CI operation"""
        operation = kwargs.get("operation")
        run_id = kwargs.get("run_id")
        
        try:
            if operation == "run_all":
                return await self._run_all_checks(run_id)
            
            elif operation == "run_required":
                return await self._run_required_checks(run_id)
            
            elif operation == "check_deploy_gate":
                return await self._check_deploy_gate()
            
            elif operation == "get_config":
                return self._get_config()
            
            elif operation == "get_status":
                return self._get_status()
            
            else:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Unknown operation: {operation}"
                )
        
        except Exception as e:
            logger.error(f"CI tool error: {e}")
            return ToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    async def _run_all_checks(self, run_id: str) -> ToolResult:
        """Run all enabled CI checks"""
        logger.info(f"Running all CI checks for {run_id}")
        
        summary = await self.ci_runner.run_all_checks(run_id)
        
        # Update deploy gate
        self.deploy_gate.update_ci_results(summary)
        
        # Format output
        output = f"CI Checks Complete:\n"
        output += f"  Total: {summary.total_checks}\n"
        output += f"  ✅ Passed: {summary.passed}\n"
        output += f"  ❌ Failed: {summary.failed}\n"
        output += f"  ⏭️ Skipped: {summary.skipped}\n"
        output += f"  ⏱️ Duration: {summary.total_duration:.2f}s\n\n"
        
        # Add details for failed checks
        if summary.failed > 0:
            output += "Failed Checks:\n"
            for result in summary.results:
                if result.failed:
                    output += f"  - {result.check_name}: {result.error[:200]}\n"
        
        output += f"\n🚪 Deploy Gate: {'✅ OPEN (can deploy)' if summary.can_deploy else '❌ CLOSED (fix issues first)'}"
        
        return ToolResult(
            success=summary.all_passed,
            output=output,
            metadata=summary.to_dict()
        )
    
    async def _run_required_checks(self, run_id: str) -> ToolResult:
        """Run only required CI checks"""
        logger.info(f"Running required CI checks for {run_id}")
        
        summary = await self.ci_runner.run_required_checks_only(run_id)
        
        # Update deploy gate
        self.deploy_gate.update_ci_results(summary)
        
        output = f"Required CI Checks Complete:\n"
        output += f"  ✅ Passed: {summary.passed}\n"
        output += f"  ❌ Failed: {summary.failed}\n"
        output += f"  ⏱️ Duration: {summary.total_duration:.2f}s\n\n"
        
        if summary.failed > 0:
            output += "Failed Checks:\n"
            for result in summary.results:
                if result.failed:
                    output += f"  - {result.check_name}: {result.error[:200]}\n"
        
        return ToolResult(
            success=summary.can_deploy,
            output=output,
            metadata=summary.to_dict()
        )
    
    async def _check_deploy_gate(self) -> ToolResult:
        """Check if deployment is allowed"""
        try:
            gate_status = self.deploy_gate.check_deployment_allowed()
            
            output = "Deploy Gate Status:\n"
            output += f"  Status: {'✅ OPEN' if gate_status['allowed'] else '❌ CLOSED'}\n"
            output += f"  Reason: {gate_status['reason']}\n"
            
            if gate_status.get('summary'):
                s = gate_status['summary']
                output += f"\n  Last CI Run:\n"
                output += f"    Checks: {s['passed']}/{s['total_checks']} passed\n"
                output += f"    Duration: {s['duration']:.2f}s\n"
            
            return ToolResult(
                success=gate_status['allowed'],
                output=output,
                metadata=gate_status
            )
        
        except Exception as e:
            return ToolResult(
                success=False,
                output=f"Deploy gate check failed: {str(e)}",
                error=str(e)
            )
    
    def _get_config(self) -> ToolResult:
        """Get CI configuration"""
        config = self.ci_config.to_dict()
        
        output = f"CI Configuration:\n"
        output += f"  Enabled Checks: {config['enabled_count']}\n"
        output += f"  Required Checks: {config['required_count']}\n\n"
        
        output += "Checks:\n"
        for check in config['checks']:
            status = "✅" if check['enabled'] else "⏭️"
            required = "⚠️ Required" if check['required'] else "Optional"
            output += f"  {status} {check['name']} ({check['check_type']}) - {required}\n"
            output += f"      Command: {check['command']}\n"
        
        return ToolResult(
            success=True,
            output=output,
            metadata=config
        )
    
    def _get_status(self) -> ToolResult:
        """Get deploy gate status"""
        status = self.deploy_gate.get_status()
        
        output = f"CI Status:\n"
        output += f"  Ready to Deploy: {'✅ Yes' if status['ready'] else '❌ No'}\n"
        
        if status.get('last_run'):
            lr = status['last_run']
            output += f"\n  Last Run:\n"
            output += f"    ID: {lr['run_id']}\n"
            output += f"    Passed: {lr['passed']}/{lr['total_checks']}\n"
            output += f"    Failed: {lr['failed']}\n"
        
        issues = self.deploy_gate.get_blocking_issues()
        if issues:
            output += f"\n  Blocking Issues:\n"
            for issue in issues:
                output += f"    - {issue}\n"
        
        return ToolResult(
            success=status['ready'],
            output=output,
            metadata=status
        )
