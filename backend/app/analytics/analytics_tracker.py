
"""Analytics Tracker - Phase 6"""

import os
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from uuid import uuid4
import psycopg2
from psycopg2.extras import RealDictCursor, Json
from psycopg2.pool import SimpleConnectionPool
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class AnalyticsTracker:
    """Analytics tracking and storage for agent runs"""
    
    def __init__(self):
        """Initialize analytics tracker"""
        self.pool: Optional[SimpleConnectionPool] = None
        self._initialize_pool()
        self._ensure_schema()
    
    def _initialize_pool(self):
        """Initialize PostgreSQL connection pool"""
        try:
            self.pool = SimpleConnectionPool(
                minconn=1,
                maxconn=int(os.getenv('POSTGRES_POOL_SIZE', 5)),
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                database=os.getenv('POSTGRES_DB', 'fvs_agent'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD', '')
            )
            logger.info("✅ Analytics database connection pool initialized")
        except Exception as e:
            logger.warning(f"⚠️ Failed to initialize analytics database pool: {e}")
            self.pool = None
    
    @contextmanager
    def get_connection(self):
        """Get database connection from pool"""
        if not self.pool:
            raise Exception("Database pool not initialized")
        
        conn = self.pool.getconn()
        try:
            yield conn
        finally:
            self.pool.putconn(conn)
    
    def _ensure_schema(self):
        """Ensure analytics table exists"""
        if not self.pool:
            return
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    # Create run_analytics table
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS run_analytics (
                            id SERIAL PRIMARY KEY,
                            run_id VARCHAR(100) UNIQUE NOT NULL,
                            timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                            status VARCHAR(50) NOT NULL,
                            build_time FLOAT,
                            test_pass_rate FLOAT,
                            retry_count INTEGER DEFAULT 0,
                            token_usage INTEGER DEFAULT 0,
                            avg_latency FLOAT,
                            steps_completed INTEGER DEFAULT 0,
                            metadata JSONB,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    
                    # Create index for faster queries
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS idx_run_analytics_timestamp 
                        ON run_analytics(timestamp DESC)
                    """)
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS idx_run_analytics_status 
                        ON run_analytics(status)
                    """)
                    
                    conn.commit()
                    logger.info("✅ Analytics schema ensured")
        except Exception as e:
            logger.error(f"❌ Failed to ensure analytics schema: {e}")
    
    def track_run(
        self,
        run_id: str,
        status: str,
        build_time: Optional[float] = None,
        test_pass_rate: Optional[float] = None,
        retry_count: int = 0,
        token_usage: int = 0,
        avg_latency: Optional[float] = None,
        steps_completed: int = 0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Track analytics for an agent run
        
        Args:
            run_id: Unique run identifier
            status: Run status (success/failure)
            build_time: Build time in seconds
            test_pass_rate: Test pass rate percentage (0-100)
            retry_count: Number of retries
            token_usage: Total tokens used
            avg_latency: Average latency in milliseconds
            steps_completed: Number of steps completed
            metadata: Additional metadata
            
        Returns:
            True if tracking successful, False otherwise
        """
        if not self.pool:
            logger.warning("Analytics pool not initialized, skipping tracking")
            return False
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO run_analytics (
                            run_id, timestamp, status, build_time, test_pass_rate,
                            retry_count, token_usage, avg_latency, steps_completed, metadata
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        ON CONFLICT (run_id) DO UPDATE SET
                            status = EXCLUDED.status,
                            build_time = EXCLUDED.build_time,
                            test_pass_rate = EXCLUDED.test_pass_rate,
                            retry_count = EXCLUDED.retry_count,
                            token_usage = EXCLUDED.token_usage,
                            avg_latency = EXCLUDED.avg_latency,
                            steps_completed = EXCLUDED.steps_completed,
                            metadata = EXCLUDED.metadata
                    """, (
                        run_id,
                        datetime.utcnow(),
                        status,
                        build_time,
                        test_pass_rate,
                        retry_count,
                        token_usage,
                        avg_latency,
                        steps_completed,
                        Json(metadata) if metadata else None
                    ))
                    conn.commit()
                    logger.info(f"✅ Analytics tracked for run: {run_id}")
                    return True
        except Exception as e:
            logger.error(f"❌ Failed to track analytics: {e}")
            return False
    
    def get_analytics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        status: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get analytics data with optional filters
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            status: Status filter (success/failure)
            limit: Maximum number of records to return
            
        Returns:
            List of analytics records
        """
        if not self.pool:
            return []
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Build query
                    query = "SELECT * FROM run_analytics WHERE 1=1"
                    params = []
                    
                    if start_date:
                        query += " AND timestamp >= %s"
                        params.append(start_date)
                    
                    if end_date:
                        query += " AND timestamp <= %s"
                        params.append(end_date)
                    
                    if status:
                        query += " AND status = %s"
                        params.append(status)
                    
                    query += " ORDER BY timestamp DESC LIMIT %s"
                    params.append(limit)
                    
                    cur.execute(query, params)
                    rows = cur.fetchall()
                    
                    return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Failed to get analytics: {e}")
            return []
    
    def get_aggregate_stats(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get aggregate statistics
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            
        Returns:
            Aggregate statistics
        """
        if not self.pool:
            return {}
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Build query
                    query = """
                        SELECT 
                            COUNT(*) as total_runs,
                            SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful_runs,
                            AVG(build_time) as avg_build_time,
                            AVG(test_pass_rate) as avg_test_pass_rate,
                            SUM(token_usage) as total_tokens,
                            AVG(token_usage) as avg_tokens_per_run,
                            AVG(avg_latency) as avg_latency_overall,
                            AVG(retry_count) as avg_retries
                        FROM run_analytics
                        WHERE 1=1
                    """
                    params = []
                    
                    if start_date:
                        query += " AND timestamp >= %s"
                        params.append(start_date)
                    
                    if end_date:
                        query += " AND timestamp <= %s"
                        params.append(end_date)
                    
                    cur.execute(query, params)
                    row = cur.fetchone()
                    
                    if row:
                        stats = dict(row)
                        # Calculate success rate
                        if stats['total_runs'] and stats['total_runs'] > 0:
                            stats['success_rate'] = (stats['successful_runs'] / stats['total_runs']) * 100
                        else:
                            stats['success_rate'] = 0.0
                        
                        return stats
                    
                    return {}
        except Exception as e:
            logger.error(f"❌ Failed to get aggregate stats: {e}")
            return {}
    
    def prune_old_data(self, days: int = 30) -> int:
        """
        Delete analytics data older than specified days
        
        Args:
            days: Number of days to keep
            
        Returns:
            Number of records deleted
        """
        if not self.pool:
            return 0
        
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        DELETE FROM run_analytics
                        WHERE timestamp < %s
                    """, (cutoff_date,))
                    deleted_count = cur.rowcount
                    conn.commit()
                    
                    logger.info(f"✅ Pruned {deleted_count} old analytics records")
                    return deleted_count
        except Exception as e:
            logger.error(f"❌ Failed to prune old data: {e}")
            return 0


# Global instance
analytics_tracker = AnalyticsTracker()
