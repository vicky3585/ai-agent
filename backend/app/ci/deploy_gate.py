
"""Deploy Gate - Ensures CI checks pass before allowing deployment"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from .ci_runner import CIRunSummary, CIStatus
from .ci_config import CIConfig

logger = logging.getLogger(__name__)


class DeployGateError(Exception):
    """Raised when deployment is blocked by deploy gate"""
    pass


class DeployGate:
    """
    Deploy Gate - Validates that all CI checks pass before allowing deployment
    """
    
    def __init__(self, ci_config: CIConfig):
        """
        Initialize deploy gate
        
        Args:
            ci_config: CI configuration
        """
        self.ci_config = ci_config
        self.last_ci_run: Optional[CIRunSummary] = None
        self.ci_cache_timeout = timedelta(minutes=30)  # Cache CI results for 30 mins
    
    def check_deployment_allowed(
        self,
        ci_summary: Optional[CIRunSummary] = None,
        force: bool = False
    ) -> Dict[str, Any]:
        """
        Check if deployment is allowed based on CI results
        
        Args:
            ci_summary: CI run summary to validate
            force: If True, bypass checks (requires approval)
            
        Returns:
            Dict with gate decision and details
            
        Raises:
            DeployGateError: If deployment is not allowed
        """
        if force:
            logger.warning("⚠️ Deploy gate bypassed with force flag (requires approval)")
            return {
                "allowed": True,
                "bypassed": True,
                "reason": "Force flag enabled - deployment allowed but requires approval",
                "checks_passed": False
            }
        
        # Use provided summary or cached
        summary = ci_summary or self.last_ci_run
        
        if not summary:
            raise DeployGateError(
                "No CI run results available. Run CI checks before deploying."
            )
        
        # Check if CI results are too old
        if summary.completed_at:
            age = datetime.utcnow() - summary.completed_at
            if age > self.ci_cache_timeout:
                raise DeployGateError(
                    f"CI results are stale ({age.total_seconds() / 60:.1f} minutes old). "
                    f"Re-run CI checks before deploying."
                )
        
        # Check if all required checks passed
        if not summary.can_deploy:
            failed_checks = [
                r for r in summary.results
                if r.required and r.failed
            ]
            
            failure_details = "\n".join([
                f"  - {check.check_name}: {check.error or 'Failed'}"
                for check in failed_checks
            ])
            
            raise DeployGateError(
                f"Deployment blocked: {len(failed_checks)} required check(s) failed:\n"
                f"{failure_details}\n\n"
                f"Fix the issues and re-run CI checks before deploying."
            )
        
        logger.info("✅ Deploy gate passed - all required CI checks passed")
        
        return {
            "allowed": True,
            "bypassed": False,
            "reason": "All required CI checks passed",
            "checks_passed": True,
            "summary": {
                "total_checks": summary.total_checks,
                "passed": summary.passed,
                "failed": summary.failed,
                "duration": summary.total_duration
            }
        }
    
    def update_ci_results(self, ci_summary: CIRunSummary) -> None:
        """
        Update cached CI results
        
        Args:
            ci_summary: New CI run summary
        """
        self.last_ci_run = ci_summary
        logger.info(f"Updated deploy gate with CI run {ci_summary.run_id}")
    
    def clear_cache(self) -> None:
        """Clear cached CI results"""
        self.last_ci_run = None
        logger.info("Cleared deploy gate cache")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current deploy gate status"""
        if not self.last_ci_run:
            return {
                "ready": False,
                "reason": "No CI results available",
                "last_run": None
            }
        
        age = None
        if self.last_ci_run.completed_at:
            age = (datetime.utcnow() - self.last_ci_run.completed_at).total_seconds()
        
        is_stale = age and age > self.ci_cache_timeout.total_seconds()
        
        return {
            "ready": self.last_ci_run.can_deploy and not is_stale,
            "can_deploy": self.last_ci_run.can_deploy,
            "is_stale": is_stale,
            "age_seconds": age,
            "last_run": {
                "run_id": self.last_ci_run.run_id,
                "passed": self.last_ci_run.passed,
                "failed": self.last_ci_run.failed,
                "total_checks": self.last_ci_run.total_checks,
                "completed_at": self.last_ci_run.completed_at.isoformat() if self.last_ci_run.completed_at else None
            }
        }
    
    def get_blocking_issues(self) -> list:
        """Get list of issues blocking deployment"""
        if not self.last_ci_run:
            return ["No CI results available"]
        
        issues = []
        
        # Check age
        if self.last_ci_run.completed_at:
            age = datetime.utcnow() - self.last_ci_run.completed_at
            if age > self.ci_cache_timeout:
                issues.append(f"CI results are stale ({age.total_seconds() / 60:.1f} minutes old)")
        
        # Check failed checks
        for result in self.last_ci_run.results:
            if result.required and result.failed:
                issues.append(f"{result.check_name} failed: {result.error or 'Unknown error'}")
        
        return issues
    
    def generate_approval_context(self) -> Dict[str, Any]:
        """Generate context for approval gate integration"""
        status = self.get_status()
        issues = self.get_blocking_issues()
        
        return {
            "operation": "deploy",
            "description": "Deploy application after CI checks",
            "risk_level": "low" if status["ready"] else "high",
            "details": {
                "ci_status": status,
                "blocking_issues": issues,
                "required_checks": len(self.ci_config.get_required_checks()),
                "total_checks": len(self.ci_config.get_enabled_checks())
            },
            "recommendation": "approve" if status["ready"] else "reject"
        }
