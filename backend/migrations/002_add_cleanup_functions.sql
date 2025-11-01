
-- Migration: Add cleanup and archival functions
-- Description: Functions for managing database size and archiving old data
-- Date: 2025-11-01

-- Create archived tables for old data
CREATE TABLE IF NOT EXISTS archived_events (LIKE events INCLUDING ALL);
CREATE TABLE IF NOT EXISTS archived_code_chunks (LIKE code_chunks INCLUDING ALL);
CREATE TABLE IF NOT EXISTS archived_decisions (LIKE decisions INCLUDING ALL);

-- Function to archive old events (older than retention_days)
CREATE OR REPLACE FUNCTION archive_old_events(retention_days INTEGER DEFAULT 90)
RETURNS INTEGER AS $$
DECLARE
    archived_count INTEGER;
BEGIN
    WITH moved_rows AS (
        DELETE FROM events
        WHERE timestamp < CURRENT_TIMESTAMP - (retention_days || ' days')::INTERVAL
        RETURNING *
    )
    INSERT INTO archived_events SELECT * FROM moved_rows;
    
    GET DIAGNOSTICS archived_count = ROW_COUNT;
    RETURN archived_count;
END;
$$ LANGUAGE plpgsql;

-- Function to archive old decisions
CREATE OR REPLACE FUNCTION archive_old_decisions(retention_days INTEGER DEFAULT 90)
RETURNS INTEGER AS $$
DECLARE
    archived_count INTEGER;
BEGIN
    WITH moved_rows AS (
        DELETE FROM decisions
        WHERE timestamp < CURRENT_TIMESTAMP - (retention_days || ' days')::INTERVAL
        RETURNING *
    )
    INSERT INTO archived_decisions SELECT * FROM moved_rows;
    
    GET DIAGNOSTICS archived_count = ROW_COUNT;
    RETURN archived_count;
END;
$$ LANGUAGE plpgsql;

-- Function to cleanup old code chunks (keep only recent versions)
CREATE OR REPLACE FUNCTION cleanup_old_code_chunks(retention_days INTEGER DEFAULT 180)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    WITH moved_rows AS (
        DELETE FROM code_chunks
        WHERE created_at < CURRENT_TIMESTAMP - (retention_days || ' days')::INTERVAL
        RETURNING *
    )
    INSERT INTO archived_code_chunks SELECT * FROM moved_rows;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Function to get database statistics
CREATE OR REPLACE FUNCTION get_memory_stats()
RETURNS TABLE(
    table_name TEXT,
    row_count BIGINT,
    total_size TEXT,
    table_size TEXT,
    indexes_size TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        'events'::TEXT,
        COUNT(*)::BIGINT,
        pg_size_pretty(pg_total_relation_size('events')),
        pg_size_pretty(pg_table_size('events')),
        pg_size_pretty(pg_indexes_size('events'))
    FROM events
    UNION ALL
    SELECT 
        'code_chunks'::TEXT,
        COUNT(*)::BIGINT,
        pg_size_pretty(pg_total_relation_size('code_chunks')),
        pg_size_pretty(pg_table_size('code_chunks')),
        pg_size_pretty(pg_indexes_size('code_chunks'))
    FROM code_chunks
    UNION ALL
    SELECT 
        'decisions'::TEXT,
        COUNT(*)::BIGINT,
        pg_size_pretty(pg_total_relation_size('decisions')),
        pg_size_pretty(pg_table_size('decisions')),
        pg_size_pretty(pg_indexes_size('decisions'))
    FROM decisions;
END;
$$ LANGUAGE plpgsql;

-- Function to vacuum and analyze tables for performance
CREATE OR REPLACE FUNCTION maintain_memory_tables()
RETURNS VOID AS $$
BEGIN
    VACUUM ANALYZE events;
    VACUUM ANALYZE code_chunks;
    VACUUM ANALYZE decisions;
END;
$$ LANGUAGE plpgsql;
