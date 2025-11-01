
#!/usr/bin/env python3
"""
Phase 3 Example: Agent with Citations

Demonstrates how the agent cites retrieved context when planning and fixing code.
This is the core capability of Phase 3 - the agent can reference past experiences
and documentation when making decisions.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.memory import LongTermMemory
from app.agent.memory_integration import MemoryIntegratedAgent


def simulate_planning_with_citations():
    """Simulate agent planning with citations from retrieved context."""
    
    print("=" * 70)
    print("Phase 3 Example: Agent Planning with Citations")
    print("=" * 70)
    
    # Initialize
    print("\n1. Initializing memory-integrated agent...")
    try:
        ltm = LongTermMemory()
        agent = MemoryIntegratedAgent(
            long_term_memory=ltm,
            docs_paths=['../docs', '../README.md']
        )
        print("✓ Agent initialized with memory capabilities")
    except Exception as e:
        print(f"✗ Failed: {e}")
        return
    
    # Populate some historical data first
    print("\n2. Populating historical data (simulating past runs)...")
    
    # Past successful implementation
    ltm.store_event(
        event_type='feature_completed',
        description='Successfully implemented REST API with authentication',
        metadata={'success': True, 'duration_hours': 4}
    )
    
    ltm.store_code_chunk(
        file_path='api/routes.py',
        chunk_content='''
@app.route('/api/login', methods=['POST'])
def login():
    """User login endpoint."""
    data = request.json
    user = authenticate_user(data['username'], data['password'])
    if user:
        token = generate_jwt_token(user.id)
        return jsonify({'token': token}), 200
    return jsonify({'error': 'Invalid credentials'}), 401
''',
        language='python',
        metadata={'endpoint': 'login', 'status': 'working'}
    )
    
    ltm.store_decision(
        decision_type='architecture',
        reasoning='Chose JWT over sessions because the API needs to be stateless for horizontal scaling',
        outcome='API successfully scales across multiple instances',
        success=True,
        metadata={'pattern': 'stateless_auth'}
    )
    
    # Past error and solution
    ltm.store_event(
        event_type='error_resolved',
        description='Fixed database connection pooling issue causing timeouts under load',
        metadata={'error': 'connection_timeout', 'solution': 'increased pool size to 10'}
    )
    
    print("✓ Added 4 historical records")
    
    # Start new task
    print("\n3. Starting new task with memory...")
    task = "Create a user registration API endpoint with validation"
    agent.start_new_run(task)
    
    # Retrieve context for planning
    print("\n4. Retrieving relevant context from memory...")
    context = agent.retrieve_context_for_planning(task)
    
    print(f"✓ Retrieved {context['total_results']} relevant items")
    print("\nCitations found:")
    for i, citation in enumerate(context['citations'][:3], 1):
        print(f"  [{i}] {citation['source_table']}:{citation['source_id']} "
              f"(score: {citation['similarity_score']:.3f})")
        print(f"      {citation['content'][:80]}...")
    
    # Create plan with citations
    print("\n5. Creating plan with citations...")
    plan = agent.create_plan_with_context(task, context)
    
    print("\n✓ Generated plan with context-aware reasoning:")
    for i, step in enumerate(plan, 1):
        print(f"  {i}. {step}")
    
    # Demonstrate decision with citations
    print("\n6. Making decision with citations...")
    
    cited_sources = [
        "[decisions:3, score=0.85] - Previous decision to use JWT",
        "[code_chunks:2, score=0.78] - Working login endpoint example"
    ]
    
    agent.make_decision_with_citations(
        decision="Use similar JWT pattern for registration endpoint",
        reasoning="""
Based on retrieved context, we should follow the same authentication pattern:
1. The login endpoint implementation works well (code_chunks:2)
2. JWT was chosen for stateless scaling (decisions:3)
3. This ensures consistency across the API

This approach has proven successful in production.
        """,
        alternatives=[
            "Use different auth mechanism",
            "Skip authentication for registration"
        ],
        cited_sources=cited_sources
    )
    
    print("✓ Decision recorded with citations")
    
    # Simulate execution
    print("\n7. Executing plan with memory tracking...")
    
    for i, step in enumerate(plan, 1):
        result = agent.execute_step_with_memory(
            step_number=i,
            step_description=step,
            action="implement"
        )
        print(f"  Step {i}: {result['output']}")
    
    # Simulate code edit with reasoning
    print("\n8. Making code edit with citation-based reasoning...")
    
    agent.handle_code_edit(
        file_path='api/routes.py',
        changes='''
@app.route('/api/register', methods=['POST'])
def register():
    """User registration endpoint."""
    # Implementation based on login endpoint pattern (code_chunks:2)
    data = request.json
    
    # Validate input
    if not validate_registration_data(data):
        return jsonify({'error': 'Invalid data'}), 400
    
    # Create user
    user = create_user(data)
    
    # Generate JWT token (following decisions:3 - stateless auth)
    token = generate_jwt_token(user.id)
    
    return jsonify({'token': token, 'user_id': user.id}), 201
''',
        reason="Implementing registration using patterns from successful login endpoint [code_chunks:2] and JWT strategy [decisions:3]"
    )
    
    print("✓ Code edit recorded with citations")
    
    # Complete run
    print("\n9. Completing run...")
    report = agent.complete_run(
        success=True,
        summary="Registration endpoint created following proven patterns from memory"
    )
    
    print(f"✓ Run completed - Session: {report['session_id']}")
    print(f"  Total entries: {report['memory_stats']['short_term']['total_entries']}")
    print(f"  Citations used: {report['memory_stats']['citations_used']}")
    
    # Show execution log with citations
    print("\n10. Execution log excerpt (with citations):")
    print("-" * 70)
    log_lines = report['execution_log'].split('\n')[:20]
    for line in log_lines:
        print(line)
    print("... (truncated)")
    
    # Show citation list
    print("\n11. All citations used in this run:")
    print("-" * 70)
    for i, citation in enumerate(report['citations']['citations'][:5], 1):
        print(f"{i}. [{citation['source_table']}:{citation['source_id']}] "
              f"(score: {citation['relevance_score']:.3f})")
        print(f"   {citation['content'][:100]}...")
    
    # Cleanup
    ltm.close()
    
    print("\n" + "=" * 70)
    print("Example completed successfully!")
    print("\nKey Takeaway:")
    print("The agent now:")
    print("  ✓ Retrieves relevant past experiences before planning")
    print("  ✓ Cites specific sources when making decisions")
    print("  ✓ References proven patterns from memory")
    print("  ✓ Learns from past successes and failures")
    print("=" * 70)


def simulate_error_recovery_with_citations():
    """Simulate agent recovering from error using memory."""
    
    print("\n\n" + "=" * 70)
    print("Bonus: Error Recovery with Citations")
    print("=" * 70)
    
    try:
        ltm = LongTermMemory()
        agent = MemoryIntegratedAgent(ltm)
        
        # Start task
        agent.start_new_run("Deploy API to production")
        
        # Store past error solution
        print("\n1. Storing past error solution...")
        ltm.store_event(
            event_type='error_database_connection',
            description='Connection pool exhausted under load. Solution: Increased pool size from 5 to 10 and added connection timeout of 30s',
            metadata={'error_type': 'ConnectionPoolTimeout', 'solution_verified': True}
        )
        
        # Simulate error
        print("\n2. Simulating error...")
        error_msg = "psycopg2.pool.PoolError: Connection pool exhausted"
        
        similar_errors = agent.handle_error_with_memory(
            error_type='ConnectionPoolTimeout',
            error_message=error_msg
        )
        
        print(f"\n✓ Found {similar_errors['similar_errors_found']} similar past errors")
        
        if similar_errors['similar_errors_found'] > 0:
            print("\n3. Retrieved solution from memory:")
            print(similar_errors['formatted_context'][:300] + "...")
            
            print("\n4. Applying solution with citation...")
            agent.handle_retry(
                attempt_number=1,
                reason="Using solution from similar past error [events:N, score=0.92]",
                action="Increase connection pool size to 10"
            )
            print("✓ Retry attempt recorded with citation")
        
        ltm.close()
        
        print("\n" + "=" * 70)
        print("Error recovery completed!")
        print("Agent successfully used memory to find and apply past solution.")
        print("=" * 70)
        
    except Exception as e:
        print(f"✗ Error: {e}")


if __name__ == "__main__":
    # Run main example
    simulate_planning_with_citations()
    
    # Run bonus example
    simulate_error_recovery_with_citations()
