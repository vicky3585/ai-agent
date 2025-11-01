# Phase 3 Examples

This directory contains comprehensive examples demonstrating Phase 3 memory and RAG capabilities.

## Examples

### 1. `phase3_example_basic.py`

**Purpose:** Introduction to memory and RAG basics

**What it demonstrates:**
- Initializing short-term and long-term memory
- Adding entries to scratchpad
- Storing events, code chunks, and decisions
- Performing semantic search
- Using the retrieve_docs tool
- Exporting session data

**Run:**
```bash
cd examples
python phase3_example_basic.py
```

**Expected output:**
- Connection confirmation
- Memory operations
- Search results with similarity scores
- Session export

---

### 2. `phase3_example_citations.py`

**Purpose:** Demonstrates citation-based decision making (CORE CAPABILITY)

**What it demonstrates:**
- Agent retrieving context before planning
- Creating plans with citations
- Making decisions that reference past experiences
- Code edits with citation-based reasoning
- Error recovery using similar past errors
- Complete execution log with citations

**Run:**
```bash
cd examples
python phase3_example_citations.py
```

**Key output sections:**
1. Historical data population
2. Context retrieval with citations
3. Plan generation citing sources
4. Decision making with reasoning
5. Code edits referencing patterns
6. Citation summary

---

### 3. `phase3_example_full_cycle.py`

**Purpose:** Complete end-to-end agent cycle with memory

**What it demonstrates:**
- Full agent lifecycle from start to finish
- Memory integration at every step
- 10-phase execution cycle:
  1. Initialization
  2. Historical data population
  3. Task start
  4. Context retrieval
  5. Planning with citations
  6. Step-by-step execution
  7. Error handling
  8. Run completion
  9. Memory analysis
  10. Export and cleanup

**Run:**
```bash
cd examples
python phase3_example_full_cycle.py
```

**Expected duration:** ~30 seconds

---

## Prerequisites

Before running examples:

1. **PostgreSQL with pgvector installed**
   ```bash
   sudo systemctl status postgresql
   ```

2. **Database created and migrated**
   ```bash
   cd ../backend
   python run_migrations.py
   ```

3. **Environment configured**
   ```bash
   # .env file must have:
   POSTGRES_HOST=localhost
   POSTGRES_DB=fvs_agent
   POSTGRES_USER=your_user
   POSTGRES_PASSWORD=your_password
   OPENAI_API_KEY=your_key
   ```

4. **Dependencies installed**
   ```bash
   pip install psycopg2-binary openai python-dotenv
   ```

## Troubleshooting

### "Connection refused"
```bash
# Check PostgreSQL is running
sudo systemctl start postgresql
```

### "Database does not exist"
```bash
# Run migrations
cd ../backend
python run_migrations.py
```

### "No module named 'app'"
```bash
# Run from examples directory
cd examples
python phase3_example_basic.py
```

### "Extension 'vector' not found"
```bash
# Install pgvector
cd /tmp
git clone https://github.com/pgvector/pgvector.git
cd pgvector
make && sudo make install
sudo systemctl restart postgresql
```

## Understanding the Output

### Similarity Scores

```
[events] (similarity: 0.856)
```
- Score range: 0.0 to 1.0
- > 0.7: Highly relevant
- 0.5-0.7: Moderately relevant
- < 0.5: May not be relevant

### Citation Format

```
[source_table:id, score=0.85] - Description
```
- `source_table`: events, code_chunks, or decisions
- `id`: Database record ID
- `score`: Similarity/relevance score

### Memory Stats

```
events: 156 rows, 2.5 MB
code_chunks: 89 rows, 1.8 MB
decisions: 45 rows, 512 kB
```

## Next Steps

After running examples:

1. **Review exported sessions**
   ```bash
   cat logs/sessions/example_basic_001.json
   ```

2. **Query database directly**
   ```bash
   psql -d fvs_agent -c "SELECT * FROM get_memory_stats();"
   ```

3. **Integrate with your agent**
   - Copy patterns from `memory_integration.py`
   - Add retrieve_docs calls before planning
   - Record decisions with citations
   - Handle errors using past solutions

4. **Customize for your use case**
   - Adjust similarity thresholds
   - Add custom metadata
   - Implement domain-specific search
   - Create custom citation formats

## Additional Resources

- Main README: `../PHASE3_README.md`
- API Documentation: `../backend/app/memory/`
- Database schema: `../backend/migrations/`
- Configuration: `../backend/config/memory_config.py`
