
"""
Long-term memory for FVS-Agent using PostgreSQL + pgvector.

Provides persistent storage and semantic search across:
- Events: Agent actions and events
- Code chunks: Code snippets with context
- Decisions: Agent decisions with reasoning
"""

import os
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import psycopg2
from psycopg2.extras import RealDictCursor, execute_values
from psycopg2.pool import SimpleConnectionPool
import openai
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Event:
    """Represents an agent event."""
    event_type: str
    description: str
    metadata: Dict[str, Any]
    timestamp: Optional[datetime] = None
    id: Optional[int] = None
    embedding: Optional[List[float]] = None


@dataclass
class CodeChunk:
    """Represents a code chunk."""
    file_path: str
    chunk_content: str
    language: str
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    context_before: Optional[str] = None
    context_after: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    id: Optional[int] = None
    embedding: Optional[List[float]] = None


@dataclass
class Decision:
    """Represents an agent decision."""
    decision_type: str
    reasoning: str
    outcome: Optional[str] = None
    success: Optional[bool] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: Optional[datetime] = None
    id: Optional[int] = None
    embedding: Optional[List[float]] = None


@dataclass
class SearchResult:
    """Represents a search result with similarity score."""
    table: str
    id: int
    content: str
    metadata: Dict[str, Any]
    timestamp: Optional[datetime]
    similarity_score: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'table': self.table,
            'id': self.id,
            'content': self.content,
            'metadata': self.metadata,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'similarity_score': self.similarity_score,
        }


class LongTermMemory:
    """
    Long-term memory manager using PostgreSQL + pgvector.
    
    Provides semantic search across events, code chunks, and decisions.
    """
    
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        database: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        pool_size: int = 5
    ):
        """
        Initialize long-term memory.
        
        Args:
            host: PostgreSQL host
            port: PostgreSQL port
            database: Database name
            user: Database user
            password: Database password
            pool_size: Connection pool size
        """
        self.host = host or os.getenv('POSTGRES_HOST', 'localhost')
        self.port = port or int(os.getenv('POSTGRES_PORT', '5432'))
        self.database = database or os.getenv('POSTGRES_DB', 'fvs_agent')
        self.user = user or os.getenv('POSTGRES_USER', 'postgres')
        self.password = password or os.getenv('POSTGRES_PASSWORD', '')
        
        # Initialize connection pool
        self.pool = SimpleConnectionPool(
            1, pool_size,
            host=self.host,
            port=self.port,
            database=self.database,
            user=self.user,
            password=self.password
        )
        
        # Initialize OpenAI for embeddings
        openai.api_key = os.getenv('OPENAI_API_KEY')
    
    def _get_connection(self):
        """Get a connection from the pool."""
        return self.pool.getconn()
    
    def _return_connection(self, conn):
        """Return a connection to the pool."""
        self.pool.putconn(conn)
    
    def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using OpenAI.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector (1536 dimensions)
        """
        try:
            response = openai.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error generating embedding: {e}")
            # Return zero vector as fallback
            return [0.0] * 1536
    
    def store_event(
        self,
        event_type: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Store an event in long-term memory.
        
        Args:
            event_type: Type of event
            description: Event description
            metadata: Additional metadata
            
        Returns:
            ID of stored event
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # Generate embedding
            embedding = self._generate_embedding(
                f"{event_type}: {description}"
            )
            
            # Insert event
            cursor.execute("""
                INSERT INTO events (event_type, description, metadata, embedding)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """, (
                event_type,
                description,
                psycopg2.extras.Json(metadata or {}),
                embedding
            ))
            
            event_id = cursor.fetchone()[0]
            conn.commit()
            
            return event_id
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            self._return_connection(conn)
    
    def store_code_chunk(
        self,
        file_path: str,
        chunk_content: str,
        language: str,
        start_line: Optional[int] = None,
        end_line: Optional[int] = None,
        context_before: Optional[str] = None,
        context_after: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Store a code chunk in long-term memory.
        
        Args:
            file_path: Path to the file
            chunk_content: Code content
            language: Programming language
            start_line: Starting line number
            end_line: Ending line number
            context_before: Context before the chunk
            context_after: Context after the chunk
            metadata: Additional metadata
            
        Returns:
            ID of stored code chunk
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # Generate embedding
            embedding_text = f"{file_path} {language}:\n{chunk_content}"
            embedding = self._generate_embedding(embedding_text)
            
            # Insert code chunk
            cursor.execute("""
                INSERT INTO code_chunks (
                    file_path, chunk_content, language,
                    start_line, end_line, context_before, context_after,
                    metadata, embedding
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                file_path,
                chunk_content,
                language,
                start_line,
                end_line,
                context_before,
                context_after,
                psycopg2.extras.Json(metadata or {}),
                embedding
            ))
            
            chunk_id = cursor.fetchone()[0]
            conn.commit()
            
            return chunk_id
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            self._return_connection(conn)
    
    def store_decision(
        self,
        decision_type: str,
        reasoning: str,
        outcome: Optional[str] = None,
        success: Optional[bool] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Store a decision in long-term memory.
        
        Args:
            decision_type: Type of decision
            reasoning: Decision reasoning
            outcome: Outcome of the decision
            success: Whether decision was successful
            metadata: Additional metadata
            
        Returns:
            ID of stored decision
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # Generate embedding
            embedding_text = f"{decision_type}: {reasoning}"
            if outcome:
                embedding_text += f"\nOutcome: {outcome}"
            embedding = self._generate_embedding(embedding_text)
            
            # Insert decision
            cursor.execute("""
                INSERT INTO decisions (
                    decision_type, reasoning, outcome, success,
                    metadata, embedding
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                decision_type,
                reasoning,
                outcome,
                success,
                psycopg2.extras.Json(metadata or {}),
                embedding
            ))
            
            decision_id = cursor.fetchone()[0]
            conn.commit()
            
            return decision_id
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            self._return_connection(conn)
    
    def semantic_search(
        self,
        query: str,
        tables: Optional[List[str]] = None,
        top_k: int = 5,
        similarity_threshold: float = 0.5
    ) -> List[SearchResult]:
        """
        Perform semantic search across memory tables.
        
        Args:
            query: Search query
            tables: Tables to search (default: all tables)
            top_k: Number of results to return per table
            similarity_threshold: Minimum similarity score
            
        Returns:
            List of search results with similarity scores
        """
        if tables is None:
            tables = ['events', 'code_chunks', 'decisions']
        
        # Generate query embedding
        query_embedding = self._generate_embedding(query)
        
        results = []
        conn = self._get_connection()
        
        try:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Search events
            if 'events' in tables:
                cursor.execute("""
                    SELECT
                        id,
                        event_type,
                        description,
                        metadata,
                        timestamp,
                        1 - (embedding <=> %s::vector) as similarity
                    FROM events
                    WHERE 1 - (embedding <=> %s::vector) > %s
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                """, (query_embedding, query_embedding, similarity_threshold,
                      query_embedding, top_k))
                
                for row in cursor.fetchall():
                    results.append(SearchResult(
                        table='events',
                        id=row['id'],
                        content=row['description'],
                        metadata={
                            'event_type': row['event_type'],
                            **dict(row['metadata'])
                        },
                        timestamp=row['timestamp'],
                        similarity_score=row['similarity']
                    ))
            
            # Search code chunks
            if 'code_chunks' in tables:
                cursor.execute("""
                    SELECT
                        id,
                        file_path,
                        chunk_content,
                        language,
                        start_line,
                        end_line,
                        metadata,
                        created_at,
                        1 - (embedding <=> %s::vector) as similarity
                    FROM code_chunks
                    WHERE 1 - (embedding <=> %s::vector) > %s
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                """, (query_embedding, query_embedding, similarity_threshold,
                      query_embedding, top_k))
                
                for row in cursor.fetchall():
                    results.append(SearchResult(
                        table='code_chunks',
                        id=row['id'],
                        content=row['chunk_content'],
                        metadata={
                            'file_path': row['file_path'],
                            'language': row['language'],
                            'start_line': row['start_line'],
                            'end_line': row['end_line'],
                            **dict(row['metadata'])
                        },
                        timestamp=row['created_at'],
                        similarity_score=row['similarity']
                    ))
            
            # Search decisions
            if 'decisions' in tables:
                cursor.execute("""
                    SELECT
                        id,
                        decision_type,
                        reasoning,
                        outcome,
                        success,
                        metadata,
                        timestamp,
                        1 - (embedding <=> %s::vector) as similarity
                    FROM decisions
                    WHERE 1 - (embedding <=> %s::vector) > %s
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                """, (query_embedding, query_embedding, similarity_threshold,
                      query_embedding, top_k))
                
                for row in cursor.fetchall():
                    results.append(SearchResult(
                        table='decisions',
                        id=row['id'],
                        content=row['reasoning'],
                        metadata={
                            'decision_type': row['decision_type'],
                            'outcome': row['outcome'],
                            'success': row['success'],
                            **dict(row['metadata'])
                        },
                        timestamp=row['timestamp'],
                        similarity_score=row['similarity']
                    ))
            
            # Sort by similarity score
            results.sort(key=lambda x: x.similarity_score, reverse=True)
            
            return results[:top_k]
            
        finally:
            cursor.close()
            self._return_connection(conn)
    
    def get_recent_events(self, limit: int = 10) -> List[Event]:
        """Get recent events."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT id, event_type, description, metadata, timestamp
                FROM events
                ORDER BY timestamp DESC
                LIMIT %s
            """, (limit,))
            
            return [
                Event(
                    id=row['id'],
                    event_type=row['event_type'],
                    description=row['description'],
                    metadata=dict(row['metadata']),
                    timestamp=row['timestamp']
                )
                for row in cursor.fetchall()
            ]
        finally:
            cursor.close()
            self._return_connection(conn)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get memory statistics."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("SELECT * FROM get_memory_stats()")
            
            stats = {}
            for row in cursor.fetchall():
                stats[row['table_name']] = {
                    'row_count': row['row_count'],
                    'total_size': row['total_size'],
                    'table_size': row['table_size'],
                    'indexes_size': row['indexes_size']
                }
            
            return stats
        finally:
            cursor.close()
            self._return_connection(conn)
    
    def cleanup_old_data(self, retention_days: int = 90) -> Dict[str, int]:
        """
        Archive old data.
        
        Args:
            retention_days: Days to keep data
            
        Returns:
            Dictionary with archived counts per table
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            results = {}
            
            # Archive events
            cursor.execute("SELECT archive_old_events(%s)", (retention_days,))
            results['events'] = cursor.fetchone()[0]
            
            # Archive decisions
            cursor.execute("SELECT archive_old_decisions(%s)", (retention_days,))
            results['decisions'] = cursor.fetchone()[0]
            
            # Cleanup code chunks
            cursor.execute("SELECT cleanup_old_code_chunks(%s)", (retention_days,))
            results['code_chunks'] = cursor.fetchone()[0]
            
            # Maintain tables
            cursor.execute("SELECT maintain_memory_tables()")
            
            conn.commit()
            
            return results
            
        finally:
            cursor.close()
            self._return_connection(conn)
    
    def close(self):
        """Close all connections."""
        if self.pool:
            self.pool.closeall()
