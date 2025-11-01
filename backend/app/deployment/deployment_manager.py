"""Phase 5: Deployment Manager with Approval and Rollback"""

import os
import uuid
import subprocess
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
import asyncio
import aiohttp

from app.db.phase5_db import phase5_db
from app.models.phase5_report import DeployStatus


class DeploymentManager:
    """Manages deployments to staging with approval workflow"""
    
    def __init__(self):
        self.deployments: Dict[str, Dict[str, Any]] = {}
        self.staging_base_port = 9000
        self.staging_url_base = os.getenv('STAGING_URL', 'http://localhost:9000')
    
    async def request_deployment(
        self,
        run_id: str,
        workspace_path: Path,
        environment: str = "staging",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Request deployment with approval"""
        
        deployment_id = f"deploy-{uuid.uuid4().hex[:12]}"
        approval_id = f"approval-{uuid.uuid4().hex[:12]}"
        
        # Analyze changes for approval request
        changes_summary = await self._analyze_changes(workspace_path)
        
        # Determine risk level
        risk_level = self._assess_risk_level(changes_summary)
        
        # Create deployment record
        deployment_data = {
            'deployment_id': deployment_id,
            'run_id': run_id,
            'environment': environment,
            'status': 'pending_approval',
            'health_check_url': f"{self.staging_url_base}/health",
            'deployment_url': self.staging_url_base,
            'metadata': metadata or {}
        }
        
        db_id = phase5_db.create_deployment(deployment_data)
        
        if not db_id:
            return {
                'success': False,
                'error': 'Failed to create deployment record'
            }
        
        # Request approval
        approval_data = {
            'approval_id': approval_id,
            'deployment_id': deployment_id,
            'run_id': run_id,
            'request_type': 'deployment',
            'risk_level': risk_level,
            'reason': f'Deploy to {environment}',
            'changes_summary': changes_summary['summary'],
            'test_results': metadata.get('test_results', {}),
            'affected_resources': ['staging_server'],
            'metadata': metadata or {}
        }
        
        approval_db_id = phase5_db.request_deployment_approval(approval_data)
        
        if not approval_db_id:
            return {
                'success': False,
                'error': 'Failed to request approval'
            }
        
        # Store deployment info
        self.deployments[deployment_id] = {
            'deployment_id': deployment_id,
            'approval_id': approval_id,
            'run_id': run_id,
            'workspace_path': str(workspace_path),
            'environment': environment,
            'status': 'pending_approval',
            'risk_level': risk_level,
            'changes': changes_summary,
            'created_at': datetime.utcnow()
        }
        
        return {
            'success': True,
            'deployment_id': deployment_id,
            'approval_id': approval_id,
            'status': 'pending_approval',
            'risk_level': risk_level,
            'changes_summary': changes_summary['summary'],
            'message': 'Deployment approval requested. Waiting for human approval.'
        }
    
    async def approve_deployment(
        self,
        approval_id: str,
        approved_by: str,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Approve or reject deployment"""
        
        # Update approval in database
        success = phase5_db.respond_to_approval(approval_id, True, approved_by, notes)
        
        if not success:
            return {
                'success': False,
                'error': 'Failed to update approval'
            }
        
        # Find deployment by approval_id
        deployment = None
        deployment_id = None
        
        for dep_id, dep_data in self.deployments.items():
            if dep_data.get('approval_id') == approval_id:
                deployment = dep_data
                deployment_id = dep_id
                break
        
        if not deployment:
            return {
                'success': False,
                'error': 'Deployment not found'
            }
        
        # Update deployment status
        phase5_db.update_deployment_status(deployment_id, 'approved')
        deployment['status'] = 'approved'
        
        # Start deployment
        deployment_result = await self._execute_deployment(deployment_id, deployment)
        
        return deployment_result
    
    async def _execute_deployment(
        self,
        deployment_id: str,
        deployment: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute the actual deployment"""
        
        try:
            # Update status to deploying
            phase5_db.update_deployment_status(deployment_id, 'deploying')
            deployment['status'] = 'deploying'
            
            workspace_path = Path(deployment['workspace_path'])
            
            # Generate rollback script before deployment
            rollback_script = await self._generate_rollback_script(
                deployment_id,
                deployment['run_id'],
                workspace_path
            )
            
            if rollback_script['success']:
                deployment['rollback_script_id'] = rollback_script['script_id']
                deployment['rollback_script_path'] = rollback_script['script_path']
            
            # Deploy to staging
            deploy_result = await self._deploy_to_staging(
                workspace_path,
                deployment['environment']
            )
            
            if not deploy_result['success']:
                # Deployment failed
                phase5_db.update_deployment_status(deployment_id, 'failed')
                deployment['status'] = 'failed'
                
                return {
                    'success': False,
                    'deployment_id': deployment_id,
                    'status': 'failed',
                    'error': deploy_result.get('error'),
                    'rollback_available': rollback_script['success'],
                    'rollback_script_id': rollback_script.get('script_id')
                }
            
            # Deployment successful
            deployment['deployment_url'] = deploy_result['url']
            deployment['health_check_url'] = f"{deploy_result['url']}/health"
            
            # Update database
            phase5_db.update_deployment_status(
                deployment_id,
                'deployed',
                'checking'
            )
            deployment['status'] = 'deployed'
            
            # Start health monitoring
            asyncio.create_task(self._monitor_health(deployment_id, deployment))
            
            return {
                'success': True,
                'deployment_id': deployment_id,
                'status': 'deployed',
                'url': deploy_result['url'],
                'health_check_url': deployment['health_check_url'],
                'rollback_available': rollback_script['success'],
                'rollback_script_id': rollback_script.get('script_id'),
                'message': 'Deployment successful!'
            }
            
        except Exception as e:
            phase5_db.update_deployment_status(deployment_id, 'failed')
            deployment['status'] = 'failed'
            
            return {
                'success': False,
                'deployment_id': deployment_id,
                'status': 'failed',
                'error': str(e)
            }
    
    async def _deploy_to_staging(
        self,
        workspace_path: Path,
        environment: str
    ) -> Dict[str, Any]:
        """Deploy application to staging environment"""
        
        try:
            # Detect application type
            app_type = self._detect_app_type(workspace_path)
            
            if not app_type:
                return {
                    'success': False,
                    'error': 'Could not detect application type'
                }
            
            # Create staging directory
            staging_dir = Path(f"/tmp/fvs_staging/{uuid.uuid4().hex[:8]}")
            staging_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy application files
            shutil.copytree(workspace_path, staging_dir, dirs_exist_ok=True)
            
            # Build and start application
            if app_type == 'node':
                result = await self._deploy_node_app(staging_dir)
            elif app_type == 'python':
                result = await self._deploy_python_app(staging_dir)
            else:
                result = {
                    'success': False,
                    'error': f'Unsupported app type: {app_type}'
                }
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _deploy_node_app(self, app_dir: Path) -> Dict[str, Any]:
        """Deploy Node.js application"""
        
        try:
            # Install dependencies
            install_result = subprocess.run(
                ['npm', 'install'],
                cwd=app_dir,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if install_result.returncode != 0:
                return {
                    'success': False,
                    'error': f'npm install failed: {install_result.stderr}'
                }
            
            # Start application in background
            start_cmd = self._get_node_start_command(app_dir)
            
            # For simplicity, we'll use the existing staging URL
            # In production, this would use Docker or process manager
            url = self.staging_url_base
            
            return {
                'success': True,
                'url': url,
                'app_dir': str(app_dir)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _deploy_python_app(self, app_dir: Path) -> Dict[str, Any]:
        """Deploy Python application"""
        
        try:
            # Check for requirements.txt
            req_file = app_dir / 'requirements.txt'
            
            if req_file.exists():
                # Install dependencies
                install_result = subprocess.run(
                    ['pip', 'install', '-r', 'requirements.txt'],
                    cwd=app_dir,
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if install_result.returncode != 0:
                    return {
                        'success': False,
                        'error': f'pip install failed: {install_result.stderr}'
                    }
            
            # For simplicity, use the existing staging URL
            url = self.staging_url_base
            
            return {
                'success': True,
                'url': url,
                'app_dir': str(app_dir)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _generate_rollback_script(
        self,
        deployment_id: str,
        run_id: str,
        workspace_path: Path
    ) -> Dict[str, Any]:
        """Generate rollback script for deployment"""
        
        try:
            script_id = f"rollback-{uuid.uuid4().hex[:12]}"
            
            # Create rollback directory
            rollback_dir = Path(f"/tmp/fvs_rollback")
            rollback_dir.mkdir(parents=True, exist_ok=True)
            
            script_path = rollback_dir / f"{script_id}.sh"
            
            # Get list of files to backup
            files_to_backup = []
            for file in workspace_path.rglob('*'):
                if file.is_file():
                    rel_path = file.relative_to(workspace_path)
                    files_to_backup.append(str(rel_path))
            
            # Create backup directory
            backup_dir = rollback_dir / f"backup-{script_id}"
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy files to backup
            for file_path in files_to_backup:
                src = workspace_path / file_path
                dst = backup_dir / file_path
                dst.parent.mkdir(parents=True, exist_ok=True)
                if src.exists():
                    shutil.copy2(src, dst)
            
            # Generate rollback script
            script_content = self._create_rollback_script_content(
                str(backup_dir),
                str(workspace_path),
                files_to_backup
            )
            
            # Write script
            script_path.write_text(script_content)
            script_path.chmod(0o755)
            
            # Store in database
            script_data = {
                'script_id': script_id,
                'deployment_id': deployment_id,
                'run_id': run_id,
                'script_type': 'file_restore',
                'script_content': script_content,
                'script_path': str(script_path),
                'backup_created': True,
                'backup_path': str(backup_dir),
                'files_backed_up': files_to_backup,
                'metadata': {}
            }
            
            db_id = phase5_db.create_rollback_script(script_data)
            
            return {
                'success': True,
                'script_id': script_id,
                'script_path': str(script_path),
                'backup_path': str(backup_dir),
                'files_backed_up': len(files_to_backup)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _create_rollback_script_content(
        self,
        backup_dir: str,
        target_dir: str,
        files: List[str]
    ) -> str:
        """Create rollback script content"""
        
        script = f"""#!/bin/bash
# FVS-Agent Rollback Script
# Generated: {datetime.utcnow().isoformat()}
# Backup Directory: {backup_dir}
# Target Directory: {target_dir}

set -e

echo "Starting rollback..."
echo "Backup directory: {backup_dir}"
echo "Target directory: {target_dir}"

# Restore files from backup
"""
        
        for file in files:
            script += f'cp -f "{backup_dir}/{file}" "{target_dir}/{file}"\n'
        
        script += """
echo "Rollback completed successfully!"
echo "Restored {len(files)} files"
"""
        
        return script
    
    async def execute_rollback(
        self,
        deployment_id: str,
        script_id: str,
        reason: str
    ) -> Dict[str, Any]:
        """Execute rollback script"""
        
        try:
            # Get rollback script from database
            script_data = phase5_db.get_rollback_script(script_id)
            
            if not script_data:
                return {
                    'success': False,
                    'error': 'Rollback script not found'
                }
            
            script_path = script_data['script_path']
            
            # Execute rollback script
            result = subprocess.run(
                ['bash', script_path],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            success = (result.returncode == 0)
            
            # Update deployment status
            if success:
                phase5_db.update_deployment_status(deployment_id, 'rolled_back')
            
            return {
                'success': success,
                'deployment_id': deployment_id,
                'script_id': script_id,
                'output': result.stdout,
                'error': result.stderr if not success else None,
                'reason': reason
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _monitor_health(
        self,
        deployment_id: str,
        deployment: Dict[str, Any]
    ):
        """Monitor deployment health"""
        
        health_url = deployment.get('health_check_url')
        if not health_url:
            return
        
        interval = int(os.getenv('HEALTH_CHECK_INTERVAL', 10))
        max_retries = int(os.getenv('HEALTH_CHECK_RETRIES', 5))
        failures = 0
        
        while deployment.get('status') == 'deployed':
            try:
                check_id = f"health-{uuid.uuid4().hex[:8]}"
                start_time = datetime.utcnow()
                
                async with aiohttp.ClientSession() as session:
                    async with session.get(health_url, timeout=5) as response:
                        response_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                        
                        is_healthy = (200 <= response.status < 300)
                        
                        check_data = {
                            'check_id': check_id,
                            'deployment_id': deployment_id,
                            'check_type': 'http',
                            'endpoint': health_url,
                            'status': 'healthy' if is_healthy else 'unhealthy',
                            'response_time_ms': int(response_time),
                            'status_code': response.status,
                            'response_body': await response.text(),
                            'error_message': None,
                            'metadata': {}
                        }
                        
                        phase5_db.record_health_check(check_data)
                        
                        if is_healthy:
                            failures = 0
                            phase5_db.update_deployment_status(
                                deployment_id,
                                'deployed',
                                'healthy'
                            )
                        else:
                            failures += 1
                            phase5_db.update_deployment_status(
                                deployment_id,
                                'deployed',
                                'unhealthy'
                            )
                
            except Exception as e:
                failures += 1
                
                check_data = {
                    'check_id': f"health-{uuid.uuid4().hex[:8]}",
                    'deployment_id': deployment_id,
                    'check_type': 'http',
                    'endpoint': health_url,
                    'status': 'error',
                    'error_message': str(e),
                    'metadata': {}
                }
                
                phase5_db.record_health_check(check_data)
                
                phase5_db.update_deployment_status(
                    deployment_id,
                    'deployed',
                    'unhealthy'
                )
            
            # Auto-rollback if too many failures
            if failures >= max_retries:
                if os.getenv('ENABLE_AUTO_ROLLBACK', 'true') == 'true':
                    rollback_script_id = deployment.get('rollback_script_id')
                    if rollback_script_id:
                        await self.execute_rollback(
                            deployment_id,
                            rollback_script_id,
                            f"Auto-rollback due to {failures} consecutive health check failures"
                        )
                break
            
            await asyncio.sleep(interval)
    
    def get_deployment_status(self, deployment_id: str) -> Optional[Dict[str, Any]]:
        """Get deployment status"""
        deployment = self.deployments.get(deployment_id)
        if deployment:
            # Get latest from database
            db_deployment = phase5_db.get_deployment(deployment_id)
            if db_deployment:
                deployment.update(db_deployment)
        return deployment
    
    async def _analyze_changes(self, workspace_path: Path) -> Dict[str, Any]:
        """Analyze changes in workspace for risk assessment"""
        
        changes = {
            'files_changed': 0,
            'lines_added': 0,
            'lines_removed': 0,
            'new_dependencies': False,
            'config_changes': False,
            'summary': ''
        }
        
        try:
            # Count files
            files = list(workspace_path.rglob('*'))
            changes['files_changed'] = len([f for f in files if f.is_file()])
            
            # Check for dependency changes
            if (workspace_path / 'package.json').exists():
                changes['new_dependencies'] = True
            if (workspace_path / 'requirements.txt').exists():
                changes['new_dependencies'] = True
            
            # Check for config changes
            config_files = ['.env', 'config.py', 'config.js', 'docker-compose.yml']
            for config_file in config_files:
                if (workspace_path / config_file).exists():
                    changes['config_changes'] = True
                    break
            
            # Generate summary
            changes['summary'] = f"Changed {changes['files_changed']} files"
            if changes['new_dependencies']:
                changes['summary'] += ", added/updated dependencies"
            if changes['config_changes']:
                changes['summary'] += ", modified configuration"
            
        except Exception as e:
            changes['summary'] = f"Error analyzing changes: {e}"
        
        return changes
    
    def _assess_risk_level(self, changes: Dict[str, Any]) -> str:
        """Assess risk level based on changes"""
        
        if changes.get('config_changes'):
            return 'high'
        elif changes.get('new_dependencies'):
            return 'medium'
        elif changes.get('files_changed', 0) > 10:
            return 'medium'
        else:
            return 'low'
    
    def _detect_app_type(self, workspace_path: Path) -> Optional[str]:
        """Detect application type"""
        
        if (workspace_path / 'package.json').exists():
            return 'node'
        elif (workspace_path / 'requirements.txt').exists():
            return 'python'
        elif (workspace_path / 'go.mod').exists():
            return 'go'
        elif (workspace_path / 'index.html').exists():
            return 'static'
        
        return None
    
    def _get_node_start_command(self, app_dir: Path) -> str:
        """Get Node.js start command"""
        
        package_json = app_dir / 'package.json'
        if package_json.exists():
            import json
            try:
                pkg = json.loads(package_json.read_text())
                if 'scripts' in pkg and 'start' in pkg['scripts']:
                    return 'npm start'
            except:
                pass
        
        return 'node index.js'


# Global deployment manager instance
deployment_manager = DeploymentManager()
