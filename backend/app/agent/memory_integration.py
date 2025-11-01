
"""
Integration of memory system with the FVS-Agent orchestrator.

Shows how to use memory throughout the agent's execution cycle:
- Before planning: Retrieve relevant context
- During execution: Store events and decisions
- On errors: Retrieve similar past errors
- After completion: Persist to long-term memory
"""

from typing import Dict, Any, Optional, List
from datetime import datetime

from ..memory import ShortTermMemory, LongTermMemory, CitationManager
from ..memory.short_term import EntryType
from ..rag import RetrieveDocsTool


class MemoryIntegratedAgent:
    """
    Agent with integrated memory capabilities.
    
    Demonstrates best practices for using memory throughout the agent cycle.
    """
    
    def __init__(
        self,
        long_term_memory: LongTermMemory,
        docs_paths: Optional[List[str]] = None
    ):
        """
        Initialize memory-integrated agent.
        
        Args:
            long_term_memory: Long-term memory instance
            docs_paths: Additional documentation paths
        """
        self.ltm = long_term_memory
        self.stm = ShortTermMemory()
        self.citation_manager = CitationManager()
        self.retrieve_docs = RetrieveDocsTool(
            long_term_memory=long_term_memory,
            docs_paths=docs_paths
        )
    
    def start_new_run(self, task_description: str, session_id: Optional[str] = None):
        """
        Start a new agent run with fresh short-term memory.
        
        Args:
            task_description: Description of the task
            session_id: Optional session ID
        """
        # Clear short-term memory for new run
        self.stm = ShortTermMemory(session_id=session_id)
        self.citation_manager.clear()
        
        # Log the task
        self.stm.add_entry(
            entry_type=EntryType.OBSERVATION,
            content=f"Starting new task: {task_description}",
            metadata={'task': task_description}
        )
        
        # Store in long-term memory
        self.ltm.store_event(
            event_type='task_start',
            description=task_description,
            metadata={'session_id': self.stm.session_id}
        )
    
    def retrieve_context_for_planning(self, task: str) -> Dict[str, Any]:
        """
        Retrieve relevant context before planning.
        
        Args:
            task: Task description
            
        Returns:
            Retrieved context with citations
        """
        print("🔍 Retrieving relevant context from memory...")
        
        # Retrieve relevant past decisions and code
        context = self.retrieve_docs.retrieve(
            query=task,
            search_memory=True,
            search_docs=True,
            top_k=5
        )
        
        # Add citations to short-term memory
        for citation in context['citations']:
            self.stm.add_citation(
                source=f"{citation['source_table']}:{citation['source_id']}",
                content=citation['content'][:200],
                relevance_score=citation['relevance_score']
            )
        
        # Update citation manager
        self.citation_manager.add_from_search_results(
            [self._dict_to_search_result(r) for r in context['results']]
        )
        
        # Log retrieval
        self.stm.add_entry(
            entry_type=EntryType.OBSERVATION,
            content=f"Retrieved {context['total_results']} relevant items from memory",
            metadata={
                'query': task,
                'result_count': context['total_results']
            }
        )
        
        return context
    
    def create_plan_with_context(
        self,
        task: str,
        retrieved_context: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """
        Create a plan using retrieved context.
        
        Args:
            task: Task description
            retrieved_context: Previously retrieved context
            
        Returns:
            List of plan steps
        """
        # If no context provided, retrieve it
        if retrieved_context is None:
            retrieved_context = self.retrieve_context_for_planning(task)
        
        # Build context-aware prompt
        context_text = retrieved_context.get('formatted_context', '')
        
        # Example plan (in real implementation, this would call LLM)
        plan_steps = [
            f"Analyze task requirements",
            f"Review similar past implementations (citing retrieved context)",
            f"Implement solution",
            f"Test and verify"
        ]
        
        # Store plan steps in memory
        for i, step in enumerate(plan_steps, 1):
            self.stm.add_plan_step(step, step_number=i)
            self.stm.add_decision(
                decision=f"Plan step {i}: {step}",
                reasoning=f"Based on task analysis and retrieved context",
                alternatives=None
            )
        
        # Log plan creation
        self.ltm.store_decision(
            decision_type='plan_creation',
            reasoning=f"Created {len(plan_steps)}-step plan for: {task}",
            outcome='plan_created',
            success=True,
            metadata={
                'session_id': self.stm.session_id,
                'steps_count': len(plan_steps),
                'used_context': retrieved_context['total_results'] > 0
            }
        )
        
        return plan_steps
    
    def execute_step_with_memory(
        self,
        step_number: int,
        step_description: str,
        action: str
    ) -> Dict[str, Any]:
        """
        Execute a step while tracking in memory.
        
        Args:
            step_number: Current step number
            step_description: Step description
            action: Action to perform
            
        Returns:
            Execution result
        """
        self.stm.current_step = step_number
        
        # Log step start
        self.stm.add_entry(
            entry_type=EntryType.OBSERVATION,
            content=f"Executing step {step_number}: {step_description}",
            step_number=step_number
        )
        
        # Store in long-term memory
        event_id = self.ltm.store_event(
            event_type='step_execution',
            description=f"Step {step_number}: {step_description}",
            metadata={
                'session_id': self.stm.session_id,
                'step_number': step_number,
                'action': action
            }
        )
        
        # Simulate execution result
        result = {
            'success': True,
            'step_number': step_number,
            'output': f"Step {step_number} completed successfully",
            'event_id': event_id
        }
        
        return result
    
    def handle_code_edit(
        self,
        file_path: str,
        changes: str,
        reason: str
    ):
        """
        Handle a code edit with memory tracking.
        
        Args:
            file_path: Path to file being edited
            changes: Changes made
            reason: Reason for changes
        """
        # Add to short-term memory
        self.stm.add_code_edit(
            file_path=file_path,
            changes=changes,
            reason=reason
        )
        
        # Store code chunk in long-term memory
        self.ltm.store_code_chunk(
            file_path=file_path,
            chunk_content=changes,
            language=self._detect_language(file_path),
            metadata={
                'session_id': self.stm.session_id,
                'reason': reason,
                'edit_timestamp': datetime.utcnow().isoformat()
            }
        )
    
    def handle_error_with_memory(
        self,
        error_type: str,
        error_message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Handle error using memory to find solutions.
        
        Args:
            error_type: Type of error
            error_message: Error message
            context: Additional context
            
        Returns:
            Retrieved solutions and suggestions
        """
        print(f"⚠️ Error occurred: {error_type}")
        
        # Log error in short-term memory
        self.stm.add_error(
            error_type=error_type,
            error_message=error_message,
            context=context
        )
        
        # Store in long-term memory
        self.ltm.store_event(
            event_type=f'error_{error_type}',
            description=error_message,
            metadata={
                'session_id': self.stm.session_id,
                **(context or {})
            }
        )
        
        # Search for similar past errors
        print("🔍 Searching for similar past errors...")
        similar_errors = self.retrieve_docs.retrieve_similar_errors(
            error_message=error_message,
            top_k=3
        )
        
        # Add citations
        for citation in similar_errors['citations']:
            self.stm.add_citation(
                source=f"{citation['source_table']}:{citation['source_id']}",
                content=citation['content'][:200],
                relevance_score=citation['relevance_score']
            )
        
        return similar_errors
    
    def handle_retry(self, attempt_number: int, reason: str, action: str):
        """
        Handle retry attempt with memory tracking.
        
        Args:
            attempt_number: Retry attempt number
            reason: Reason for retry
            action: Action being retried
        """
        self.stm.add_retry_attempt(
            attempt_number=attempt_number,
            reason=reason,
            action=action
        )
        
        self.ltm.store_event(
            event_type='retry_attempt',
            description=f"Retry {attempt_number}: {action}",
            metadata={
                'session_id': self.stm.session_id,
                'attempt': attempt_number,
                'reason': reason
            }
        )
    
    def handle_test_result(
        self,
        test_name: str,
        status: str,
        output: str,
        duration: Optional[float] = None
    ):
        """
        Handle test result with memory tracking.
        
        Args:
            test_name: Name of test
            status: Test status (passed/failed)
            output: Test output
            duration: Test duration in seconds
        """
        self.stm.add_test_result(
            test_name=test_name,
            status=status,
            output=output,
            duration=duration
        )
        
        self.ltm.store_event(
            event_type=f'test_{status}',
            description=f"Test '{test_name}': {status}",
            metadata={
                'session_id': self.stm.session_id,
                'test_name': test_name,
                'duration': duration,
                'output_length': len(output)
            }
        )
    
    def make_decision_with_citations(
        self,
        decision: str,
        reasoning: str,
        alternatives: Optional[List[str]] = None,
        cited_sources: Optional[List[str]] = None
    ):
        """
        Make a decision and cite retrieved sources.
        
        Args:
            decision: The decision made
            reasoning: Reasoning for the decision
            alternatives: Alternative options considered
            cited_sources: Sources cited in reasoning
        """
        # Build reasoning with citations
        full_reasoning = reasoning
        if cited_sources:
            full_reasoning += "\n\nCitations:\n"
            for source in cited_sources:
                full_reasoning += f"- {source}\n"
        
        # Add to short-term memory
        self.stm.add_decision(
            decision=decision,
            reasoning=full_reasoning,
            alternatives=alternatives
        )
        
        # Store in long-term memory
        self.ltm.store_decision(
            decision_type='agent_decision',
            reasoning=full_reasoning,
            outcome=None,  # Will be updated later
            success=None,
            metadata={
                'session_id': self.stm.session_id,
                'alternatives': alternatives or [],
                'cited_sources': cited_sources or []
            }
        )
    
    def complete_run(self, success: bool, summary: str) -> Dict[str, Any]:
        """
        Complete the agent run and persist memory.
        
        Args:
            success: Whether run was successful
            summary: Run summary
            
        Returns:
            Run report with memory summary
        """
        # Log completion
        self.stm.add_entry(
            entry_type=EntryType.OBSERVATION,
            content=f"Run completed: {summary}",
            metadata={'success': success}
        )
        
        # Store completion event
        self.ltm.store_event(
            event_type='run_completion',
            description=summary,
            metadata={
                'session_id': self.stm.session_id,
                'success': success,
                'total_steps': self.stm.current_step,
                'total_entries': len(self.stm.entries),
                'error_count': len(self.stm.get_errors())
            }
        )
        
        # Generate report
        report = {
            'session_id': self.stm.session_id,
            'success': success,
            'summary': summary,
            'memory_stats': {
                'short_term': self.stm.get_summary(),
                'citations_used': len(self.citation_manager.citations),
                'long_term': self.ltm.get_statistics()
            },
            'execution_log': self.stm.get_execution_log(),
            'citations': self.citation_manager.export_to_dict()
        }
        
        return report
    
    def _detect_language(self, file_path: str) -> str:
        """Detect programming language from file extension."""
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.go': 'go',
            '.rs': 'rust',
            '.rb': 'ruby',
            '.php': 'php',
        }
        
        ext = file_path[file_path.rfind('.'):] if '.' in file_path else ''
        return extension_map.get(ext.lower(), 'unknown')
    
    def _dict_to_search_result(self, result_dict: Dict[str, Any]):
        """Convert dictionary to SearchResult for compatibility."""
        from ..memory.long_term import SearchResult
        
        return SearchResult(
            table=result_dict['table'],
            id=result_dict['id'],
            content=result_dict['content'],
            metadata=result_dict['metadata'],
            timestamp=datetime.fromisoformat(result_dict['timestamp']) if result_dict.get('timestamp') else None,
            similarity_score=result_dict['similarity_score']
        )
    
    def export_session(self, filepath: str):
        """
        Export current session to file.
        
        Args:
            filepath: Path to export file
        """
        self.stm.export_to_json(filepath)
        print(f"✅ Session exported to: {filepath}")
