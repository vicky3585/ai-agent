
"""CI Runner - Execute CI checks and report results"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from .ci_config import CIConfig, CICheck

logger = logging.getLogger(__name__)


class CIStatus(str, Enum):
    """CI check status"""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"


@dataclass
class CIResult:
    """Result of a CI check execution"""
    
    check_name: str
    check_type: str
    status: CIStatus
    command: str
    output: str = ""
    error: str = ""
    exit_code: Optional[int] = None
    duration: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    required: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def passed(self) -> bool:
        """Check if the result passed"""
        return self.status == CIStatus.PASSED
    
    @property
    def failed(self) -> bool:
        """Check if the result failed"""
        return self.status in [CIStatus.FAILED, CIStatus.TIMEOUT]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "check_name": self.check_name,
            "check_type": self.check_type,
            "status": self.status.value,
            "command": self.command,
            "output": self.output,
            "error": self.error,
            "exit_code": self.exit_code,
            "duration": self.duration,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "required": self.required,
            "metadata": self.metadata
        }


@dataclass
class CIRunSummary:
    """Summary of a complete CI run"""
    
    run_id: str
    workspace_path: str
    total_checks: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    timeout: int = 0
    total_duration: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    results: List[CIResult] = field(default_factory=list)
    
    @property
    def all_passed(self) -> bool:
        """Check if all required checks passed"""
        for result in self.results:
            if result.required and result.failed:
                return False
        return True
    
    @property
    def can_deploy(self) -> bool:
        """Check if deployment is allowed (all required checks passed)"""
        return self.all_passed
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "run_id": self.run_id,
            "workspace_path": self.workspace_path,
            "total_checks": self.total_checks,
            "passed": self.passed,
            "failed": self.failed,
            "skipped": self.skipped,
            "timeout": self.timeout,
            "total_duration": self.total_duration,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "all_passed": self.all_passed,
            "can_deploy": self.can_deploy,
            "results": [r.to_dict() for r in self.results]
        }


class CIRunner:
    """CI Runner - Executes CI checks"""
    
    def __init__(self, config: CIConfig):
        """
        Initialize CI runner
        
        Args:
            config: CI configuration
        """
        self.config = config
        self.workspace_path = Path(config.workspace_path)
    
    async def run_all_checks(self, run_id: str) -> CIRunSummary:
        """
        Run all enabled CI checks
        
        Args:
            run_id: Unique identifier for this CI run
            
        Returns:
            CIRunSummary with results
        """
        logger.info(f"Starting CI run {run_id} in {self.workspace_path}")
        
        summary = CIRunSummary(
            run_id=run_id,
            workspace_path=str(self.workspace_path),
            started_at=datetime.utcnow()
        )
        
        # Get checks to run
        checks = self.config.get_enabled_checks()
        summary.total_checks = len(checks)
        
        if not checks:
            logger.warning("No enabled CI checks to run")
            summary.completed_at = datetime.utcnow()
            return summary
        
        # Run each check
        for check in checks:
            result = await self.run_check(check)
            summary.results.append(result)
            
            # Update counters
            if result.status == CIStatus.PASSED:
                summary.passed += 1
            elif result.status == CIStatus.FAILED:
                summary.failed += 1
            elif result.status == CIStatus.SKIPPED:
                summary.skipped += 1
            elif result.status == CIStatus.TIMEOUT:
                summary.timeout += 1
            
            summary.total_duration += result.duration
        
        summary.completed_at = datetime.utcnow()
        
        logger.info(
            f"CI run {run_id} completed: "
            f"{summary.passed} passed, {summary.failed} failed, "
            f"{summary.skipped} skipped in {summary.total_duration:.2f}s"
        )
        
        return summary
    
    async def run_check(self, check: CICheck) -> CIResult:
        """
        Run a single CI check
        
        Args:
            check: CI check to run
            
        Returns:
            CIResult with execution results
        """
        logger.info(f"Running CI check: {check.name}")
        
        result = CIResult(
            check_name=check.name,
            check_type=check.check_type.value,
            status=CIStatus.RUNNING,
            command=check.command,
            required=check.required,
            started_at=datetime.utcnow()
        )
        
        start_time = time.time()
        
        try:
            # Prepare working directory
            work_dir = self.workspace_path / check.working_dir
            if not work_dir.exists():
                logger.warning(f"Working directory does not exist: {work_dir}")
                result.status = CIStatus.SKIPPED
                result.error = f"Working directory not found: {work_dir}"
                result.completed_at = datetime.utcnow()
                result.duration = time.time() - start_time
                return result
            
            # Prepare environment
            env = check.env_vars or {}
            
            # Execute command
            process = await asyncio.create_subprocess_shell(
                check.command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(work_dir),
                env={**env} if env else None
            )
            
            # Wait with timeout
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=check.timeout
                )
                
                result.output = stdout.decode('utf-8', errors='replace')
                result.error = stderr.decode('utf-8', errors='replace')
                result.exit_code = process.returncode
                
                # Determine status
                if process.returncode == 0:
                    result.status = CIStatus.PASSED
                    logger.info(f"✅ {check.name} passed")
                else:
                    result.status = CIStatus.FAILED
                    logger.warning(f"❌ {check.name} failed (exit code: {process.returncode})")
            
            except asyncio.TimeoutError:
                # Kill process
                try:
                    process.kill()
                    await process.wait()
                except:
                    pass
                
                result.status = CIStatus.TIMEOUT
                result.error = f"Check timed out after {check.timeout}s"
                logger.warning(f"⏱️ {check.name} timed out")
        
        except Exception as e:
            result.status = CIStatus.FAILED
            result.error = str(e)
            logger.error(f"Error running check {check.name}: {e}")
        
        finally:
            result.completed_at = datetime.utcnow()
            result.duration = time.time() - start_time
        
        return result
    
    async def run_required_checks_only(self, run_id: str) -> CIRunSummary:
        """
        Run only required CI checks
        
        Args:
            run_id: Unique identifier for this CI run
            
        Returns:
            CIRunSummary with results
        """
        logger.info(f"Starting required CI checks for run {run_id}")
        
        summary = CIRunSummary(
            run_id=run_id,
            workspace_path=str(self.workspace_path),
            started_at=datetime.utcnow()
        )
        
        # Get required checks
        checks = self.config.get_required_checks()
        summary.total_checks = len(checks)
        
        if not checks:
            logger.info("No required CI checks configured")
            summary.completed_at = datetime.utcnow()
            return summary
        
        # Run each check
        for check in checks:
            result = await self.run_check(check)
            summary.results.append(result)
            
            # Update counters
            if result.status == CIStatus.PASSED:
                summary.passed += 1
            elif result.status == CIStatus.FAILED:
                summary.failed += 1
                # Stop on first required check failure for efficiency
                logger.warning(f"Required check '{check.name}' failed, stopping CI run")
                break
            elif result.status == CIStatus.TIMEOUT:
                summary.timeout += 1
                break
            
            summary.total_duration += result.duration
        
        summary.completed_at = datetime.utcnow()
        
        return summary
