
"""Preview Manager - Manages Docker preview instances"""

import asyncio
import logging
import uuid
from typing import Dict, Optional, Any, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)


class PreviewStatus(str, Enum):
    """Preview instance status"""
    STARTING = "starting"
    RUNNING = "running"
    STOPPED = "stopped"
    ERROR = "error"
    BUILDING = "building"


@dataclass
class PreviewInstance:
    """A preview instance running in Docker"""
    
    id: str
    run_id: str
    workspace_path: str
    container_id: Optional[str] = None
    container_name: Optional[str] = None
    status: PreviewStatus = PreviewStatus.STARTING
    port: Optional[int] = None
    preview_url: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    error: Optional[str] = None
    build_logs: List[str] = field(default_factory=list)
    runtime_logs: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "run_id": self.run_id,
            "workspace_path": self.workspace_path,
            "container_id": self.container_id,
            "container_name": self.container_name,
            "status": self.status.value,
            "port": self.port,
            "preview_url": self.preview_url,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "stopped_at": self.stopped_at.isoformat() if self.stopped_at else None,
            "error": self.error,
            "metadata": self.metadata
        }


class PreviewManager:
    """Manages preview instances"""
    
    def __init__(self, base_port: int = 8100):
        """
        Initialize preview manager
        
        Args:
            base_port: Base port for preview instances
        """
        self.base_port = base_port
        self.instances: Dict[str, PreviewInstance] = {}
        self.port_allocations: Dict[int, str] = {}  # port -> instance_id
        self.max_instances = 10
        
        logger.info(f"PreviewManager initialized with base port {base_port}")
    
    def _allocate_port(self) -> Optional[int]:
        """Allocate an available port"""
        for offset in range(self.max_instances):
            port = self.base_port + offset
            if port not in self.port_allocations:
                return port
        return None
    
    def _detect_app_type(self, workspace_path: Path) -> str:
        """Detect application type to determine how to run it"""
        # Node.js/JavaScript
        if (workspace_path / "package.json").exists():
            return "nodejs"
        
        # Python
        if (workspace_path / "requirements.txt").exists() or \
           (workspace_path / "app.py").exists() or \
           (workspace_path / "main.py").exists():
            return "python"
        
        # Go
        if (workspace_path / "go.mod").exists():
            return "go"
        
        # Static HTML
        if (workspace_path / "index.html").exists():
            return "static"
        
        return "unknown"
    
    def _get_start_command(self, app_type: str, workspace_path: Path) -> str:
        """Get command to start the application"""
        if app_type == "nodejs":
            # Check package.json for start script
            import json
            try:
                with open(workspace_path / "package.json") as f:
                    pkg = json.load(f)
                    if "scripts" in pkg and "start" in pkg["scripts"]:
                        return "npm start"
                    elif "scripts" in pkg and "dev" in pkg["scripts"]:
                        return "npm run dev"
            except:
                pass
            return "npm start"
        
        elif app_type == "python":
            # Check for common Python web frameworks
            if (workspace_path / "app.py").exists():
                return "python app.py"
            elif (workspace_path / "main.py").exists():
                return "python main.py"
            return "python -m http.server 8000"
        
        elif app_type == "go":
            return "go run ."
        
        elif app_type == "static":
            return "python -m http.server 8000"
        
        return "echo 'Unknown app type'"
    
    async def create_preview(self, run_id: str, workspace_path: str) -> PreviewInstance:
        """
        Create a new preview instance
        
        Args:
            run_id: Run ID associated with this preview
            workspace_path: Path to workspace directory
            
        Returns:
            PreviewInstance
        """
        if len(self.instances) >= self.max_instances:
            raise RuntimeError(f"Maximum {self.max_instances} preview instances reached")
        
        # Allocate port
        port = self._allocate_port()
        if not port:
            raise RuntimeError("No available ports for preview")
        
        # Create instance
        instance_id = f"preview_{uuid.uuid4().hex[:8]}"
        container_name = f"fvs_preview_{run_id}_{instance_id}"
        
        instance = PreviewInstance(
            id=instance_id,
            run_id=run_id,
            workspace_path=workspace_path,
            container_name=container_name,
            port=port,
            preview_url=f"http://localhost:{port}"
        )
        
        self.instances[instance_id] = instance
        self.port_allocations[port] = instance_id
        
        logger.info(f"Created preview instance {instance_id} on port {port}")
        
        return instance
    
    async def start_preview(self, instance_id: str) -> bool:
        """
        Start a preview instance
        
        Args:
            instance_id: Preview instance ID
            
        Returns:
            True if started successfully
        """
        instance = self.instances.get(instance_id)
        if not instance:
            logger.error(f"Preview instance {instance_id} not found")
            return False
        
        try:
            instance.status = PreviewStatus.BUILDING
            workspace_path = Path(instance.workspace_path)
            
            # Detect app type
            app_type = self._detect_app_type(workspace_path)
            instance.metadata["app_type"] = app_type
            
            logger.info(f"Starting preview {instance_id} (type: {app_type})")
            
            # Get start command
            start_cmd = self._get_start_command(app_type, workspace_path)
            instance.metadata["start_command"] = start_cmd
            
            # For simplicity, we'll use docker run instead of docker-compose
            # In production, you might want to use docker-compose for more complex setups
            
            docker_cmd = [
                "docker", "run",
                "-d",  # Detached
                "--name", instance.container_name,
                "-p", f"{instance.port}:8000",  # Map port
                "-v", f"{workspace_path}:/workspace",  # Mount workspace
                "-w", "/workspace",  # Working directory
                "--rm",  # Auto-remove on stop
            ]
            
            # Choose base image based on app type
            if app_type == "nodejs":
                docker_cmd.extend(["node:18-alpine", "sh", "-c", f"npm install && {start_cmd}"])
            elif app_type == "python":
                docker_cmd.extend(["python:3.11-alpine", "sh", "-c", f"pip install -r requirements.txt 2>/dev/null || true && {start_cmd}"])
            elif app_type == "go":
                docker_cmd.extend(["golang:1.21-alpine", "sh", "-c", start_cmd])
            elif app_type == "static":
                docker_cmd.extend(["python:3.11-alpine", "sh", "-c", "python -m http.server 8000"])
            else:
                raise ValueError(f"Unsupported app type: {app_type}")
            
            # Start container
            process = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                instance.container_id = stdout.decode().strip()
                instance.status = PreviewStatus.RUNNING
                instance.started_at = datetime.utcnow()
                
                logger.info(f"✅ Preview {instance_id} started (container: {instance.container_id[:12]})")
                
                # Start log collection in background
                asyncio.create_task(self._collect_logs(instance_id))
                
                return True
            else:
                error = stderr.decode()
                instance.status = PreviewStatus.ERROR
                instance.error = error
                logger.error(f"Failed to start preview {instance_id}: {error}")
                return False
        
        except Exception as e:
            instance.status = PreviewStatus.ERROR
            instance.error = str(e)
            logger.error(f"Error starting preview {instance_id}: {e}")
            return False
    
    async def stop_preview(self, instance_id: str) -> bool:
        """
        Stop a preview instance
        
        Args:
            instance_id: Preview instance ID
            
        Returns:
            True if stopped successfully
        """
        instance = self.instances.get(instance_id)
        if not instance:
            return False
        
        try:
            if instance.container_id:
                # Stop container
                process = await asyncio.create_subprocess_exec(
                    "docker", "stop", instance.container_id,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await process.communicate()
            
            instance.status = PreviewStatus.STOPPED
            instance.stopped_at = datetime.utcnow()
            
            # Free port
            if instance.port and instance.port in self.port_allocations:
                del self.port_allocations[instance.port]
            
            logger.info(f"Stopped preview {instance_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error stopping preview {instance_id}: {e}")
            return False
    
    async def _collect_logs(self, instance_id: str):
        """Collect logs from a running container"""
        instance = self.instances.get(instance_id)
        if not instance or not instance.container_id:
            return
        
        try:
            process = await asyncio.create_subprocess_exec(
                "docker", "logs", "-f", instance.container_id,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Read logs in background
            while instance.status == PreviewStatus.RUNNING:
                try:
                    line = await asyncio.wait_for(
                        process.stdout.readline(),
                        timeout=1.0
                    )
                    if line:
                        log_line = line.decode('utf-8', errors='replace').strip()
                        instance.runtime_logs.append(log_line)
                        
                        # Keep only last 1000 lines
                        if len(instance.runtime_logs) > 1000:
                            instance.runtime_logs = instance.runtime_logs[-1000:]
                except asyncio.TimeoutError:
                    continue
                except:
                    break
        
        except Exception as e:
            logger.error(f"Error collecting logs for {instance_id}: {e}")
    
    async def get_logs(self, instance_id: str, tail: int = 100) -> List[str]:
        """
        Get logs from a preview instance
        
        Args:
            instance_id: Preview instance ID
            tail: Number of recent lines to return
            
        Returns:
            List of log lines
        """
        instance = self.instances.get(instance_id)
        if not instance:
            return []
        
        return instance.runtime_logs[-tail:]
    
    async def get_health_status(self, instance_id: str) -> Dict[str, Any]:
        """
        Get health status of a preview instance
        
        Args:
            instance_id: Preview instance ID
            
        Returns:
            Health status dictionary
        """
        instance = self.instances.get(instance_id)
        if not instance:
            return {"healthy": False, "reason": "Instance not found"}
        
        if instance.status != PreviewStatus.RUNNING:
            return {"healthy": False, "reason": f"Status: {instance.status.value}"}
        
        if not instance.container_id:
            return {"healthy": False, "reason": "No container ID"}
        
        try:
            # Check if container is still running
            process = await asyncio.create_subprocess_exec(
                "docker", "inspect",
                "--format", "{{.State.Running}}",
                instance.container_id,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, _ = await process.communicate()
            is_running = stdout.decode().strip() == "true"
            
            if not is_running:
                instance.status = PreviewStatus.STOPPED
                return {"healthy": False, "reason": "Container stopped"}
            
            return {
                "healthy": True,
                "status": instance.status.value,
                "uptime": (datetime.utcnow() - instance.started_at).total_seconds() if instance.started_at else 0
            }
        
        except Exception as e:
            logger.error(f"Error checking health for {instance_id}: {e}")
            return {"healthy": False, "reason": str(e)}
    
    def get_instance(self, instance_id: str) -> Optional[PreviewInstance]:
        """Get a preview instance by ID"""
        return self.instances.get(instance_id)
    
    def get_instance_by_run_id(self, run_id: str) -> Optional[PreviewInstance]:
        """Get preview instance by run ID"""
        for instance in self.instances.values():
            if instance.run_id == run_id:
                return instance
        return None
    
    def list_instances(self) -> List[PreviewInstance]:
        """List all preview instances"""
        return list(self.instances.values())
    
    async def cleanup_instance(self, instance_id: str) -> bool:
        """
        Stop and remove a preview instance
        
        Args:
            instance_id: Preview instance ID
            
        Returns:
            True if cleaned up successfully
        """
        await self.stop_preview(instance_id)
        
        if instance_id in self.instances:
            del self.instances[instance_id]
        
        return True
    
    async def cleanup_all(self):
        """Stop and cleanup all preview instances"""
        logger.info("Cleaning up all preview instances...")
        
        for instance_id in list(self.instances.keys()):
            await self.cleanup_instance(instance_id)
        
        logger.info("All preview instances cleaned up")
