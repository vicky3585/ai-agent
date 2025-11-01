# Phase 3: Memory + RAG Context for FVS-Agent

## Overview

Phase 3 adds sophisticated memory and retrieval capabilities to the FVS-Agent system, enabling the agent to:

- **Learn from past experiences** through long-term memory storage
- **Retrieve relevant context** when planning and problem-solving
- **Cite sources** when making decisions
- **Recover from errors** by finding similar past solutions
- **Track execution** through detailed session logs

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     FVS-Agent Core                          │
│  ┌───────────────┐  ┌────────────────┐  ┌────────────────┐ │
│  │  Orchestrator │←→│ Memory Manager │←→│  RAG System    │ │
│  └───────────────┘  └────────────────┘  └────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┴───────────────┐
              │                               │
      ┌───────▼────────┐            ┌────────▼────────┐
      │  Short-term    │            │   Long-term     │
      │    Memory      │            │     Memory      │
      │  (Scratchpad)  │            │ (PostgreSQL +   │
      │                │            │   pgvector)     │
      └────────────────┘            └─────────────────┘
      • Session logs                 • Events DB
      • Plan steps                   • Code chunks
      • Decisions                    • Past decisions
      • Errors                       • Semantic search
      • Test results                 • Citations
```

## Components

### 1. Short-term Memory (Scratchpad)

Session-based memory that stores everything that happens during an agent run:

- **Plan steps**: Each step in the execution plan
- **Code edits**: All code modifications with reasons
- **Test results**: Test execution outcomes
- **Errors**: Error messages and context
- **Retry attempts**: Failed attempts and recovery actions
- **Decisions**: Agent decisions with reasoning
- **Citations**: Retrieved context used in decisions

**Key Features:**
- Automatically cleared between runs
- Fast in-memory storage
- Exportable to JSON for debugging
- Structured by entry type and step number

### 2. Long-term Memory (PostgreSQL + pgvector)

Persistent storage with semantic search capabilities:

**Tables:**
- `events`: Agent actions and events
- `code_chunks`: Code snippets with context
- `decisions`: Decision history with reasoning and outcomes

**Features:**
- Vector embeddings for semantic similarity search
- Efficient indexes (IVFFlat for vectors, GIN for JSONB)
- Automatic timestamping and metadata
- Archival system for old data
- Connection pooling for performance

### 3. RAG System (Retrieve Docs Tool)

Retrieves relevant context from multiple sources:

**Sources:**
- Long-term memory (events, code, decisions)
- README files
- API documentation
- Prior run logs

**Search Methods:**
- Semantic search using OpenAI embeddings
- Keyword matching for documentation
- Similarity-based error matching
- Language-filtered code examples

### 4. Citation Manager

Tracks and formats retrieved context:

- Unique citation tracking
- Relevance scoring
- Source attribution (table, ID, timestamp)
- Multiple formatting options (markdown, inline, prompt)

## Installation & Setup

### Prerequisites

1. **PostgreSQL 12+** with **pgvector extension**
2. **Python 3.9+**
3. **OpenAI API key** for embeddings

### Step 1: Install PostgreSQL and pgvector

```bash
# Update package list
sudo apt-get update

# Install PostgreSQL
sudo apt-get install -y postgresql postgresql-contrib

# Install pgvector dependencies
sudo apt-get install -y postgresql-server-dev-all git build-essential

# Clone and install pgvector
cd /tmp
git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git
cd pgvector
make
sudo make install

# Start PostgreSQL
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### Step 2: Create Database

```bash
# Switch to postgres user
sudo -u postgres psql

# Create database and user
CREATE DATABASE fvs_agent;
CREATE USER fvs_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE fvs_agent TO fvs_user;
\q
```

### Step 3: Configure Environment

```bash
# Copy the Phase 3 environment template
cp .env.phase3.example .env

# Edit .env and set your credentials
nano .env
```

Required settings:
```bash
# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=fvs_agent
POSTGRES_USER=fvs_user
POSTGRES_PASSWORD=your_secure_password

# OpenAI
OPENAI_API_KEY=your_openai_api_key
```

### Step 4: Run Migrations

```bash
# Navigate to backend
cd backend

# Install dependencies
pip install psycopg2-binary python-dotenv openai

# Run migrations
python run_migrations.py
```

Expected output:
```
============================================================
FVS-Agent Memory System - Database Migration Runner
============================================================
✓ Database fvs_agent already exists
Connecting to database...
✓ Connected successfully
Checking pgvector extension...
✓ pgvector is available

Running migration: 001_initial_schema.sql
✓ Successfully applied 001_initial_schema.sql

Running migration: 002_add_cleanup_functions.sql
✓ Successfully applied 002_add_cleanup_functions.sql

============================================================
Migration Summary
============================================================
Applied: 2
Skipped: 0
Total:   2

✓ Migrations completed successfully!
```

### Step 5: Verify Installation

```bash
# Connect to database
psql -h localhost -U fvs_user -d fvs_agent

# Check tables
\dt

# Check pgvector extension
SELECT * FROM pg_extension WHERE extname = 'vector';

# Check memory stats
SELECT * FROM get_memory_stats();
```

## Usage

### Basic Usage Example

```python
from app.memory import ShortTermMemory, LongTermMemory
from app.rag import RetrieveDocsTool
from app.agent.memory_integration import MemoryIntegratedAgent

# Initialize long-term memory
ltm = LongTermMemory()

# Initialize memory-integrated agent
agent = MemoryIntegratedAgent(
    long_term_memory=ltm,
    docs_paths=['./docs', './README.md']
)

# Start a new task
task = "Create a REST API endpoint for user authentication"
agent.start_new_run(task)

# Retrieve relevant context
context = agent.retrieve_context_for_planning(task)
print(context['formatted_context'])

# Create plan with context
plan = agent.create_plan_with_context(task, context)

# Execute steps
for i, step in enumerate(plan, 1):
    result = agent.execute_step_with_memory(
        step_number=i,
        step_description=step,
        action="implement"
    )
    print(f"Step {i} result: {result}")

# Complete run
report = agent.complete_run(success=True, summary="API endpoint created")
print(report)
```

### Storing Events

```python
# Store an event
event_id = ltm.store_event(
    event_type='code_generation',
    description='Generated authentication endpoint',
    metadata={
        'file': 'api/auth.py',
        'lines': 150,
        'language': 'python'
    }
)
```

### Storing Code Chunks

```python
# Store a code chunk
chunk_id = ltm.store_code_chunk(
    file_path='api/auth.py',
    chunk_content='''
def authenticate_user(username: str, password: str):
    """Authenticate a user."""
    # Implementation...
''',
    language='python',
    start_line=45,
    end_line=55,
    metadata={'function': 'authenticate_user'}
)
```

### Storing Decisions

```python
# Store a decision
decision_id = ltm.store_decision(
    decision_type='architecture',
    reasoning='Using JWT for stateless authentication',
    outcome='Implemented JWT-based auth',
    success=True,
    metadata={'alternative': 'session-based auth'}
)
```

### Semantic Search

```python
# Search across all tables
results = ltm.semantic_search(
    query="How to implement user authentication?",
    tables=['events', 'code_chunks', 'decisions'],
    top_k=5,
    similarity_threshold=0.5
)

for result in results:
    print(f"[{result.table}] {result.content}")
    print(f"Similarity: {result.similarity_score:.2f}")
    print(f"Metadata: {result.metadata}")
    print()
```

### Using Retrieve Docs Tool

```python
# Initialize tool
retrieve_docs = RetrieveDocsTool(ltm, docs_paths=['./docs'])

# Retrieve context
context = retrieve_docs.retrieve(
    query="user authentication best practices",
    search_memory=True,
    search_docs=True,
    top_k=5
)

# Get formatted context for LLM prompt
print(context['formatted_context'])

# Get similar errors
error_context = retrieve_docs.retrieve_similar_errors(
    error_message="Connection refused on port 5432",
    top_k=3
)

# Get code examples
code_examples = retrieve_docs.retrieve_code_examples(
    description="JWT token validation",
    language="python",
    top_k=5
)

# Get past decisions
past_decisions = retrieve_docs.retrieve_past_decisions(
    context="database schema design",
    decision_type="architecture",
    top_k=3
)
```

### Citation Management

```python
from app.memory.citations import CitationManager

# Initialize citation manager
citation_mgr = CitationManager()

# Add citations from search results
citations = citation_mgr.add_from_search_results(results)

# Format for prompt
prompt_context = citation_mgr.format_for_prompt(
    max_citations=5,
    include_content=True
)

# Format citation list
citation_list = citation_mgr.format_citation_list()

# Export citations
citations_json = citation_mgr.export_to_json()
```

### Error Handling with Memory

```python
try:
    # Some operation that might fail
    result = execute_operation()
except Exception as e:
    # Handle error with memory
    similar_errors = agent.handle_error_with_memory(
        error_type=type(e).__name__,
        error_message=str(e),
        context={'operation': 'execute_operation'}
    )
    
    if similar_errors['similar_errors_found'] > 0:
        print("Found similar past errors:")
        print(similar_errors['formatted_context'])
        
        # Retry with solution from past
        agent.handle_retry(
            attempt_number=1,
            reason="Using solution from similar past error",
            action="execute_operation"
        )
```

## Advanced Features

### Session Export

```python
# Export session to JSON
agent.export_session('logs/session_20250101_123456.json')

# Or export manually
session_data = agent.stm.export_to_dict()
execution_log = agent.stm.get_execution_log()
```

### Database Maintenance

```python
# Get database statistics
stats = ltm.get_statistics()
for table_name, table_stats in stats.items():
    print(f"{table_name}:")
    print(f"  Rows: {table_stats['row_count']}")
    print(f"  Size: {table_stats['total_size']}")

# Cleanup old data
archived = ltm.cleanup_old_data(retention_days=90)
print(f"Archived events: {archived['events']}")
print(f"Archived decisions: {archived['decisions']}")
print(f"Archived code chunks: {archived['code_chunks']}")
```

### Custom Memory Entries

```python
# Add custom entries to short-term memory
agent.stm.add_entry(
    entry_type=EntryType.TOOL_CALL,
    content="Called external API",
    metadata={
        'api': 'GitHub API',
        'endpoint': '/repos/user/repo',
        'response_time': 0.234
    }
)
```

## Configuration

See `.env.phase3.example` for all available configuration options.

### Key Configuration Options

| Setting | Default | Description |
|---------|---------|-------------|
| `POSTGRES_HOST` | localhost | PostgreSQL host |
| `POSTGRES_DB` | fvs_agent | Database name |
| `ENABLE_LONG_TERM_MEMORY` | true | Enable persistent memory |
| `MEMORY_RETENTION_DAYS` | 90 | Days to keep events |
| `MAX_RETRIEVE_RESULTS` | 10 | Max RAG results |
| `SIMILARITY_THRESHOLD` | 0.5 | Min similarity score |
| `EMBEDDING_MODEL` | text-embedding-ada-002 | OpenAI embedding model |

## Performance Optimization

### 1. Connection Pooling

```python
# Configure pool size based on concurrent users
ltm = LongTermMemory(pool_size=10)
```

### 2. Batch Operations

```python
# Store multiple items efficiently
events = [
    {'event_type': 'test', 'description': 'Event 1'},
    {'event_type': 'test', 'description': 'Event 2'},
]

for event in events:
    ltm.store_event(**event)
```

### 3. Index Optimization

```sql
-- Adjust IVFFlat lists based on dataset size
-- Rule of thumb: lists = sqrt(rows)
-- For 10,000 rows: lists = 100
-- For 100,000 rows: lists = 316

CREATE INDEX idx_events_embedding 
ON events USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 316);
```

### 4. Cleanup Schedule

```bash
# Add to crontab for automated cleanup
crontab -e

# Daily at 2 AM
0 2 * * * cd /path/to/backend && python -c "from app.memory import LongTermMemory; ltm = LongTermMemory(); ltm.cleanup_old_data(90)"
```

## Troubleshooting

### Issue: pgvector not installed

```bash
# Error: extension "vector" is not available
sudo apt-get install postgresql-server-dev-all
cd /tmp && git clone https://github.com/pgvector/pgvector.git
cd pgvector && make && sudo make install
sudo systemctl restart postgresql
```

### Issue: Connection refused

```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Check connection settings
psql -h localhost -U postgres -c "SELECT version();"

# Check pg_hba.conf for authentication settings
sudo nano /etc/postgresql/*/main/pg_hba.conf
```

### Issue: Out of memory

```python
# Reduce batch sizes and connection pool
ltm = LongTermMemory(pool_size=2)

# Cleanup old data more frequently
ltm.cleanup_old_data(retention_days=30)
```

### Issue: Slow queries

```sql
-- Analyze tables for query planner
ANALYZE events;
ANALYZE code_chunks;
ANALYZE decisions;

-- Check index usage
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes
WHERE schemaname = 'public';
```

## Testing

### Run Unit Tests

```bash
# Test short-term memory
python -m pytest tests/test_short_term_memory.py

# Test long-term memory
python -m pytest tests/test_long_term_memory.py

# Test RAG system
python -m pytest tests/test_retrieve_docs.py

# Test integration
python -m pytest tests/test_memory_integration.py
```

### Manual Testing

```bash
# Test database connection
python -c "from app.memory import LongTermMemory; ltm = LongTermMemory(); print('Connected!')"

# Test embedding generation
python -c "from app.memory import LongTermMemory; ltm = LongTermMemory(); emb = ltm._generate_embedding('test'); print(f'Embedding dim: {len(emb)}')"

# Test search
python -c "from app.memory import LongTermMemory; ltm = LongTermMemory(); results = ltm.semantic_search('test', top_k=1); print(f'Found {len(results)} results')"
```

## Migration from Previous Phases

Phase 3 is fully backward compatible with Phases 1 and 2:

1. **Phase 1** (Core Loop): Memory automatically tracks all plan steps and execution
2. **Phase 2** (Git Integration): Git operations are stored as events in memory

No changes required to existing code. Simply:

```python
# Before (Phase 1 & 2)
orchestrator = AgentOrchestrator()

# After (Phase 3)
from app.memory import LongTermMemory
ltm = LongTermMemory()
orchestrator = AgentOrchestrator(long_term_memory=ltm)
```

## What's Next

Phase 4 roadmap:
- Multi-agent collaboration with shared memory
- Advanced learning from successful patterns
- Automated memory consolidation
- Visual memory browser UI
- Memory-based performance analytics

## Support

For issues and questions:
- Check the [Troubleshooting](#troubleshooting) section
- Review logs in `logs/sessions/`
- Run `python run_migrations.py` to verify setup
- Check database stats: `SELECT * FROM get_memory_stats();`

## License

Same as main FVS-Agent project.
