"""Phase 5: Database persistence for run reports and deployments"""

import os
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import psycopg2
from psycopg2.extras import RealDictCursor, Json
from psycopg2.pool import SimpleConnectionPool
from contextlib import contextmanager

from app.models.phase5_report import Phase5RunReport, DeployStatus


class Phase5Database:
    """Database manager for Phase 5 features"""
    
    def __init__(self):
        """Initialize database connection pool"""
        self.pool: Optional[SimpleConnectionPool] = None
        self._initialize_pool()
    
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
            print("✅ Phase 5 database connection pool initialized")
        except Exception as e:
            print(f"⚠️ Failed to initialize Phase 5 database pool: {e}")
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
    
    def save_run_report(self, report: Phase5RunReport) -> bool:
        """Save or update run report in database"""
        if not self.pool:
            return False
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    # Prepare data
                    decisions_json = [d.model_dump() for d in report.decisions]
                    files_changed_json = [f.model_dump() for f in report.files_changed]
                    test_results_json = report.test_results.model_dump() if report.test_results else {}
                    agent_logs_json = [l.model_dump() for l in report.agent_logs]
                    
                    # Insert or update
                    cur.execute("""
                        INSERT INTO run_reports (
                            run_id, timestamp, prompt, status, duration_seconds,
                            decisions, files_changed, test_results,
                            preview_url, deploy_status, rollback_script_path, rollback_available,
                            agent_logs, retry_attempts, error_messages, outcome_summary, success, metadata
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        ON CONFLICT (run_id) DO UPDATE SET
                            status = EXCLUDED.status,
                            duration_seconds = EXCLUDED.duration_seconds,
                            decisions = EXCLUDED.decisions,
                            files_changed = EXCLUDED.files_changed,
                            test_results = EXCLUDED.test_results,
                            preview_url = EXCLUDED.preview_url,
                            deploy_status = EXCLUDED.deploy_status,
                            rollback_script_path = EXCLUDED.rollback_script_path,
                            rollback_available = EXCLUDED.rollback_available,
                            agent_logs = EXCLUDED.agent_logs,
                            retry_attempts = EXCLUDED.retry_attempts,
                            error_messages = EXCLUDED.error_messages,
                            outcome_summary = EXCLUDED.outcome_summary,
                            success = EXCLUDED.success,
                            metadata = EXCLUDED.metadata,
                            updated_at = CURRENT_TIMESTAMP
                    """, (
                        report.run_id,
                        report.timestamp,
                        report.prompt,
                        report.status,
                        report.duration_seconds,
                        Json(decisions_json),
                        Json(files_changed_json),
                        Json(test_results_json),
                        report.preview_url,
                        report.deploy_status,
                        report.rollback_script_path,
                        report.rollback_available,
                        Json(agent_logs_json),
                        report.retry_attempts,
                        Json(report.error_messages),
                        report.outcome_summary,
                        report.success,
                        Json(report.metadata)
                    ))
                    conn.commit()
                    return True
        except Exception as e:
            print(f"❌ Failed to save run report: {e}")
            return False
    
    def get_run_report(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Get run report from database"""
        if not self.pool:
            return None
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT * FROM run_reports WHERE run_id = %s
                    """, (run_id,))
                    result = cur.fetchone()
                    return dict(result) if result else None
        except Exception as e:
            print(f"❌ Failed to get run report: {e}")
            return None
    
    def list_run_reports(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List run reports with pagination"""
        if not self.pool:
            return []
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT * FROM run_reports 
                        ORDER BY timestamp DESC 
                        LIMIT %s OFFSET %s
                    """, (limit, offset))
                    results = cur.fetchall()
                    return [dict(r) for r in results]
        except Exception as e:
            print(f"❌ Failed to list run reports: {e}")
            return []
    
    def create_deployment(self, deployment_data: Dict[str, Any]) -> Optional[int]:
        """Create deployment record"""
        if not self.pool:
            return None
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO deployments (
                            deployment_id, run_id, environment, status,
                            health_check_url, deployment_url, metadata
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (
                        deployment_data['deployment_id'],
                        deployment_data['run_id'],
                        deployment_data.get('environment', 'staging'),
                        deployment_data.get('status', 'pending_approval'),
                        deployment_data.get('health_check_url'),
                        deployment_data.get('deployment_url'),
                        Json(deployment_data.get('metadata', {}))
                    ))
                    deployment_id = cur.fetchone()[0]
                    conn.commit()
                    return deployment_id
        except Exception as e:
            print(f"❌ Failed to create deployment: {e}")
            return None
    
    def update_deployment_status(self, deployment_id: str, status: str, 
                                 health_status: Optional[str] = None) -> bool:
        """Update deployment status"""
        if not self.pool:
            return False
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    if health_status:
                        cur.execute("""
                            UPDATE deployments 
                            SET status = %s, health_check_status = %s, 
                                health_check_last_check = CURRENT_TIMESTAMP,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE deployment_id = %s
                        """, (status, health_status, deployment_id))
                    else:
                        cur.execute("""
                            UPDATE deployments 
                            SET status = %s, updated_at = CURRENT_TIMESTAMP
                            WHERE deployment_id = %s
                        """, (status, deployment_id))
                    conn.commit()
                    return True
        except Exception as e:
            print(f"❌ Failed to update deployment status: {e}")
            return False
    
    def get_deployment(self, deployment_id: str) -> Optional[Dict[str, Any]]:
        """Get deployment information"""
        if not self.pool:
            return None
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT * FROM deployments WHERE deployment_id = %s
                    """, (deployment_id,))
                    result = cur.fetchone()
                    return dict(result) if result else None
        except Exception as e:
            print(f"❌ Failed to get deployment: {e}")
            return None
    
    def create_rollback_script(self, script_data: Dict[str, Any]) -> Optional[int]:
        """Create rollback script record"""
        if not self.pool:
            return None
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO rollback_scripts (
                            script_id, deployment_id, run_id, script_type,
                            script_content, script_path, backup_created, backup_path,
                            files_backed_up, metadata
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (
                        script_data['script_id'],
                        script_data['deployment_id'],
                        script_data['run_id'],
                        script_data['script_type'],
                        script_data['script_content'],
                        script_data.get('script_path'),
                        script_data.get('backup_created', False),
                        script_data.get('backup_path'),
                        Json(script_data.get('files_backed_up', [])),
                        Json(script_data.get('metadata', {}))
                    ))
                    script_id = cur.fetchone()[0]
                    conn.commit()
                    return script_id
        except Exception as e:
            print(f"❌ Failed to create rollback script: {e}")
            return None
    
    def get_rollback_script(self, script_id: str) -> Optional[Dict[str, Any]]:
        """Get rollback script"""
        if not self.pool:
            return None
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT * FROM rollback_scripts WHERE script_id = %s
                    """, (script_id,))
                    result = cur.fetchone()
                    return dict(result) if result else None
        except Exception as e:
            print(f"❌ Failed to get rollback script: {e}")
            return None
    
    def request_deployment_approval(self, approval_data: Dict[str, Any]) -> Optional[int]:
        """Request deployment approval"""
        if not self.pool:
            return None
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    expires_at = datetime.utcnow() + timedelta(minutes=30)  # 30 min expiry
                    
                    cur.execute("""
                        INSERT INTO deployment_approvals (
                            approval_id, deployment_id, run_id, request_type,
                            risk_level, reason, changes_summary, test_results,
                            affected_resources, expires_at, metadata
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (
                        approval_data['approval_id'],
                        approval_data['deployment_id'],
                        approval_data['run_id'],
                        approval_data.get('request_type', 'deployment'),
                        approval_data.get('risk_level', 'medium'),
                        approval_data.get('reason'),
                        approval_data.get('changes_summary'),
                        Json(approval_data.get('test_results', {})),
                        Json(approval_data.get('affected_resources', [])),
                        expires_at,
                        Json(approval_data.get('metadata', {}))
                    ))
                    approval_id = cur.fetchone()[0]
                    conn.commit()
                    return approval_id
        except Exception as e:
            print(f"❌ Failed to request deployment approval: {e}")
            return None
    
    def respond_to_approval(self, approval_id: str, approved: bool, 
                           responded_by: str, notes: Optional[str] = None) -> bool:
        """Respond to deployment approval request"""
        if not self.pool:
            return False
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    status = "approved" if approved else "rejected"
                    cur.execute("""
                        UPDATE deployment_approvals
                        SET status = %s, responded_at = CURRENT_TIMESTAMP,
                            responded_by = %s, response_notes = %s,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE approval_id = %s
                    """, (status, responded_by, notes, approval_id))
                    conn.commit()
                    return True
        except Exception as e:
            print(f"❌ Failed to respond to approval: {e}")
            return False
    
    def get_pending_approvals(self, run_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get pending approval requests"""
        if not self.pool:
            return []
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    if run_id:
                        cur.execute("""
                            SELECT * FROM deployment_approvals 
                            WHERE run_id = %s AND status = 'pending' 
                            AND expires_at > CURRENT_TIMESTAMP
                            ORDER BY requested_at ASC
                        """, (run_id,))
                    else:
                        cur.execute("""
                            SELECT * FROM deployment_approvals 
                            WHERE status = 'pending' 
                            AND expires_at > CURRENT_TIMESTAMP
                            ORDER BY requested_at ASC
                        """)
                    results = cur.fetchall()
                    return [dict(r) for r in results]
        except Exception as e:
            print(f"❌ Failed to get pending approvals: {e}")
            return []
    
    def record_health_check(self, check_data: Dict[str, Any]) -> bool:
        """Record health check result"""
        if not self.pool:
            return False
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO deployment_health_checks (
                            check_id, deployment_id, check_type, endpoint,
                            status, response_time_ms, status_code, response_body,
                            error_message, metadata
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        check_data['check_id'],
                        check_data['deployment_id'],
                        check_data.get('check_type', 'http'),
                        check_data.get('endpoint'),
                        check_data['status'],
                        check_data.get('response_time_ms'),
                        check_data.get('status_code'),
                        check_data.get('response_body'),
                        check_data.get('error_message'),
                        Json(check_data.get('metadata', {}))
                    ))
                    conn.commit()
                    return True
        except Exception as e:
            print(f"❌ Failed to record health check: {e}")
            return False
    
    def get_recent_health_checks(self, deployment_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent health checks for a deployment"""
        if not self.pool:
            return []
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT * FROM deployment_health_checks 
                        WHERE deployment_id = %s 
                        ORDER BY check_timestamp DESC 
                        LIMIT %s
                    """, (deployment_id, limit))
                    results = cur.fetchall()
                    return [dict(r) for r in results]
        except Exception as e:
            print(f"❌ Failed to get health checks: {e}")
            return []
    
    def close(self):
        """Close database connection pool"""
        if self.pool:
            self.pool.closeall()
            print("✅ Phase 5 database connection pool closed")


# Global Phase 5 database instance
phase5_db = Phase5Database()
