"""Phase 5: Enhanced Run Report with Deployment Integration"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum
import json


class DeployStatus(str, Enum):
    """Deployment status"""
    PENDING = "pending"
    APPROVAL_REQUESTED = "approval_requested"
    APPROVED = "approved"
    DEPLOYING = "deploying"
    DEPLOYED = "deployed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class Decision(BaseModel):
    """Agent decision during execution"""
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    decision_type: str  # "tool_choice", "retry", "approach_change", etc.
    reasoning: str
    action_taken: str
    outcome: Optional[str] = None


class FileChange(BaseModel):
    """Detailed file change with diff"""
    path: str
    operation: str  # "created", "modified", "deleted"
    old_content: Optional[str] = None
    new_content: Optional[str] = None
    diff: Optional[str] = None  # Unified diff format
    lines_added: int = 0
    lines_removed: int = 0
    language: Optional[str] = None


class TestResultDetail(BaseModel):
    """Detailed test execution result"""
    framework: str  # "jest", "pytest", "go test", etc.
    command: str
    exit_code: int
    passed: bool
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    skipped_tests: int = 0
    duration_seconds: float = 0.0
    output: str
    error_details: Optional[str] = None
    failed_test_names: List[str] = []


class AgentLog(BaseModel):
    """Agent execution log entry"""
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    level: str  # "info", "warning", "error"
    message: str
    context: Optional[Dict[str, Any]] = None


class Phase5RunReport(BaseModel):
    """Enhanced run report with Phase 5 deployment features"""
    
    # Basic information
    run_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    prompt: str
    
    # Decisions made during the run
    decisions: List[Decision] = []
    
    # Files changed with diffs
    files_changed: List[FileChange] = []
    
    # Test results
    test_results: TestResultDetail = Field(
        default_factory=lambda: TestResultDetail(
            framework="none",
            command="",
            exit_code=0,
            passed=False,
            output=""
        )
    )
    
    # Preview information
    preview_url: Optional[str] = None
    preview_started_at: Optional[datetime] = None
    preview_status: Optional[str] = None
    
    # Deployment status
    deploy_status: DeployStatus = DeployStatus.PENDING
    deployment_id: Optional[str] = None
    deployment_url: Optional[str] = None
    deployment_environment: Optional[str] = None
    
    # Rollback information
    rollback_script_path: Optional[str] = None
    rollback_available: bool = False
    rollback_script_id: Optional[str] = None
    
    # Agent logs and retry attempts
    agent_logs: List[AgentLog] = []
    retry_attempts: int = 0
    max_retries: int = 3
    
    # Error information
    error_messages: List[str] = []
    
    # Final outcome
    status: str  # "completed", "failed", "cancelled"
    outcome_summary: str = ""
    success: bool = False
    
    # Timing information
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    
    # Metadata
    metadata: Dict[str, Any] = {}
    
    class Config:
        use_enum_values = True
    
    def add_decision(self, decision_type: str, reasoning: str, action_taken: str, outcome: Optional[str] = None):
        """Add a decision to the report"""
        decision = Decision(
            decision_type=decision_type,
            reasoning=reasoning,
            action_taken=action_taken,
            outcome=outcome
        )
        self.decisions.append(decision)
    
    def add_file_change(self, path: str, operation: str, old_content: Optional[str] = None, 
                       new_content: Optional[str] = None, diff: Optional[str] = None):
        """Add a file change to the report"""
        # Calculate lines added/removed from diff if available
        lines_added = 0
        lines_removed = 0
        if diff:
            for line in diff.split('\n'):
                if line.startswith('+') and not line.startswith('+++'):
                    lines_added += 1
                elif line.startswith('-') and not line.startswith('---'):
                    lines_removed += 1
        
        file_change = FileChange(
            path=path,
            operation=operation,
            old_content=old_content,
            new_content=new_content,
            diff=diff,
            lines_added=lines_added,
            lines_removed=lines_removed,
            language=self._detect_language(path)
        )
        self.files_changed.append(file_change)
    
    def add_log(self, level: str, message: str, context: Optional[Dict[str, Any]] = None):
        """Add an agent log entry"""
        log = AgentLog(level=level, message=message, context=context)
        self.agent_logs.append(log)
    
    def add_error(self, error_message: str):
        """Add an error message"""
        self.error_messages.append(error_message)
        self.add_log("error", error_message)
    
    def complete(self, status: str, outcome_summary: str):
        """Mark the report as complete"""
        self.status = status
        self.outcome_summary = outcome_summary
        self.success = (status == "completed")
        self.completed_at = datetime.utcnow()
        self.duration_seconds = (self.completed_at - self.started_at).total_seconds()
    
    def to_json(self, pretty: bool = True) -> str:
        """Export report as JSON"""
        indent = 2 if pretty else None
        return self.model_dump_json(indent=indent)
    
    def to_dict(self) -> Dict[str, Any]:
        """Export report as dictionary"""
        return self.model_dump()
    
    def to_markdown(self) -> str:
        """Export report as Markdown"""
        md_parts = []
        
        # Header
        md_parts.append(f"# Run Report: {self.run_id}")
        md_parts.append(f"\n**Timestamp:** {self.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        md_parts.append(f"\n**Status:** {self._status_badge(self.status)}")
        md_parts.append(f"\n**Duration:** {self._format_duration(self.duration_seconds)}")
        md_parts.append(f"\n---\n")
        
        # Prompt
        md_parts.append(f"## 📋 Task Description\n")
        md_parts.append(f"```\n{self.prompt}\n```\n")
        
        # Outcome Summary
        md_parts.append(f"## 📊 Outcome Summary\n")
        md_parts.append(f"{self.outcome_summary}\n")
        
        # Decisions
        if self.decisions:
            md_parts.append(f"## 🧠 Decisions Made ({len(self.decisions)})\n")
            for i, decision in enumerate(self.decisions, 1):
                md_parts.append(f"### Decision {i}: {decision.decision_type}")
                md_parts.append(f"**Time:** {decision.timestamp.strftime('%H:%M:%S')}")
                md_parts.append(f"**Reasoning:** {decision.reasoning}")
                md_parts.append(f"**Action:** {decision.action_taken}")
                if decision.outcome:
                    md_parts.append(f"**Outcome:** {decision.outcome}")
                md_parts.append("")
        
        # File Changes
        if self.files_changed:
            md_parts.append(f"## 📝 Files Changed ({len(self.files_changed)})\n")
            for file_change in self.files_changed:
                operation_icon = {"created": "✨", "modified": "✏️", "deleted": "🗑️"}.get(file_change.operation, "📄")
                md_parts.append(f"### {operation_icon} {file_change.path}")
                md_parts.append(f"**Operation:** {file_change.operation}")
                md_parts.append(f"**Changes:** +{file_change.lines_added} -{file_change.lines_removed} lines")
                
                if file_change.diff:
                    md_parts.append(f"\n```diff\n{file_change.diff}\n```\n")
                else:
                    md_parts.append("")
        
        # Test Results
        if self.test_results.total_tests > 0:
            md_parts.append(f"## 🧪 Test Results\n")
            pass_icon = "✅" if self.test_results.passed else "❌"
            md_parts.append(f"{pass_icon} **Status:** {'PASSED' if self.test_results.passed else 'FAILED'}")
            md_parts.append(f"**Framework:** {self.test_results.framework}")
            md_parts.append(f"**Command:** `{self.test_results.command}`")
            md_parts.append(f"**Results:**")
            md_parts.append(f"- ✅ Passed: {self.test_results.passed_tests}")
            md_parts.append(f"- ❌ Failed: {self.test_results.failed_tests}")
            md_parts.append(f"- ⏭️ Skipped: {self.test_results.skipped_tests}")
            md_parts.append(f"- 📊 Total: {self.test_results.total_tests}")
            md_parts.append(f"- ⏱️ Duration: {self.test_results.duration_seconds:.2f}s")
            
            if self.test_results.failed_test_names:
                md_parts.append(f"\n**Failed Tests:**")
                for test_name in self.test_results.failed_test_names:
                    md_parts.append(f"- {test_name}")
            
            if self.test_results.output:
                md_parts.append(f"\n**Output:**\n```\n{self.test_results.output}\n```\n")
        
        # Preview Information
        if self.preview_url:
            md_parts.append(f"## 🔍 Preview\n")
            md_parts.append(f"**URL:** [{self.preview_url}]({self.preview_url})")
            md_parts.append(f"**Status:** {self.preview_status or 'unknown'}")
            if self.preview_started_at:
                md_parts.append(f"**Started:** {self.preview_started_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            md_parts.append("")
        
        # Deployment Information
        md_parts.append(f"## 🚀 Deployment Status\n")
        md_parts.append(f"**Status:** {self._deploy_status_badge(self.deploy_status)}")
        if self.deployment_id:
            md_parts.append(f"**Deployment ID:** {self.deployment_id}")
        if self.deployment_url:
            md_parts.append(f"**Deployment URL:** [{self.deployment_url}]({self.deployment_url})")
        if self.deployment_environment:
            md_parts.append(f"**Environment:** {self.deployment_environment}")
        md_parts.append("")
        
        # Rollback Information
        if self.rollback_available:
            md_parts.append(f"## ⏮️ Rollback Information\n")
            md_parts.append(f"**Rollback Available:** ✅ Yes")
            md_parts.append(f"**Script Path:** `{self.rollback_script_path}`")
            if self.rollback_script_id:
                md_parts.append(f"**Script ID:** {self.rollback_script_id}")
            md_parts.append("")
        
        # Retry Attempts
        if self.retry_attempts > 0:
            md_parts.append(f"## 🔄 Retry Attempts\n")
            md_parts.append(f"**Total Retries:** {self.retry_attempts} / {self.max_retries}")
            md_parts.append("")
        
        # Error Messages
        if self.error_messages:
            md_parts.append(f"## ❌ Errors ({len(self.error_messages)})\n")
            for i, error in enumerate(self.error_messages, 1):
                md_parts.append(f"{i}. {error}")
            md_parts.append("")
        
        # Agent Logs
        if self.agent_logs:
            md_parts.append(f"## 📋 Agent Logs ({len(self.agent_logs)})\n")
            md_parts.append(f"```")
            for log in self.agent_logs[-50:]:  # Last 50 logs
                level_icon = {"info": "ℹ️", "warning": "⚠️", "error": "❌"}.get(log.level, "•")
                time_str = log.timestamp.strftime('%H:%M:%S')
                md_parts.append(f"[{time_str}] {level_icon} {log.message}")
            md_parts.append(f"```\n")
        
        # Metadata
        if self.metadata:
            md_parts.append(f"## 📎 Metadata\n")
            md_parts.append(f"```json\n{json.dumps(self.metadata, indent=2)}\n```\n")
        
        # Footer
        md_parts.append(f"---\n")
        md_parts.append(f"*Report generated by FVS-Agent Phase 5*")
        
        return "\n".join(md_parts)
    
    def _status_badge(self, status: str) -> str:
        """Generate status badge"""
        badges = {
            "completed": "✅ Completed",
            "failed": "❌ Failed",
            "cancelled": "⚠️ Cancelled",
            "running": "🔄 Running"
        }
        return badges.get(status, status)
    
    def _deploy_status_badge(self, status: str) -> str:
        """Generate deployment status badge"""
        badges = {
            "pending": "⏳ Pending",
            "approval_requested": "🔔 Approval Requested",
            "approved": "✅ Approved",
            "deploying": "🚀 Deploying",
            "deployed": "✅ Deployed",
            "failed": "❌ Failed",
            "rolled_back": "⏮️ Rolled Back"
        }
        return badges.get(status, status)
    
    def _format_duration(self, seconds: Optional[float]) -> str:
        """Format duration in human-readable format"""
        if seconds is None:
            return "N/A"
        
        if seconds < 60:
            return f"{seconds:.2f}s"
        elif seconds < 3600:
            minutes = int(seconds // 60)
            secs = seconds % 60
            return f"{minutes}m {secs:.0f}s"
        else:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            return f"{hours}h {minutes}m"
    
    def _detect_language(self, file_path: str) -> Optional[str]:
        """Detect programming language from file extension"""
        ext_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.jsx': 'javascript',
            '.ts': 'typescript',
            '.tsx': 'typescript',
            '.go': 'go',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.rs': 'rust',
            '.rb': 'ruby',
            '.php': 'php',
            '.html': 'html',
            '.css': 'css',
            '.json': 'json',
            '.yaml': 'yaml',
            '.yml': 'yaml',
            '.md': 'markdown',
        }
        
        for ext, lang in ext_map.items():
            if file_path.endswith(ext):
                return lang
        
        return None


class Phase5ReportManager:
    """Manager for Phase 5 run reports with database persistence"""
    
    def __init__(self):
        self.reports: Dict[str, Phase5RunReport] = {}
    
    def create_report(self, run_id: str, prompt: str) -> Phase5RunReport:
        """Create a new run report"""
        report = Phase5RunReport(
            run_id=run_id,
            prompt=prompt,
            status="running"
        )
        self.reports[run_id] = report
        return report
    
    def get_report(self, run_id: str) -> Optional[Phase5RunReport]:
        """Get report by run ID"""
        return self.reports.get(run_id)
    
    def update_report(self, run_id: str, report: Phase5RunReport):
        """Update existing report"""
        self.reports[run_id] = report
    
    def delete_report(self, run_id: str) -> bool:
        """Delete report"""
        if run_id in self.reports:
            del self.reports[run_id]
            return True
        return False
    
    def list_reports(self) -> List[Phase5RunReport]:
        """List all reports"""
        return list(self.reports.values())
    
    def export_report_json(self, run_id: str, file_path: str):
        """Export report to JSON file"""
        report = self.get_report(run_id)
        if report:
            with open(file_path, 'w') as f:
                f.write(report.to_json())
    
    def export_report_markdown(self, run_id: str, file_path: str):
        """Export report to Markdown file"""
        report = self.get_report(run_id)
        if report:
            with open(file_path, 'w') as f:
                f.write(report.to_markdown())


# Global Phase 5 report manager instance
phase5_report_manager = Phase5ReportManager()
