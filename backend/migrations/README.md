
# Database Migrations

This directory contains SQL migration scripts for the FVS-Agent memory system using PostgreSQL with pgvector.

## Prerequisites

1. **PostgreSQL 12+** installed
2. **pgvector extension** installed

### Installing pgvector on Ubuntu

```bash
# Install PostgreSQL development files
sudo apt-get update
sudo apt-get install -y postgresql-server-dev-all

# Clone and install pgvector
cd /tmp
git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git
cd pgvector
make
sudo make install
```

## Migration Files

### 001_initial_schema.sql
Creates the core tables for the memory system:
- `events`: Agent actions and events
- `code_chunks`: Code snippets with context
- `decisions`: Agent decisions with reasoning

Each table includes:
- Vector embeddings (1536 dimensions for OpenAI ada-002)
- Metadata JSONB fields
- Efficient indexes including IVFFlat for vector similarity search
- Automatic timestamp updates

### 002_add_cleanup_functions.sql
Adds database maintenance functions:
- `archive_old_events(retention_days)`: Archive events older than N days
- `archive_old_decisions(retention_days)`: Archive decisions older than N days
- `cleanup_old_code_chunks(retention_days)`: Cleanup old code chunks
- `get_memory_stats()`: Get database statistics and sizes
- `maintain_memory_tables()`: Vacuum and analyze tables

## Running Migrations

### Option 1: Using psql (Recommended for Development)

```bash
# Set your database credentials
export PGUSER=postgres
export PGPASSWORD=your_password
export PGHOST=localhost
export PGDATABASE=fvs_agent

# Run migrations in order
psql -f 001_initial_schema.sql
psql -f 002_add_cleanup_functions.sql
```

### Option 2: Using the Migration Script

```bash
# Run the automated migration script
cd /home/ubuntu/code_artifacts/ai_agent_framework/backend
python run_migrations.py
```

## Database Configuration

Create a `.env` file in the backend directory with:

```env
# PostgreSQL Configuration
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=fvs_agent
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password

# Memory Configuration
MEMORY_RETENTION_DAYS=90
CODE_CHUNK_RETENTION_DAYS=180
MAX_MEMORY_SIZE_GB=10
```

## Verification

After running migrations, verify the setup:

```sql
-- Check if pgvector is installed
SELECT * FROM pg_extension WHERE extname = 'vector';

-- Check tables were created
\dt

-- Check indexes
\di

-- View memory statistics
SELECT * FROM get_memory_stats();
```

## Maintenance

### Manual Cleanup

```sql
-- Archive old data (older than 90 days)
SELECT archive_old_events(90);
SELECT archive_old_decisions(90);
SELECT cleanup_old_code_chunks(180);

-- Maintain tables
SELECT maintain_memory_tables();
```

### Automated Cleanup

Set up a cron job for regular maintenance:

```bash
# Add to crontab (run daily at 2 AM)
0 2 * * * psql -d fvs_agent -c "SELECT archive_old_events(90); SELECT maintain_memory_tables();"
```

## Rollback

To rollback migrations:

```sql
-- Drop all tables and functions
DROP TABLE IF EXISTS events CASCADE;
DROP TABLE IF EXISTS code_chunks CASCADE;
DROP TABLE IF EXISTS decisions CASCADE;
DROP TABLE IF EXISTS archived_events CASCADE;
DROP TABLE IF EXISTS archived_code_chunks CASCADE;
DROP TABLE IF EXISTS archived_decisions CASCADE;

DROP FUNCTION IF EXISTS update_updated_at_column() CASCADE;
DROP FUNCTION IF EXISTS archive_old_events(INTEGER);
DROP FUNCTION IF EXISTS archive_old_decisions(INTEGER);
DROP FUNCTION IF EXISTS cleanup_old_code_chunks(INTEGER);
DROP FUNCTION IF EXISTS get_memory_stats();
DROP FUNCTION IF EXISTS maintain_memory_tables();
```

## Notes

- Vector indexes use IVFFlat algorithm with 100 lists (adjustable for your dataset size)
- Embedding dimensions are 1536 (OpenAI ada-002 standard)
- All timestamps are stored in UTC with timezone support
- JSONB metadata fields allow flexible schema evolution
