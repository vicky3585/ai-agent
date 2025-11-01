-- Migration: Phase 5 - Deployment and Run Reports
-- Description: Creates tables for run reports, deployment history, and rollback scripts
-- Date: 2025-11-01
-- Phase: 5

-- Create run_reports table for storing structured run reports
CREATE TABLE IF NOT EXISTS run_reports (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(100) UNIQUE NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Run information
    prompt TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,  -- completed, failed, cancelled
    duration_seconds INTEGER,
    
    -- Decisions and actions
    decisions JSONB DEFAULT '[]',  -- Array of decision objects
    files_changed JSONB DEFAULT '[]',  -- Array of file change objects with diffs
    
    -- Test results
    test_results JSONB DEFAULT '{}',  -- {pass: int, fail: int, details: [...]}
    
    -- Preview and deployment
    preview_url VARCHAR(500),
    deploy_status VARCHAR(50) DEFAULT 'pending',  -- pending, approved, deployed, failed
    
    -- Rollback information
    rollback_script_path VARCHAR(500),
    rollback_available BOOLEAN DEFAULT false,
    
    -- Agent logs
    agent_logs TEXT,
    retry_attempts INTEGER DEFAULT 0,
    error_messages TEXT,
    
    -- Final outcome
    outcome_summary TEXT,
    success BOOLEAN,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create deployments table for tracking deployment history
CREATE TABLE IF NOT EXISTS deployments (
    id SERIAL PRIMARY KEY,
    deployment_id VARCHAR(100) UNIQUE NOT NULL,
    run_id VARCHAR(100) NOT NULL,
    run_report_id INTEGER REFERENCES run_reports(id) ON DELETE CASCADE,
    
    -- Deployment information
    environment VARCHAR(50) NOT NULL,  -- staging, production
    status VARCHAR(50) NOT NULL,  -- pending_approval, approved, deploying, deployed, failed, rolled_back
    
    -- Approval information
    approval_requested_at TIMESTAMP WITH TIME ZONE,
    approval_granted_at TIMESTAMP WITH TIME ZONE,
    approved_by VARCHAR(200),
    approval_notes TEXT,
    
    -- Deployment execution
    deployment_started_at TIMESTAMP WITH TIME ZONE,
    deployment_completed_at TIMESTAMP WITH TIME ZONE,
    deployment_duration_seconds INTEGER,
    
    -- Health check
    health_check_status VARCHAR(50),  -- healthy, unhealthy, checking, unknown
    health_check_url VARCHAR(500),
    health_check_last_check TIMESTAMP WITH TIME ZONE,
    health_check_failures INTEGER DEFAULT 0,
    
    -- Rollback information
    rollback_available BOOLEAN DEFAULT false,
    rollback_script_id INTEGER,
    rolled_back_at TIMESTAMP WITH TIME ZONE,
    rollback_reason TEXT,
    
    -- Deployment details
    deployment_logs TEXT,
    deployment_url VARCHAR(500),
    commit_hash VARCHAR(100),
    branch_name VARCHAR(200),
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create rollback_scripts table for storing generated rollback scripts
CREATE TABLE IF NOT EXISTS rollback_scripts (
    id SERIAL PRIMARY KEY,
    script_id VARCHAR(100) UNIQUE NOT NULL,
    deployment_id VARCHAR(100) NOT NULL,
    run_id VARCHAR(100) NOT NULL,
    
    -- Script information
    script_type VARCHAR(50) NOT NULL,  -- git_revert, file_restore, database_rollback
    script_content TEXT NOT NULL,
    script_path VARCHAR(500),
    
    -- Execution information
    executed BOOLEAN DEFAULT false,
    executed_at TIMESTAMP WITH TIME ZONE,
    execution_status VARCHAR(50),  -- success, failed, pending
    execution_output TEXT,
    
    -- Backup information
    backup_created BOOLEAN DEFAULT false,
    backup_path VARCHAR(500),
    files_backed_up JSONB DEFAULT '[]',
    
    -- Validation
    validated BOOLEAN DEFAULT false,
    validation_notes TEXT,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create deployment_approvals table for tracking approval workflow
CREATE TABLE IF NOT EXISTS deployment_approvals (
    id SERIAL PRIMARY KEY,
    approval_id VARCHAR(100) UNIQUE NOT NULL,
    deployment_id VARCHAR(100) NOT NULL,
    run_id VARCHAR(100) NOT NULL,
    
    -- Approval request
    requested_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    request_type VARCHAR(50) NOT NULL,  -- deployment, rollback
    risk_level VARCHAR(50) NOT NULL,  -- low, medium, high
    
    -- Request details
    reason TEXT,
    changes_summary TEXT,
    test_results JSONB,
    affected_resources JSONB DEFAULT '[]',
    
    -- Approval response
    status VARCHAR(50) NOT NULL DEFAULT 'pending',  -- pending, approved, rejected, expired
    responded_at TIMESTAMP WITH TIME ZONE,
    responded_by VARCHAR(200),
    response_notes TEXT,
    
    -- Timeout
    expires_at TIMESTAMP WITH TIME ZONE,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create deployment_health_checks table for monitoring deployment health
CREATE TABLE IF NOT EXISTS deployment_health_checks (
    id SERIAL PRIMARY KEY,
    check_id VARCHAR(100) UNIQUE NOT NULL,
    deployment_id VARCHAR(100) NOT NULL,
    
    -- Check information
    check_timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    check_type VARCHAR(50) NOT NULL,  -- http, tcp, custom
    endpoint VARCHAR(500),
    
    -- Check results
    status VARCHAR(50) NOT NULL,  -- healthy, unhealthy, timeout, error
    response_time_ms INTEGER,
    status_code INTEGER,
    response_body TEXT,
    error_message TEXT,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for efficient querying
CREATE INDEX idx_run_reports_run_id ON run_reports(run_id);
CREATE INDEX idx_run_reports_timestamp ON run_reports(timestamp DESC);
CREATE INDEX idx_run_reports_status ON run_reports(status);
CREATE INDEX idx_run_reports_deploy_status ON run_reports(deploy_status);
CREATE INDEX idx_run_reports_metadata ON run_reports USING gin(metadata);

CREATE INDEX idx_deployments_deployment_id ON deployments(deployment_id);
CREATE INDEX idx_deployments_run_id ON deployments(run_id);
CREATE INDEX idx_deployments_environment ON deployments(environment);
CREATE INDEX idx_deployments_status ON deployments(status);
CREATE INDEX idx_deployments_created_at ON deployments(created_at DESC);
CREATE INDEX idx_deployments_metadata ON deployments USING gin(metadata);

CREATE INDEX idx_rollback_scripts_script_id ON rollback_scripts(script_id);
CREATE INDEX idx_rollback_scripts_deployment_id ON rollback_scripts(deployment_id);
CREATE INDEX idx_rollback_scripts_run_id ON rollback_scripts(run_id);
CREATE INDEX idx_rollback_scripts_executed ON rollback_scripts(executed);

CREATE INDEX idx_deployment_approvals_approval_id ON deployment_approvals(approval_id);
CREATE INDEX idx_deployment_approvals_deployment_id ON deployment_approvals(deployment_id);
CREATE INDEX idx_deployment_approvals_run_id ON deployment_approvals(run_id);
CREATE INDEX idx_deployment_approvals_status ON deployment_approvals(status);
CREATE INDEX idx_deployment_approvals_expires_at ON deployment_approvals(expires_at);

CREATE INDEX idx_deployment_health_checks_deployment_id ON deployment_health_checks(deployment_id);
CREATE INDEX idx_deployment_health_checks_timestamp ON deployment_health_checks(check_timestamp DESC);
CREATE INDEX idx_deployment_health_checks_status ON deployment_health_checks(status);

-- Create triggers to auto-update updated_at
CREATE TRIGGER update_run_reports_updated_at BEFORE UPDATE ON run_reports
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_deployments_updated_at BEFORE UPDATE ON deployments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_rollback_scripts_updated_at BEFORE UPDATE ON rollback_scripts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_deployment_approvals_updated_at BEFORE UPDATE ON deployment_approvals
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE run_reports IS 'Structured run reports with decisions, tests, and deployment status';
COMMENT ON TABLE deployments IS 'Deployment history and status tracking';
COMMENT ON TABLE rollback_scripts IS 'Auto-generated rollback scripts for failed deployments';
COMMENT ON TABLE deployment_approvals IS 'Approval workflow for deployments';
COMMENT ON TABLE deployment_health_checks IS 'Health check monitoring for deployed applications';

COMMENT ON COLUMN run_reports.decisions IS 'Array of decision objects made during the run';
COMMENT ON COLUMN run_reports.files_changed IS 'Array of file change objects with diffs';
COMMENT ON COLUMN run_reports.test_results IS 'Test execution results with pass/fail counts';
COMMENT ON COLUMN deployments.health_check_status IS 'Current health status of the deployment';
COMMENT ON COLUMN rollback_scripts.script_content IS 'The actual rollback script content';
COMMENT ON COLUMN deployment_approvals.risk_level IS 'Risk level for approval decision';
