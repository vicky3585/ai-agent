"""Run report model for tracking agent execution details"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class StepStatus(str, Enum):
    """Step execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class ExecutionStep(BaseModel):
    """Individual step in the execution plan"""
    id: str
    step_number: int
    description: str
    tool_name: Optional[str] = None
    tool_input: Optional[Dict[str, Any]] = None
    tool_output: Optional[str] = None
    status: StepStatus = StepStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    retry_count: int = 0
    
    class Config:
        use_enum_values = True


class FileDiff(BaseModel):
    """File change information"""
    path: str
    operation: str  # "created", "modified", "deleted"
    old_content: Optional[str] = None
    new_content: Optional[str] = None
    lines_added: int = 0
    lines_removed: int = 0


class TestResult(BaseModel):
    """Test execution result"""
    framework: Optional[str] = None  # "jest", "pytest", etc.
    command: str
    passed: bool
    total_tests: Optional[int] = None
    passed_tests: Optional[int] = None
    failed_tests: Optional[int] = None
    duration: Optional[float] = None  # seconds
    output: str
    error: Optional[str] = None


class RetryAttempt(BaseModel):
    """Retry attempt information"""
    attempt_number: int
    reason: str
    changes_made: List[str]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class RunReport(BaseModel):
    """Complete report of a run execution"""
    run_id: str
    task_description: str
    
    # Execution plan
    plan_steps: List[str] = []
    
    # Execution details
    execution_steps: List[ExecutionStep] = []
    
    # File changes
    file_diffs: List[FileDiff] = []
    
    # Test results
    test_results: List[TestResult] = []
    
    # Retry information
    retry_attempts: List[RetryAttempt] = []
    total_retries: int = 0
    
    # Status and timing
    status: str  # "success", "failed", "cancelled"
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    
    # Error information
    error_message: Optional[str] = None
    error_logs: List[str] = []
    
    # Summary
    summary: Optional[str] = None
    files_created: int = 0
    files_modified: int = 0
    files_deleted: int = 0
    commands_executed: int = 0
    tests_passed: bool = False
    
    # Metadata
    model_used: Optional[str] = None
    total_tokens: Optional[int] = None
    
    def add_step(self, step: ExecutionStep):
        """Add execution step to report"""
        self.execution_steps.append(step)
    
    def add_file_diff(self, diff: FileDiff):
        """Add file diff to report"""
        self.file_diffs.append(diff)
        
        if diff.operation == "created":
            self.files_created += 1
        elif diff.operation == "modified":
            self.files_modified += 1
        elif diff.operation == "deleted":
            self.files_deleted += 1
    
    def add_test_result(self, result: TestResult):
        """Add test result to report"""
        self.test_results.append(result)
        if result.passed:
            self.tests_passed = True
    
    def add_retry_attempt(self, attempt: RetryAttempt):
        """Add retry attempt to report"""
        self.retry_attempts.append(attempt)
        self.total_retries = len(self.retry_attempts)
    
    def complete(self, status: str, error_message: Optional[str] = None):
        """Mark report as complete"""
        self.status = status
        self.completed_at = datetime.utcnow()
        self.duration_seconds = (self.completed_at - self.started_at).total_seconds()
        
        if error_message:
            self.error_message = error_message
        
        # Generate summary
        self._generate_summary()
    
    def _generate_summary(self):
        """Generate execution summary"""
        summary_parts = []
        
        if self.status == "success":
            summary_parts.append("✅ **Run completed successfully!**")
        elif self.status == "failed":
            summary_parts.append("❌ **Run failed**")
        elif self.status == "cancelled":
            summary_parts.append("⚠️ **Run was cancelled**")
        
        # File changes summary
        if self.files_created or self.files_modified or self.files_deleted:
            summary_parts.append("\n**File Changes:**")
            if self.files_created:
                summary_parts.append(f"- Created: {self.files_created} file(s)")
            if self.files_modified:
                summary_parts.append(f"- Modified: {self.files_modified} file(s)")
            if self.files_deleted:
                summary_parts.append(f"- Deleted: {self.files_deleted} file(s)")
        
        # Test results summary
        if self.test_results:
            summary_parts.append("\n**Test Results:**")
            for test in self.test_results:
                status_icon = "✅" if test.passed else "❌"
                summary_parts.append(f"{status_icon} {test.framework or 'Tests'}: {test.passed_tests or 0} passed")
        
        # Retry information
        if self.total_retries > 0:
            summary_parts.append(f"\n**Retries:** {self.total_retries} attempt(s)")
        
        # Duration
        if self.duration_seconds:
            summary_parts.append(f"\n**Duration:** {self.duration_seconds:.2f} seconds")
        
        self.summary = "\n".join(summary_parts)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary"""
        return self.model_dump()
    
    def to_json(self) -> str:
        """Convert report to JSON string"""
        return self.model_dump_json(indent=2)


class RunReportManager:
    """Manager for run reports"""
    
    def __init__(self):
        self.reports: Dict[str, RunReport] = {}
    
    def create_report(self, run_id: str, task_description: str) -> RunReport:
        """Create a new run report"""
        report = RunReport(
            run_id=run_id,
            task_description=task_description,
            status="running"
        )
        self.reports[run_id] = report
        return report
    
    def get_report(self, run_id: str) -> Optional[RunReport]:
        """Get report by run ID"""
        return self.reports.get(run_id)
    
    def update_report(self, run_id: str, report: RunReport):
        """Update existing report"""
        self.reports[run_id] = report
    
    def delete_report(self, run_id: str) -> bool:
        """Delete report"""
        if run_id in self.reports:
            del self.reports[run_id]
            return True
        return False
    
    def list_reports(self) -> List[RunReport]:
        """List all reports"""
        return list(self.reports.values())


# Global report manager instance
report_manager = RunReportManager()
