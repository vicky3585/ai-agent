
#!/usr/bin/env python3
"""
Phase 3 Example: Complete Agent Cycle with Memory

Demonstrates a full agent execution cycle from start to finish,
showing how memory and RAG integrate at every step.
"""

import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.memory import LongTermMemory
from app.agent.memory_integration import MemoryIntegratedAgent


def main():
    print("=" * 70)
    print("Phase 3 Example: Complete Agent Cycle with Memory")
    print("=" * 70)
    print("\nThis example demonstrates:")
    print("  • Memory initialization and setup")
    print("  • Context retrieval before planning")
    print("  • Planning with citations")
    print("  • Step-by-step execution tracking")
    print("  • Code edits with reasoning")
    print("  • Test result tracking")
    print("  • Error handling with memory")
    print("  • Decision recording with citations")
    print("  • Run completion and reporting")
    print("=" * 70)
    
    time.sleep(1)
    
    # === PHASE 1: INITIALIZATION ===
    print("\n" + "=" * 70)
    print("PHASE 1: INITIALIZATION")
    print("=" * 70)
    
    try:
        ltm = LongTermMemory()
        agent = MemoryIntegratedAgent(
            long_term_memory=ltm,
            docs_paths=['../docs']
        )
        print("✓ Memory-integrated agent initialized")
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        return
    
    # === PHASE 2: POPULATE HISTORICAL DATA ===
    print("\n" + "=" * 70)
    print("PHASE 2: POPULATE HISTORICAL DATA")
    print("=" * 70)
    
    print("\nPopulating memory with past experiences...")
    
    # Store various types of historical data
    events_data = [
        {
            'event_type': 'api_development',
            'description': 'Developed RESTful API with Express.js and MongoDB',
            'metadata': {'tech_stack': ['express', 'mongodb'], 'success': True}
        },
        {
            'event_type': 'authentication_implemented',
            'description': 'Implemented JWT-based authentication with bcrypt password hashing',
            'metadata': {'security': 'JWT', 'hashing': 'bcrypt'}
        },
        {
            'event_type': 'testing_completed',
            'description': 'All unit tests passing. Coverage: 87%',
            'metadata': {'coverage': 87, 'tests_passed': 45}
        }
    ]
    
    for event in events_data:
        ltm.store_event(**event)
    
    print(f"✓ Stored {len(events_data)} historical events")
    
    # Store code examples
    code_data = [
        {
            'file_path': 'api/middleware/auth.js',
            'chunk_content': '''
const jwt = require('jsonwebtoken');

function authenticateToken(req, res, next) {
    const token = req.headers['authorization']?.split(' ')[1];
    if (!token) return res.sendStatus(401);
    
    jwt.verify(token, process.env.JWT_SECRET, (err, user) => {
        if (err) return res.sendStatus(403);
        req.user = user;
        next();
    });
}
''',
            'language': 'javascript',
            'metadata': {'type': 'middleware', 'purpose': 'authentication'}
        }
    ]
    
    for code in code_data:
        ltm.store_code_chunk(**code)
    
    print(f"✓ Stored {len(code_data)} code examples")
    
    # Store past decisions
    decisions_data = [
        {
            'decision_type': 'technology_choice',
            'reasoning': 'Chose MongoDB over PostgreSQL for flexibility with document structure',
            'outcome': 'Good choice - schema flexibility helped during rapid development',
            'success': True
        },
        {
            'decision_type': 'security',
            'reasoning': 'Using bcrypt with salt rounds of 10 for password hashing',
            'outcome': 'Secure and performant',
            'success': True
        }
    ]
    
    for decision in decisions_data:
        ltm.store_decision(**decision)
    
    print(f"✓ Stored {len(decisions_data)} past decisions")
    
    # === PHASE 3: START NEW TASK ===
    print("\n" + "=" * 70)
    print("PHASE 3: START NEW TASK")
    print("=" * 70)
    
    task = "Build a task management API with user authentication and CRUD operations"
    print(f"\nTask: {task}")
    
    agent.start_new_run(task, session_id="full_cycle_demo")
    print("✓ New run started")
    
    # === PHASE 4: RETRIEVE CONTEXT ===
    print("\n" + "=" * 70)
    print("PHASE 4: RETRIEVE RELEVANT CONTEXT")
    print("=" * 70)
    
    print("\nSearching memory for relevant context...")
    context = agent.retrieve_context_for_planning(task)
    
    print(f"\n✓ Found {context['total_results']} relevant items:")
    for i, result in enumerate(context['results'][:3], 1):
        print(f"\n{i}. [{result['table']}:{result['id']}] "
              f"(similarity: {result['similarity_score']:.3f})")
        print(f"   Content: {result['content'][:100]}...")
        print(f"   Metadata: {result['metadata']}")
    
    # === PHASE 5: PLAN WITH CITATIONS ===
    print("\n" + "=" * 70)
    print("PHASE 5: CREATE PLAN WITH CITATIONS")
    print("=" * 70)
    
    print("\nGenerating execution plan based on retrieved context...")
    
    # Simulated plan with citations
    plan_with_citations = [
        {
            'step': 'Set up Express.js server with MongoDB',
            'citations': ['[events:1, score=0.85] Previous Express+MongoDB implementation']
        },
        {
            'step': 'Implement JWT authentication middleware',
            'citations': [
                '[code_chunks:1, score=0.92] Working auth middleware example',
                '[decisions:2, score=0.78] Bcrypt hashing decision'
            ]
        },
        {
            'step': 'Create task CRUD endpoints',
            'citations': ['[events:1, score=0.75] RESTful API patterns']
        },
        {
            'step': 'Write and run tests',
            'citations': ['[events:3, score=0.88] Previous testing approach']
        }
    ]
    
    print("\n✓ Plan created with citations:")
    for i, item in enumerate(plan_with_citations, 1):
        print(f"\n{i}. {item['step']}")
        for citation in item['citations']:
            print(f"   └─ Based on: {citation}")
        
        # Record decision with citations
        agent.make_decision_with_citations(
            decision=f"Step {i}: {item['step']}",
            reasoning=f"Based on retrieved context from memory",
            cited_sources=item['citations']
        )
    
    # === PHASE 6: EXECUTE PLAN ===
    print("\n" + "=" * 70)
    print("PHASE 6: EXECUTE PLAN")
    print("=" * 70)
    
    for i, item in enumerate(plan_with_citations, 1):
        print(f"\nExecuting Step {i}/{len(plan_with_citations)}: {item['step']}")
        
        result = agent.execute_step_with_memory(
            step_number=i,
            step_description=item['step'],
            action="implement"
        )
        
        print(f"✓ {result['output']}")
        
        # Simulate code edit for steps 1-3
        if i <= 3:
            agent.handle_code_edit(
                file_path=f'api/step{i}.js',
                changes=f'// Code for: {item["step"]}\n// Based on: {item["citations"][0]}',
                reason=f"Implementing step {i} using patterns from memory"
            )
            print(f"  └─ Code changes recorded")
        
        # Simulate test for step 4
        if i == 4:
            agent.handle_test_result(
                test_name='All Tests',
                status='passed',
                output='45 tests passed, 0 failed',
                duration=2.5
            )
            print(f"  └─ Test results recorded")
        
        time.sleep(0.5)  # Simulate work
    
    # === PHASE 7: SIMULATE ERROR AND RECOVERY ===
    print("\n" + "=" * 70)
    print("PHASE 7: ERROR HANDLING WITH MEMORY")
    print("=" * 70)
    
    print("\nSimulating an error during deployment...")
    
    # Store a past solution first
    ltm.store_event(
        event_type='error_port_conflict',
        description='Port 3000 already in use. Solution: Changed to port 3001 in config',
        metadata={'error': 'EADDRINUSE', 'solution': 'use_dynamic_port'}
    )
    
    error_msg = "Error: listen EADDRINUSE: address already in use :::3000"
    similar_errors = agent.handle_error_with_memory(
        error_type='EADDRINUSE',
        error_message=error_msg,
        context={'step': 'deployment', 'port': 3000}
    )
    
    print(f"✓ Error logged and analyzed")
    print(f"✓ Found {similar_errors['similar_errors_found']} similar past errors")
    
    if similar_errors['similar_errors_found'] > 0:
        print("\nApplying solution from memory...")
        agent.handle_retry(
            attempt_number=1,
            reason="Port conflict - using solution from past error [events:N]",
            action="Change port to 3001"
        )
        print("✓ Solution applied successfully")
    
    # === PHASE 8: COMPLETE RUN ===
    print("\n" + "=" * 70)
    print("PHASE 8: COMPLETE RUN")
    print("=" * 70)
    
    print("\nGenerating run report...")
    
    report = agent.complete_run(
        success=True,
        summary="Task management API created successfully using patterns from memory"
    )
    
    print(f"\n✓ Run completed successfully!")
    print(f"\nRun Statistics:")
    print(f"  Session ID: {report['session_id']}")
    print(f"  Total entries: {report['memory_stats']['short_term']['total_entries']}")
    print(f"  Citations used: {report['memory_stats']['citations_used']}")
    print(f"  Errors encountered: {report['memory_stats']['short_term']['error_count']}")
    print(f"  Decisions made: {report['memory_stats']['short_term']['decision_count']}")
    
    # === PHASE 9: ANALYZE MEMORY USAGE ===
    print("\n" + "=" * 70)
    print("PHASE 9: MEMORY USAGE ANALYSIS")
    print("=" * 70)
    
    print("\nShort-term memory entries by type:")
    for entry_type, count in report['memory_stats']['short_term']['entries_by_type'].items():
        print(f"  {entry_type}: {count}")
    
    print("\nTop citations used:")
    for i, citation in enumerate(report['citations']['citations'][:5], 1):
        print(f"  {i}. [{citation['source_table']}:{citation['source_id']}] "
              f"(score: {citation['relevance_score']:.3f})")
    
    print("\nLong-term memory statistics:")
    for table, stats in report['memory_stats']['long_term'].items():
        print(f"  {table}: {stats['row_count']} rows, {stats['total_size']}")
    
    # === PHASE 10: EXPORT AND CLEANUP ===
    print("\n" + "=" * 70)
    print("PHASE 10: EXPORT AND CLEANUP")
    print("=" * 70)
    
    # Export session
    export_path = f"logs/sessions/full_cycle_demo.json"
    os.makedirs(os.path.dirname(export_path), exist_ok=True)
    agent.export_session(export_path)
    
    # Cleanup
    ltm.close()
    
    print("\n" + "=" * 70)
    print("COMPLETE CYCLE FINISHED SUCCESSFULLY!")
    print("=" * 70)
    print("\nWhat we demonstrated:")
    print("  ✓ Memory initialization and historical data")
    print("  ✓ Context retrieval before planning")
    print("  ✓ Planning with citations from memory")
    print("  ✓ Step-by-step execution tracking")
    print("  ✓ Code edits with reasoning")
    print("  ✓ Test result tracking")
    print("  ✓ Error recovery using past solutions")
    print("  ✓ Decision recording with citations")
    print("  ✓ Comprehensive run reporting")
    print("  ✓ Memory usage analysis")
    print("\nThe agent successfully used memory at every step!")
    print("=" * 70)


if __name__ == "__main__":
    main()
