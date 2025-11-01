
"""
Short-term memory (scratchpad) for FVS-Agent.

Stores in-run data including:
- Plan steps
- Code edits made
- Test results
- Error messages
- Retry attempts
- Agent decisions

Data is cleared between runs but can be persisted to long-term memory.
"""

from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum
import json


class EntryType(Enum):
    """Types of memory entries."""
    PLAN = "plan"
    CODE_EDIT = "code_edit"
    TEST_RESULT = "test_result"
    ERROR = "error"
    RETRY = "retry"
    DECISION = "decision"
    TOOL_CALL = "tool_call"
    OBSERVATION = "observation"
    CITATION = "citation"


@dataclass
class MemoryEntry:
    """A single memory entry in the scratchpad."""
    entry_type: EntryType
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    step_number: Optional[int] = None
    parent_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'entry_type': self.entry_type.value,
            'content': self.content,
            'timestamp': self.timestamp.isoformat(),
            'metadata': self.metadata,
            'step_number': self.step_number,
            'parent_id': self.parent_id,
        }
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)


class ShortTermMemory:
    """
    Short-term memory for a single agent run.
    
    Provides a scratchpad for storing logs, decisions, and intermediate states.
    Data is session-based and cleared between runs.
    """
    
    def __init__(self, session_id: Optional[str] = None):
        """
        Initialize short-term memory.
        
        Args:
            session_id: Unique identifier for this session
        """
        self.session_id = session_id or self._generate_session_id()
        self.entries: List[MemoryEntry] = []
        self.current_step: int = 0
        self.created_at = datetime.utcnow()
        
        # Quick access indexes
        self._entries_by_type: Dict[EntryType, List[MemoryEntry]] = {}
        self._entries_by_step: Dict[int, List[MemoryEntry]] = {}
    
    @staticmethod
    def _generate_session_id() -> str:
        """Generate a unique session ID."""
        from uuid import uuid4
        return f"session_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}"
    
    def add_entry(
        self,
        entry_type: EntryType,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        step_number: Optional[int] = None,
        parent_id: Optional[str] = None
    ) -> MemoryEntry:
        """
        Add a new entry to the scratchpad.
        
        Args:
            entry_type: Type of entry
            content: Main content of the entry
            metadata: Additional metadata
            step_number: Step number in the plan
            parent_id: ID of parent entry for nested entries
            
        Returns:
            Created MemoryEntry
        """
        entry = MemoryEntry(
            entry_type=entry_type,
            content=content,
            metadata=metadata or {},
            step_number=step_number or self.current_step,
            parent_id=parent_id
        )
        
        self.entries.append(entry)
        
        # Update indexes
        if entry_type not in self._entries_by_type:
            self._entries_by_type[entry_type] = []
        self._entries_by_type[entry_type].append(entry)
        
        step = entry.step_number or 0
        if step not in self._entries_by_step:
            self._entries_by_step[step] = []
        self._entries_by_step[step].append(entry)
        
        return entry
    
    def add_plan_step(self, step_content: str, step_number: int) -> MemoryEntry:
        """Add a plan step."""
        return self.add_entry(
            entry_type=EntryType.PLAN,
            content=step_content,
            step_number=step_number
        )
    
    def add_code_edit(
        self,
        file_path: str,
        changes: str,
        reason: str
    ) -> MemoryEntry:
        """Add a code edit entry."""
        return self.add_entry(
            entry_type=EntryType.CODE_EDIT,
            content=changes,
            metadata={
                'file_path': file_path,
                'reason': reason
            }
        )
    
    def add_test_result(
        self,
        test_name: str,
        status: str,
        output: str,
        duration: Optional[float] = None
    ) -> MemoryEntry:
        """Add a test result."""
        return self.add_entry(
            entry_type=EntryType.TEST_RESULT,
            content=output,
            metadata={
                'test_name': test_name,
                'status': status,
                'duration': duration
            }
        )
    
    def add_error(
        self,
        error_type: str,
        error_message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> MemoryEntry:
        """Add an error entry."""
        return self.add_entry(
            entry_type=EntryType.ERROR,
            content=error_message,
            metadata={
                'error_type': error_type,
                **(context or {})
            }
        )
    
    def add_retry_attempt(
        self,
        attempt_number: int,
        reason: str,
        action: str
    ) -> MemoryEntry:
        """Add a retry attempt."""
        return self.add_entry(
            entry_type=EntryType.RETRY,
            content=f"Retry attempt {attempt_number}: {action}",
            metadata={
                'attempt_number': attempt_number,
                'reason': reason,
                'action': action
            }
        )
    
    def add_decision(
        self,
        decision: str,
        reasoning: str,
        alternatives: Optional[List[str]] = None
    ) -> MemoryEntry:
        """Add an agent decision."""
        return self.add_entry(
            entry_type=EntryType.DECISION,
            content=decision,
            metadata={
                'reasoning': reasoning,
                'alternatives': alternatives or []
            }
        )
    
    def add_citation(
        self,
        source: str,
        content: str,
        relevance_score: float
    ) -> MemoryEntry:
        """Add a citation from retrieved documents."""
        return self.add_entry(
            entry_type=EntryType.CITATION,
            content=content,
            metadata={
                'source': source,
                'relevance_score': relevance_score
            }
        )
    
    def get_entries_by_type(self, entry_type: EntryType) -> List[MemoryEntry]:
        """Get all entries of a specific type."""
        return self._entries_by_type.get(entry_type, [])
    
    def get_entries_by_step(self, step_number: int) -> List[MemoryEntry]:
        """Get all entries for a specific step."""
        return self._entries_by_step.get(step_number, [])
    
    def get_recent_entries(self, count: int = 10) -> List[MemoryEntry]:
        """Get the most recent N entries."""
        return self.entries[-count:]
    
    def get_errors(self) -> List[MemoryEntry]:
        """Get all error entries."""
        return self.get_entries_by_type(EntryType.ERROR)
    
    def get_decisions(self) -> List[MemoryEntry]:
        """Get all decision entries."""
        return self.get_entries_by_type(EntryType.DECISION)
    
    def get_citations(self) -> List[MemoryEntry]:
        """Get all citation entries."""
        return self.get_entries_by_type(EntryType.CITATION)
    
    def increment_step(self):
        """Move to the next step."""
        self.current_step += 1
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the scratchpad contents."""
        return {
            'session_id': self.session_id,
            'created_at': self.created_at.isoformat(),
            'total_entries': len(self.entries),
            'current_step': self.current_step,
            'entries_by_type': {
                entry_type.value: len(entries)
                for entry_type, entries in self._entries_by_type.items()
            },
            'error_count': len(self.get_errors()),
            'decision_count': len(self.get_decisions()),
        }
    
    def get_execution_log(self) -> str:
        """
        Get a formatted execution log of all entries.
        
        Returns:
            Formatted string with all entries
        """
        log_lines = [
            f"=== Execution Log for {self.session_id} ===",
            f"Created: {self.created_at.isoformat()}",
            f"Total Entries: {len(self.entries)}",
            f"Current Step: {self.current_step}",
            ""
        ]
        
        for entry in self.entries:
            log_lines.append(
                f"[{entry.timestamp.strftime('%H:%M:%S')}] "
                f"[{entry.entry_type.value.upper()}] "
                f"[Step {entry.step_number}]"
            )
            log_lines.append(f"  {entry.content}")
            if entry.metadata:
                log_lines.append(f"  Metadata: {json.dumps(entry.metadata, indent=4)}")
            log_lines.append("")
        
        return "\n".join(log_lines)
    
    def export_to_dict(self) -> Dict[str, Any]:
        """Export entire scratchpad to dictionary."""
        return {
            'session_id': self.session_id,
            'created_at': self.created_at.isoformat(),
            'current_step': self.current_step,
            'entries': [entry.to_dict() for entry in self.entries],
            'summary': self.get_summary()
        }
    
    def export_to_json(self, filepath: Optional[str] = None) -> str:
        """
        Export scratchpad to JSON.
        
        Args:
            filepath: Optional file path to save to
            
        Returns:
            JSON string
        """
        json_str = json.dumps(self.export_to_dict(), indent=2)
        
        if filepath:
            with open(filepath, 'w') as f:
                f.write(json_str)
        
        return json_str
    
    def clear(self):
        """Clear all entries (start fresh session)."""
        self.entries.clear()
        self._entries_by_type.clear()
        self._entries_by_step.clear()
        self.current_step = 0
        self.session_id = self._generate_session_id()
        self.created_at = datetime.utcnow()
