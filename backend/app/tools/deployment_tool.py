"""Phase 5: Deployment Tool for Agent"""

from typing import Any, Dict, Optional
from pathlib import Path
import asyncio

from app.tools.base import BaseTool
from app.deployment.deployment_manager import deployment_manager


class DeploymentTool(BaseTool):
    """Tool for managing deployments with approval workflow"""
    
    def __init__(self, run_id: str, workspace_path: Path):
        super().__init__(
            name="deploy",
            description="Manage deployments to staging environment with approval workflow and rollback capabilities"
        )
        self.run_id = run_id
        self.workspace_path = workspace_path
    
    def _get_function_schema(self) -> Dict[str, Any]:
        """Get OpenAI function schema"""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "request_deploy",
                            "check_approval",
                            "get_status",
                            "rollback",
                            "health_check"
                        ],
                        "description": "Action to perform"
                    },
                    "environment": {
                        "type": "string",
                        "enum": ["staging", "production"],
                        "description": "Target environment (default: staging)"
                    },
                    "deployment_id": {
                        "type": "string",
                        "description": "Deployment ID (required for check_approval, get_status, rollback, health_check)"
                    },
                    "approval_id": {
                        "type": "string",
                        "description": "Approval ID (required for check_approval)"
                    },
                    "script_id": {
                        "type": "string",
                        "description": "Rollback script ID (required for rollback)"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Reason for rollback"
                    },
                    "metadata": {
                        "type": "object",
                        "description": "Additional metadata for deployment"
                    }
                },
                "required": ["action"]
            }
        }
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute deployment action"""
        action = kwargs.get('action')
        
        if action == 'request_deploy':
            return await self._request_deploy(kwargs)
        elif action == 'check_approval':
            return await self._check_approval(kwargs)
        elif action == 'get_status':
            return await self._get_status(kwargs)
        elif action == 'rollback':
            return await self._rollback(kwargs)
        elif action == 'health_check':
            return await self._health_check(kwargs)
        else:
            return {
                'success': False,
                'error': f'Unknown action: {action}'
            }
    
    async def _request_deploy(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Request deployment with approval"""
        
        environment = params.get('environment', 'staging')
        metadata = params.get('metadata', {})
        
        # Add run information to metadata
        metadata['run_id'] = self.run_id
        
        result = await deployment_manager.request_deployment(
            run_id=self.run_id,
            workspace_path=self.workspace_path,
            environment=environment,
            metadata=metadata
        )
        
        if result['success']:
            return {
                'success': True,
                'message': f"""
🚀 Deployment to {environment} requested!

**Deployment ID:** {result['deployment_id']}
**Approval ID:** {result['approval_id']}
**Status:** {result['status']}
**Risk Level:** {result['risk_level']}

**Changes:**
{result['changes_summary']}

⏳ **Waiting for human approval...**

The deployment will proceed automatically once approved.
You can check the approval status using the `check_approval` action.
                """.strip(),
                'deployment_id': result['deployment_id'],
                'approval_id': result['approval_id'],
                'status': result['status'],
                'risk_level': result['risk_level']
            }
        else:
            return result
    
    async def _check_approval(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Check approval status"""
        
        from app.db.phase5_db import phase5_db
        
        approval_id = params.get('approval_id')
        
        if not approval_id:
            return {
                'success': False,
                'error': 'approval_id is required'
            }
        
        # Get pending approvals for this run
        pending_approvals = phase5_db.get_pending_approvals(self.run_id)
        
        # Find this approval
        approval = None
        for appr in pending_approvals:
            if appr['approval_id'] == approval_id:
                approval = appr
                break
        
        if not approval:
            # Check if it was already approved/rejected
            # For simplicity, we'll just return not pending
            return {
                'success': True,
                'status': 'processed',
                'message': 'Approval has been processed (approved or rejected)'
            }
        
        return {
            'success': True,
            'status': 'pending',
            'approval_id': approval_id,
            'risk_level': approval['risk_level'],
            'requested_at': str(approval['requested_at']),
            'expires_at': str(approval['expires_at']),
            'message': 'Approval is still pending'
        }
    
    async def _get_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get deployment status"""
        
        deployment_id = params.get('deployment_id')
        
        if not deployment_id:
            return {
                'success': False,
                'error': 'deployment_id is required'
            }
        
        status = deployment_manager.get_deployment_status(deployment_id)
        
        if not status:
            return {
                'success': False,
                'error': 'Deployment not found'
            }
        
        message_parts = [
            f"**Deployment ID:** {deployment_id}",
            f"**Status:** {status.get('status')}",
            f"**Environment:** {status.get('environment')}",
        ]
        
        if status.get('deployment_url'):
            message_parts.append(f"**URL:** {status['deployment_url']}")
        
        if status.get('health_check_status'):
            health_icon = "✅" if status['health_check_status'] == 'healthy' else "❌"
            message_parts.append(f"**Health:** {health_icon} {status['health_check_status']}")
        
        if status.get('rollback_available'):
            message_parts.append(f"**Rollback:** ✅ Available (script_id: {status.get('rollback_script_id')})")
        
        return {
            'success': True,
            'deployment_id': deployment_id,
            'status': status.get('status'),
            'details': status,
            'message': '\n'.join(message_parts)
        }
    
    async def _rollback(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute rollback"""
        
        deployment_id = params.get('deployment_id')
        script_id = params.get('script_id')
        reason = params.get('reason', 'Manual rollback requested')
        
        if not deployment_id or not script_id:
            return {
                'success': False,
                'error': 'deployment_id and script_id are required'
            }
        
        result = await deployment_manager.execute_rollback(
            deployment_id=deployment_id,
            script_id=script_id,
            reason=reason
        )
        
        if result['success']:
            return {
                'success': True,
                'message': f"""
⏮️ Rollback completed successfully!

**Deployment ID:** {deployment_id}
**Script ID:** {script_id}
**Reason:** {reason}

The deployment has been rolled back to the previous state.
                """.strip(),
                'deployment_id': deployment_id,
                'script_id': script_id
            }
        else:
            return result
    
    async def _health_check(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Check deployment health"""
        
        from app.db.phase5_db import phase5_db
        
        deployment_id = params.get('deployment_id')
        
        if not deployment_id:
            return {
                'success': False,
                'error': 'deployment_id is required'
            }
        
        # Get recent health checks
        health_checks = phase5_db.get_recent_health_checks(deployment_id, limit=5)
        
        if not health_checks:
            return {
                'success': False,
                'error': 'No health checks found for this deployment'
            }
        
        latest_check = health_checks[0]
        
        # Calculate health summary
        healthy_count = sum(1 for check in health_checks if check['status'] == 'healthy')
        health_percentage = (healthy_count / len(health_checks)) * 100
        
        health_icon = "✅" if latest_check['status'] == 'healthy' else "❌"
        
        message = f"""
{health_icon} **Health Check Results**

**Latest Status:** {latest_check['status']}
**Response Time:** {latest_check.get('response_time_ms', 'N/A')}ms
**Status Code:** {latest_check.get('status_code', 'N/A')}
**Checked:** {latest_check['check_timestamp']}

**Last 5 Checks:** {healthy_count}/{len(health_checks)} healthy ({health_percentage:.0f}%)
        """.strip()
        
        return {
            'success': True,
            'deployment_id': deployment_id,
            'status': latest_check['status'],
            'latest_check': latest_check,
            'health_percentage': health_percentage,
            'message': message
        }
    
    def get_capabilities(self) -> Dict[str, str]:
        """Get tool capabilities"""
        return {
            "request_deploy": "Request deployment to staging with approval workflow",
            "check_approval": "Check approval status for a deployment",
            "get_status": "Get deployment status and details",
            "rollback": "Execute rollback to previous state",
            "health_check": "Check deployment health status"
        }
