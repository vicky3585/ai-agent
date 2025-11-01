
-- Migration: Initial Schema for FVS-Agent Memory System
-- Description: Creates tables for events, code_chunks, and decisions with pgvector support
-- Date: 2025-11-01

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create events table for storing agent actions and events
CREATE TABLE IF NOT EXISTS events (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    event_type VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    embedding vector(1536),  -- OpenAI ada-002 embedding dimension
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create code_chunks table for storing code snippets with context
CREATE TABLE IF NOT EXISTS code_chunks (
    id SERIAL PRIMARY KEY,
    file_path VARCHAR(500) NOT NULL,
    chunk_content TEXT NOT NULL,
    language VARCHAR(50),
    start_line INTEGER,
    end_line INTEGER,
    context_before TEXT,
    context_after TEXT,
    metadata JSONB DEFAULT '{}',
    embedding vector(1536),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create decisions table for storing agent decisions
CREATE TABLE IF NOT EXISTS decisions (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    decision_type VARCHAR(100) NOT NULL,
    reasoning TEXT NOT NULL,
    outcome TEXT,
    success BOOLEAN,
    metadata JSONB DEFAULT '{}',
    embedding vector(1536),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for efficient querying
CREATE INDEX idx_events_timestamp ON events(timestamp DESC);
CREATE INDEX idx_events_event_type ON events(event_type);
CREATE INDEX idx_events_metadata ON events USING gin(metadata);
CREATE INDEX idx_events_embedding ON events USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX idx_code_chunks_file_path ON code_chunks(file_path);
CREATE INDEX idx_code_chunks_language ON code_chunks(language);
CREATE INDEX idx_code_chunks_metadata ON code_chunks USING gin(metadata);
CREATE INDEX idx_code_chunks_embedding ON code_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX idx_decisions_timestamp ON decisions(timestamp DESC);
CREATE INDEX idx_decisions_decision_type ON decisions(decision_type);
CREATE INDEX idx_decisions_success ON decisions(success);
CREATE INDEX idx_decisions_metadata ON decisions USING gin(metadata);
CREATE INDEX idx_decisions_embedding ON decisions USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers to auto-update updated_at
CREATE TRIGGER update_events_updated_at BEFORE UPDATE ON events
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_code_chunks_updated_at BEFORE UPDATE ON code_chunks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_decisions_updated_at BEFORE UPDATE ON decisions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE events IS 'Stores agent actions and events with semantic embeddings';
COMMENT ON TABLE code_chunks IS 'Stores code snippets with context for retrieval';
COMMENT ON TABLE decisions IS 'Stores agent decisions with reasoning and outcomes';

COMMENT ON COLUMN events.embedding IS 'Vector embedding for semantic search (OpenAI ada-002, 1536 dims)';
COMMENT ON COLUMN code_chunks.embedding IS 'Vector embedding for semantic search (OpenAI ada-002, 1536 dims)';
COMMENT ON COLUMN decisions.embedding IS 'Vector embedding for semantic search (OpenAI ada-002, 1536 dims)';
