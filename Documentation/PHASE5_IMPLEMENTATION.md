# Phase 5: Deployment and Run Reports - Implementation Guide

**Date:** November 1, 2025  
**Status:** ✅ Completed  
**Version:** 1.0

---

## Table of Contents

1. [Overview](#overview)
2. [Features Implemented](#features-implemented)
3. [Architecture](#architecture)
4. [Database Schema](#database-schema)
5. [API Endpoints](#api-endpoints)
6. [Frontend Components](#frontend-components)
7. [Agent Tools](#agent-tools)
8. [Setup and Configuration](#setup-and-configuration)
9. [Usage Examples](#usage-examples)
10. [Testing](#testing)
11. [Deployment Guide](#deployment-guide)

---

## Overview

Phase 5 adds comprehensive deployment capabilities and structured run reporting to FVS-Agent. This phase enables:

- **Automated Deployment**: Deploy to staging with human approval workflow
- **Health Monitoring**: Continuous health checks for deployed applications
- **Rollback Capability**: Auto-generated rollback scripts for failed deployments
- **Structured Reporting**: JSON and Markdown run reports with full execution details

### Key Benefits

- ✅ Safe deployments with approval gates
- 📊 Detailed run reports for auditing and debugging
- 🔄 Quick rollback in case of failures
- 💓 Real-time health monitoring
- 📝 Exportable reports (JSON/Markdown)

---

## Features Implemented

### 1. Deployment System

#### Staging Deployment with Approval
- Request deployment to staging environment
- Human approval required before deployment
- Risk level assessment (low/medium/high)
- Integration with Phase 2 approval system

#### Health Check Monitoring
- HTTP health checks at configurable intervals (default: 10 seconds)
- Health status tracking (healthy/unhealthy/checking)
- Health percentage calculation over time
- Auto-rollback on consecutive failures

#### Rollback Capability
- Auto-generated rollback scripts
- File backup before deployment
- One-click rollback execution
- Rollback reason tracking

### 2. Run Report Generation

#### Comprehensive Reports Include:
- Run ID and timestamp
- Task description and outcome
- Decisions made by the agent
- Files changed with diffs
- Test results (pass/fail with details)
- Preview URL
- Deployment status
- Rollback script information
- Agent logs and retry attempts

#### Export Formats:
- **JSON**: Machine-readable format for integrations
- **Markdown**: Human-readable format for documentation

### 3. UI Components

#### Deployment Panel
- Deploy to Staging button
- Pending approvals display
- Deployment status tracking
- Health check visualization
- Rollback button
- Deployment history

#### Run Reports Panel
- List of all runs with filtering
- Detailed report viewer
- Download options (JSON/Markdown)
- Status-based filtering
- Summary statistics

#### Updated IDE Layout
- Tabbed interface in right pane
- 4 tabs: Logs, Approvals, Deploy, Reports
- Seamless integration with existing UI

---

## Architecture

### Backend Structure

```
backend/
├── app/
│   ├── deployment/
│   │   ├── __init__.py
│   │   └── deployment_manager.py       # Core deployment logic
│   ├── models/
│   │   └── phase5_report.py            # Report data models
│   ├── db/
│   │   └── phase5_db.py                # PostgreSQL operations
│   ├── api/
│   │   ├── phase5_deployment.py        # Deployment endpoints
│   │   └── phase5_reports.py           # Report endpoints
│   ├── tools/
│   │   └── deployment_tool.py          # Agent deployment tool
│   └── migrations/
│       └── 003_phase5_deployment_reports.sql
```

### Frontend Structure

```
frontend/src/
├── components/
│   ├── DeploymentPanel.jsx             # Deployment UI
│   ├── DeploymentPanel.css
│   ├── RunReportsPanel.jsx             # Reports UI
│   ├── RunReportsPanel.css
│   └── IDELayout.jsx                   # Updated with tabs
```

### Database Tables

- `run_reports` - Structured run reports
- `deployments` - Deployment history
- `rollback_scripts` - Generated rollback scripts
- `deployment_approvals` - Approval workflow
- `deployment_health_checks` - Health check logs

---

## Database Schema

### run_reports

```sql
CREATE TABLE run_reports (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(100) UNIQUE NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE,
    prompt TEXT NOT NULL,
    status VARCHAR(50),
    duration_seconds INTEGER,
    decisions JSONB,
    files_changed JSONB,
    test_results JSONB,
    preview_url VARCHAR(500),
    deploy_status VARCHAR(50),
    rollback_script_path VARCHAR(500),
    rollback_available BOOLEAN,
    agent_logs TEXT,
    retry_attempts INTEGER,
    error_messages TEXT,
    outcome_summary TEXT,
    success BOOLEAN,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
);
```

### deployments

```sql
CREATE TABLE deployments (
    id SERIAL PRIMARY KEY,
    deployment_id VARCHAR(100) UNIQUE NOT NULL,
    run_id VARCHAR(100) NOT NULL,
    environment VARCHAR(50),
    status VARCHAR(50),
    approval_requested_at TIMESTAMP WITH TIME ZONE,
    approval_granted_at TIMESTAMP WITH TIME ZONE,
    approved_by VARCHAR(200),
    deployment_started_at TIMESTAMP WITH TIME ZONE,
    deployment_completed_at TIMESTAMP WITH TIME ZONE,
    health_check_status VARCHAR(50),
    health_check_url VARCHAR(500),
    rollback_available BOOLEAN,
    deployment_url VARCHAR(500),
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
);
```

### rollback_scripts

```sql
CREATE TABLE rollback_scripts (
    id SERIAL PRIMARY KEY,
    script_id VARCHAR(100) UNIQUE NOT NULL,
    deployment_id VARCHAR(100) NOT NULL,
    run_id VARCHAR(100) NOT NULL,
    script_type VARCHAR(50),
    script_content TEXT NOT NULL,
    script_path VARCHAR(500),
    executed BOOLEAN,
    backup_created BOOLEAN,
    backup_path VARCHAR(500),
    files_backed_up JSONB,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE
);
```

### deployment_approvals

```sql
CREATE TABLE deployment_approvals (
    id SERIAL PRIMARY KEY,
    approval_id VARCHAR(100) UNIQUE NOT NULL,
    deployment_id VARCHAR(100) NOT NULL,
    run_id VARCHAR(100) NOT NULL,
    request_type VARCHAR(50),
    risk_level VARCHAR(50),
    reason TEXT,
    changes_summary TEXT,
    status VARCHAR(50),
    responded_at TIMESTAMP WITH TIME ZONE,
    responded_by VARCHAR(200),
    expires_at TIMESTAMP WITH TIME ZONE,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE
);
```

### deployment_health_checks

```sql
CREATE TABLE deployment_health_checks (
    id SERIAL PRIMARY KEY,
    check_id VARCHAR(100) UNIQUE NOT NULL,
    deployment_id VARCHAR(100) NOT NULL,
    check_timestamp TIMESTAMP WITH TIME ZONE,
    check_type VARCHAR(50),
    endpoint VARCHAR(500),
    status VARCHAR(50),
    response_time_ms INTEGER,
    status_code INTEGER,
    response_body TEXT,
    error_message TEXT,
    metadata JSONB
);
```

---

## API Endpoints

### Deployment API (`/api/phase5/deployment`)

#### POST `/request`
Request deployment with approval

**Request:**
```json
{
  "run_id": "run-abc123",
  "workspace_path": "/tmp/agent_workspace/run-abc123",
  "environment": "staging",
  "metadata": {}
}
```

**Response:**
```json
{
  "success": true,
  "deployment_id": "deploy-xyz789",
  "approval_id": "approval-def456",
  "status": "pending_approval",
  "risk_level": "medium",
  "changes_summary": "Changed 5 files, modified configuration"
}
```

#### POST `/approve`
Approve deployment

**Request:**
```json
{
  "approval_id": "approval-def456",
  "approved": true,
  "responded_by": "user@example.com",
  "notes": "Approved after review"
}
```

#### GET `/status/{deployment_id}`
Get deployment status

#### POST `/rollback`
Execute rollback

#### GET `/health/{deployment_id}`
Get health check history

#### GET `/list`
List all deployments

### Reports API (`/api/phase5/reports`)

#### POST `/create`
Create new run report

#### GET `/{run_id}`
Get run report

#### PUT `/{run_id}`
Update run report

#### GET `/{run_id}/json`
Export report as JSON

#### GET `/{run_id}/markdown`
Export report as Markdown

#### GET `/list/all`
List all reports with filtering

#### POST `/{run_id}/decision`
Add decision to report

#### POST `/{run_id}/file-change`
Add file change to report

#### POST `/{run_id}/complete`
Mark report as complete

---

## Frontend Components

### DeploymentPanel

**Props:**
- `runId`: Current run ID
- `workspacePath`: Path to workspace

**Features:**
- Deploy to Staging button
- Pending approvals list with approve/reject
- Current deployment status
- Health check visualization
- Rollback functionality
- Deployment history

### RunReportsPanel

**Props:**
- `runId`: Current run ID (optional)

**Features:**
- Reports list with filtering
- Detailed report viewer
- Download options (JSON/Markdown)
- Status badges
- File changes visualization
- Test results display
- Decision tracking

### Updated IDELayout

**New State:**
- `rightPaneTab`: Active tab selection
- `workspacePath`: Current workspace path

**Tabs:**
1. 📋 Logs - Execution logs
2. ✅ Approvals - Approval requests
3. 🚀 Deploy - Deployment controls
4. 📊 Reports - Run reports

---

## Agent Tools

### DeploymentTool

The agent can use the `deploy` tool for deployment operations:

#### Actions:

1. **request_deploy**
   ```python
   deploy(action="request_deploy", environment="staging")
   ```

2. **check_approval**
   ```python
   deploy(action="check_approval", approval_id="approval-xyz")
   ```

3. **get_status**
   ```python
   deploy(action="get_status", deployment_id="deploy-abc")
   ```

4. **rollback**
   ```python
   deploy(action="rollback", deployment_id="deploy-abc", 
          script_id="rollback-def", reason="Deployment failed")
   ```

5. **health_check**
   ```python
   deploy(action="health_check", deployment_id="deploy-abc")
   ```

---

## Setup and Configuration

### 1. Environment Variables

Add to `.env`:

```env
# PostgreSQL Configuration
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=fvs_agent
POSTGRES_USER=postgres
POSTGRES_PASSWORD=fvs_secure_password_2025
POSTGRES_POOL_SIZE=5

# Memory Settings (Phase 3)
ENABLE_LONG_TERM_MEMORY=true
ENABLE_RAG=true

# Deployment Settings (Phase 5)
STAGING_URL=http://localhost:9000
ENABLE_AUTO_ROLLBACK=true
DEPLOYMENT_TIMEOUT=300
HEALTH_CHECK_INTERVAL=10
HEALTH_CHECK_RETRIES=5
```

### 2. Database Setup

#### Start PostgreSQL:
```bash
docker-compose up -d postgres
```

#### Wait for healthy status:
```bash
docker-compose ps postgres
```

#### Run migrations:
The migrations will run automatically when PostgreSQL starts. The migration file is mounted at `/docker-entrypoint-initdb.d/` in the container.

### 3. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 4. Start Services

```bash
docker-compose up -d
```

Or for development:

```bash
./dev.sh
```

---

## Usage Examples

### Example 1: Deploy Application with Approval

#### Agent Workflow:
```
1. Agent: "I'll request deployment to staging"
   Tool: deploy(action="request_deploy")
   
2. Agent: "Deployment requested. Waiting for approval..."
   (User sees approval request in UI)
   
3. User: Clicks "Approve" button in UI
   
4. Agent: "Deployment approved! Starting deployment..."
   (Deployment manager executes deployment)
   
5. Agent: "Deployment successful! Health checks passing."
   URL: http://localhost:9000
```

### Example 2: Monitor Health and Rollback

#### Checking Health:
```python
# Agent checks health
deploy(action="health_check", deployment_id="deploy-abc123")

# Response:
{
  "status": "healthy",
  "health_percentage": 100,
  "latest_check": {
    "status": "healthy",
    "response_time_ms": 45
  }
}
```

#### Execute Rollback:
```python
# If health fails
deploy(
  action="rollback",
  deployment_id="deploy-abc123",
  script_id="rollback-xyz789",
  reason="Health check failures"
)
```

### Example 3: Generate and Download Report

#### Create Report:
```python
# In agent orchestrator
from app.models.phase5_report import phase5_report_manager

report = phase5_report_manager.create_report(
    run_id="run-abc123",
    prompt="Create a REST API"
)

# Add decisions
report.add_decision(
    decision_type="tool_choice",
    reasoning="Need to create file structure first",
    action_taken="Using fs_ops to create directories"
)

# Add file changes
report.add_file_change(
    path="src/app.py",
    operation="created",
    new_content="...",
    diff="..."
)

# Complete report
report.complete(
    status="completed",
    outcome_summary="Successfully created REST API with 5 endpoints"
)

# Save to database
from app.db.phase5_db import phase5_db
phase5_db.save_run_report(report)
```

#### Download from UI:
1. Navigate to Reports tab
2. Select report from list
3. Click "📥 JSON" or "📥 Markdown"
4. Report downloads automatically

---

## Testing

### Manual Testing

#### 1. Test Deployment Request:
```bash
curl -X POST http://localhost:8000/api/phase5/deployment/request \
  -H "Content-Type: application/json" \
  -d '{
    "run_id": "test-run-1",
    "workspace_path": "/tmp/test-workspace",
    "environment": "staging"
  }'
```

#### 2. Test Report Creation:
```bash
curl -X POST http://localhost:8000/api/phase5/reports/create \
  -H "Content-Type: application/json" \
  -d '{
    "run_id": "test-run-1",
    "prompt": "Test task"
  }'
```

#### 3. Test Report Retrieval:
```bash
curl http://localhost:8000/api/phase5/reports/test-run-1
```

### Integration Testing

Create a test file `test_phase5.py`:

```python
import asyncio
from app.deployment.deployment_manager import deployment_manager
from app.models.phase5_report import phase5_report_manager
from pathlib import Path

async def test_deployment():
    """Test deployment workflow"""
    
    # Request deployment
    result = await deployment_manager.request_deployment(
        run_id="test-123",
        workspace_path=Path("/tmp/test-workspace"),
        environment="staging"
    )
    
    assert result['success'] == True
    assert 'deployment_id' in result
    assert 'approval_id' in result
    
    print("✅ Deployment request test passed")

def test_report_generation():
    """Test report generation"""
    
    # Create report
    report = phase5_report_manager.create_report(
        run_id="test-456",
        prompt="Test prompt"
    )
    
    # Add data
    report.add_decision(
        decision_type="test",
        reasoning="Testing",
        action_taken="Create report"
    )
    
    # Generate exports
    json_data = report.to_json()
    markdown = report.to_markdown()
    
    assert len(json_data) > 0
    assert len(markdown) > 0
    assert "# Run Report" in markdown
    
    print("✅ Report generation test passed")

if __name__ == "__main__":
    asyncio.run(test_deployment())
    test_report_generation()
```

Run tests:
```bash
cd backend
python test_phase5.py
```

---

## Deployment Guide

### Production Deployment

#### 1. Update Environment Variables:
```env
POSTGRES_HOST=production-db-host
POSTGRES_PASSWORD=<strong-password>
STAGING_URL=https://staging.yourdomain.com
ENABLE_AUTO_ROLLBACK=false  # Manual approval in prod
```

#### 2. Database Security:
- Use strong passwords
- Enable SSL connections
- Set up database backups
- Configure connection pooling

#### 3. Deployment Process:
```bash
# 1. Build containers
docker-compose build

# 2. Start PostgreSQL first
docker-compose up -d postgres

# 3. Wait for health check
docker-compose ps

# 4. Start all services
docker-compose up -d

# 5. Verify services
docker-compose ps
docker-compose logs backend | grep Phase
```

#### 4. Health Monitoring:
- Set up external monitoring (Datadog, New Relic, etc.)
- Configure alerts for failed deployments
- Monitor database performance
- Track health check trends

### Backup and Recovery

#### Database Backup:
```bash
# Manual backup
docker exec fvs_postgres pg_dump -U postgres fvs_agent > backup.sql

# Restore
docker exec -i fvs_postgres psql -U postgres fvs_agent < backup.sql
```

#### Rollback Scripts Backup:
```bash
# Backup rollback scripts directory
tar -czf rollback-scripts-backup.tar.gz /tmp/fvs_rollback/

# Restore
tar -xzf rollback-scripts-backup.tar.gz -C /
```

---

## Troubleshooting

### Common Issues

#### 1. PostgreSQL Connection Failed

**Symptom:**
```
Failed to initialize Phase 5 database pool: connection refused
```

**Solution:**
```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# Check logs
docker-compose logs postgres

# Restart PostgreSQL
docker-compose restart postgres
```

#### 2. Migrations Not Applied

**Symptom:**
```
relation "run_reports" does not exist
```

**Solution:**
```bash
# Copy migration file to container
docker cp backend/migrations/003_phase5_deployment_reports.sql fvs_postgres:/tmp/

# Execute manually
docker exec fvs_postgres psql -U postgres -d fvs_agent -f /tmp/003_phase5_deployment_reports.sql
```

#### 3. Health Checks Failing

**Symptom:**
Health status shows "unhealthy" repeatedly

**Solution:**
- Check if application is actually running
- Verify health endpoint exists
- Check logs for errors
- Increase timeout settings

#### 4. Rollback Script Not Found

**Symptom:**
```
Rollback script not found: rollback-xyz123
```

**Solution:**
- Check `/tmp/fvs_rollback/` directory
- Verify script was created during deployment
- Check database for script record

---

## Performance Considerations

### Database Optimization

1. **Indexes**: All critical queries are indexed
2. **Connection Pooling**: Max 5 connections by default
3. **Query Optimization**: Use JSONB efficiently
4. **Regular Cleanup**: Archive old reports

### Health Check Optimization

1. **Interval**: Default 10 seconds (configurable)
2. **Timeout**: 5 seconds per check
3. **Failure Threshold**: 5 consecutive failures
4. **Auto-Rollback**: Configurable via environment

### Report Storage

1. **In-Memory Cache**: Recent reports in memory
2. **Database Storage**: Persistent storage in PostgreSQL
3. **File Export**: On-demand generation
4. **Cleanup**: Implement retention policy

---

## Security Considerations

### Deployment Security

1. **Approval Gates**: Human approval required
2. **Risk Assessment**: Automatic risk level calculation
3. **Audit Trail**: All actions logged
4. **Rollback Safety**: Backup before deployment

### Database Security

1. **Strong Passwords**: Use environment variables
2. **Network Isolation**: Docker network
3. **SSL Connections**: Enable in production
4. **Access Control**: Role-based access

### API Security

1. **Authentication**: Add JWT/OAuth (future)
2. **Rate Limiting**: Implement rate limits
3. **Input Validation**: Pydantic models
4. **Error Handling**: No sensitive data in errors

---

## Future Enhancements

### Phase 5.1 Ideas

1. **Multi-Environment Support**
   - Production deployments
   - Development environments
   - Custom environments

2. **Advanced Rollback**
   - Database rollbacks
   - Multi-service rollbacks
   - Partial rollbacks

3. **Enhanced Monitoring**
   - Custom health checks
   - Performance metrics
   - Cost tracking

4. **Report Analytics**
   - Success rate trends
   - Performance insights
   - Failure pattern detection

5. **Notification System**
   - Email notifications
   - Slack integration
   - Webhook support

---

## Conclusion

Phase 5 successfully adds production-ready deployment and reporting capabilities to FVS-Agent. The system now supports:

✅ Safe staging deployments with approvals  
✅ Continuous health monitoring  
✅ Quick rollback capabilities  
✅ Comprehensive run reporting  
✅ Export capabilities (JSON/Markdown)  
✅ Full UI integration

The implementation is scalable, secure, and ready for production use.

---

**Documentation Version:** 1.0  
**Last Updated:** November 1, 2025  
**Author:** FVS-Agent Development Team
