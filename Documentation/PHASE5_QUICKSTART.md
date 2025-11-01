# Phase 5: Quick Start Guide

## 🚀 Getting Started with Deployment and Reports

### Prerequisites

- FVS-Agent Phases 1-4 installed and running
- Docker and Docker Compose installed
- PostgreSQL knowledge (basic)

---

## Setup (5 minutes)

### 1. Start PostgreSQL

```bash
cd /home/ubuntu/code_artifacts/ai_agent_framework
docker-compose up -d postgres
```

### 2. Verify Database

```bash
# Check PostgreSQL is healthy
docker-compose ps postgres

# Expected output: Status "Up" and "healthy"
```

### 3. Start All Services

```bash
docker-compose up -d
# OR for development:
./dev.sh
```

### 4. Verify Phase 5

Open browser: `http://localhost:3000`

You should see 4 tabs in the right pane:
- 📋 Logs
- ✅ Approvals
- 🚀 Deploy
- 📊 Reports

---

## Usage

### Deploying an Application

#### From UI:

1. Complete an agent run (create an application)
2. Click "🚀 Deploy" tab
3. Click "Deploy to Staging" button
4. Approve the deployment in the "Approval Requested" section
5. Watch deployment progress and health status

#### From Agent:

The agent can request deployment automatically:

```
User: "Create a calculator app and deploy it to staging"

Agent: 
1. Creates the application
2. Runs tests
3. Requests deployment: deploy(action="request_deploy")
4. Waits for approval
5. Monitors health after deployment
```

### Viewing Run Reports

#### From UI:

1. Click "📊 Reports" tab
2. Browse list of runs
3. Click any report to view details
4. Download as JSON or Markdown

#### From API:

```bash
# Get report
curl http://localhost:8000/api/phase5/reports/{run_id}

# Download JSON
curl http://localhost:8000/api/phase5/reports/{run_id}/json

# Download Markdown
curl http://localhost:8000/api/phase5/reports/{run_id}/markdown
```

---

## Common Tasks

### Check Deployment Status

```bash
curl http://localhost:8000/api/phase5/deployment/status/{deployment_id}
```

### View Health Checks

```bash
curl http://localhost:8000/api/phase5/deployment/health/{deployment_id}
```

### Execute Rollback

From UI:
1. Go to Deploy tab
2. Scroll to "Rollback Available" section
3. Click "Execute Rollback" button

From API:
```bash
curl -X POST http://localhost:8000/api/phase5/deployment/rollback \
  -H "Content-Type: application/json" \
  -d '{
    "deployment_id": "deploy-xxx",
    "script_id": "rollback-yyy",
    "reason": "Deployment failed"
  }'
```

### List All Reports

```bash
# All reports
curl http://localhost:8000/api/phase5/reports/list/all

# Filter by status
curl "http://localhost:8000/api/phase5/reports/list/all?status=completed"
```

---

## Configuration

### Environment Variables

Key settings in `.env`:

```env
# Deployment Settings
STAGING_URL=http://localhost:9000
ENABLE_AUTO_ROLLBACK=true
HEALTH_CHECK_INTERVAL=10
HEALTH_CHECK_RETRIES=5

# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_DB=fvs_agent
POSTGRES_PASSWORD=fvs_secure_password_2025
```

---

## Troubleshooting

### PostgreSQL not connecting?

```bash
# Restart PostgreSQL
docker-compose restart postgres

# Check logs
docker-compose logs postgres
```

### Deployments not showing?

```bash
# Check backend logs
docker-compose logs backend | grep Phase

# Restart backend
docker-compose restart backend
```

### UI tabs not appearing?

1. Clear browser cache
2. Hard refresh (Ctrl+Shift+R)
3. Check browser console for errors

---

## API Quick Reference

### Deployment Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/phase5/deployment/request` | Request deployment |
| POST | `/api/phase5/deployment/approve` | Approve deployment |
| GET | `/api/phase5/deployment/status/{id}` | Get status |
| POST | `/api/phase5/deployment/rollback` | Execute rollback |
| GET | `/api/phase5/deployment/health/{id}` | Get health checks |
| GET | `/api/phase5/deployment/list` | List deployments |

### Reports Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/phase5/reports/create` | Create report |
| GET | `/api/phase5/reports/{run_id}` | Get report |
| GET | `/api/phase5/reports/{run_id}/json` | Export JSON |
| GET | `/api/phase5/reports/{run_id}/markdown` | Export Markdown |
| GET | `/api/phase5/reports/list/all` | List all reports |

---

## Next Steps

1. ✅ Deploy your first application
2. ✅ Review generated reports
3. ✅ Test rollback functionality
4. ✅ Monitor health checks
5. ✅ Export reports for documentation

## Support

- 📚 Full documentation: `Documentation/PHASE5_IMPLEMENTATION.md`
- 🐛 Report issues: Create GitHub issue
- 💬 Questions: Check documentation first

---

**Happy Deploying! 🚀**
