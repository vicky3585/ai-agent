
#!/usr/bin/env python3
"""
Basic Phase 3 Example: Memory and RAG Usage

Demonstrates:
- Short-term memory tracking
- Long-term memory storage
- Semantic search
- Citation tracking
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.memory import ShortTermMemory, LongTermMemory
from app.memory.short_term import EntryType
from app.rag import RetrieveDocsTool


def main():
    print("=" * 70)
    print("Phase 3 Example: Basic Memory and RAG Usage")
    print("=" * 70)
    
    # Initialize long-term memory
    print("\n1. Initializing long-term memory...")
    try:
        ltm = LongTermMemory()
        print("✓ Connected to PostgreSQL with pgvector")
    except Exception as e:
        print(f"✗ Failed to connect: {e}")
        print("\nPlease ensure:")
        print("  1. PostgreSQL is running")
        print("  2. Database 'fvs_agent' exists")
        print("  3. pgvector extension is installed")
        print("  4. Migrations have been run")
        return
    
    # Initialize short-term memory
    print("\n2. Initializing short-term memory...")
    stm = ShortTermMemory(session_id="example_basic_001")
    print(f"✓ Created session: {stm.session_id}")
    
    # Add entries to short-term memory
    print("\n3. Adding entries to short-term memory...")
    
    stm.add_plan_step("Analyze requirements", step_number=1)
    stm.add_plan_step("Design solution", step_number=2)
    stm.add_plan_step("Implement code", step_number=3)
    print("✓ Added 3 plan steps")
    
    stm.add_code_edit(
        file_path="api/auth.py",
        changes="Added JWT authentication",
        reason="Implement secure authentication"
    )
    print("✓ Added code edit")
    
    stm.add_decision(
        decision="Use JWT for authentication",
        reasoning="JWT provides stateless authentication suitable for REST APIs",
        alternatives=["Session-based auth", "OAuth2"]
    )
    print("✓ Added decision")
    
    # Store some data in long-term memory
    print("\n4. Storing data in long-term memory...")
    
    event_id = ltm.store_event(
        event_type='feature_implementation',
        description='Implemented JWT-based authentication system',
        metadata={
            'feature': 'authentication',
            'files_changed': 3,
            'lines_added': 150
        }
    )
    print(f"✓ Stored event (ID: {event_id})")
    
    chunk_id = ltm.store_code_chunk(
        file_path='api/auth.py',
        chunk_content='''
def validate_jwt_token(token: str) -> dict:
    """Validate JWT token and return payload."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token has expired")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid token")
''',
        language='python',
        start_line=45,
        end_line=55,
        metadata={'function': 'validate_jwt_token', 'security': 'authentication'}
    )
    print(f"✓ Stored code chunk (ID: {chunk_id})")
    
    decision_id = ltm.store_decision(
        decision_type='security',
        reasoning='Using HS256 algorithm for JWT signing as it provides sufficient security for internal API',
        outcome='Successfully implemented JWT validation',
        success=True,
        metadata={'algorithm': 'HS256', 'alternative': 'RS256'}
    )
    print(f"✓ Stored decision (ID: {decision_id})")
    
    # Perform semantic search
    print("\n5. Performing semantic search...")
    
    query = "How to implement user authentication with JWT?"
    print(f"Query: '{query}'")
    
    results = ltm.semantic_search(
        query=query,
        tables=['events', 'code_chunks', 'decisions'],
        top_k=3,
        similarity_threshold=0.3
    )
    
    print(f"\n✓ Found {len(results)} relevant results:")
    for i, result in enumerate(results, 1):
        print(f"\n  {i}. [{result.table}] (similarity: {result.similarity_score:.3f})")
        print(f"     {result.content[:100]}...")
        if result.metadata:
            print(f"     Metadata: {result.metadata}")
    
    # Use retrieve_docs tool
    print("\n6. Using retrieve_docs tool...")
    
    retrieve_docs = RetrieveDocsTool(ltm)
    
    context = retrieve_docs.retrieve(
        query="JWT authentication implementation",
        search_memory=True,
        search_docs=False,
        top_k=3
    )
    
    print(f"✓ Retrieved {context['total_results']} results")
    print("\nFormatted context for LLM:")
    print("-" * 70)
    print(context['formatted_context'][:500] + "...")
    
    # Short-term memory summary
    print("\n7. Short-term memory summary:")
    summary = stm.get_summary()
    print(f"  Session ID: {summary['session_id']}")
    print(f"  Total entries: {summary['total_entries']}")
    print(f"  Current step: {summary['current_step']}")
    print(f"  Entries by type: {summary['entries_by_type']}")
    
    # Long-term memory statistics
    print("\n8. Long-term memory statistics:")
    stats = ltm.get_statistics()
    for table_name, table_stats in stats.items():
        print(f"  {table_name}:")
        print(f"    Rows: {table_stats['row_count']}")
        print(f"    Size: {table_stats['total_size']}")
    
    # Export session
    print("\n9. Exporting session...")
    export_path = f"logs/sessions/{stm.session_id}.json"
    os.makedirs(os.path.dirname(export_path), exist_ok=True)
    stm.export_to_json(export_path)
    print(f"✓ Session exported to: {export_path}")
    
    # Cleanup
    ltm.close()
    
    print("\n" + "=" * 70)
    print("Example completed successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
