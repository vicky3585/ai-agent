# Phase 2: Git Integration & Approval Workflow System

## Overview

Phase 2 adds powerful Git integration and an approval workflow system to FVS-Agent, enabling version control, collaboration, and safety gates for critical operations.

## New Features

### 1. Git Operations Tool (`git_ops`)

A comprehensive Git tool that enables the agent to perform version control operations programmatically.

#### Available Operations

##### **init** - Initialize Repository
```python
git_ops(operation="init")
```
- Initializes a new Git repository in the workspace
- Sets default branch to `main`

##### **clone** - Clone Repository
```python
git_ops(
    operation="clone",
    repo_url="https://github.com/user/repo.git",
    target_dir="./my-project"
)
```
- Clones a remote repository
- Supports HTTPS and SSH URLs

##### **create_branch** - Create New Branch
```python
git_ops(
    operation="create_branch",
    branch_name="feature/new-feature",
    base_branch="main"  # optional, defaults to main
)
```
- Creates a new branch from base branch
- Automatically switches to the new branch
- Pulls latest changes from base branch

##### **switch_branch** - Switch Branch
```python
git_ops(
    operation="switch_branch",
    branch_name="develop"
)
```
- Switches to an existing branch

##### **commit** - Commit Changes
```python
git_ops(
    operation="commit",
    message="Add new feature",
    files=["."]  # or specific files: ["app.js", "test.js"]
)
```
- Stages and commits changes
- Supports committing all files or specific files

##### **push** - Push to Remote
```python
git_ops(
    operation="push",
    branch_name="feature/new-feature",  # optional
    remote="origin"  # optional, defaults to origin
)
```
- Pushes commits to remote repository
- Automatically sets upstream if needed

##### **create_pr** - Create Pull Request
```python
git_ops(
    operation="create_pr",
    pr_title="Add new feature",
    pr_body="This PR adds...",
    base_branch="main"  # optional, defaults to main
)
```
- Creates a pull request using GitHub CLI (if available)
- Falls back to manual instructions if GitHub CLI not found
- Returns PR URL on success

##### **status** - Check Git Status
```python
git_ops(operation="status")
```
- Shows current Git status
- Lists modified, staged, and untracked files

##### **diff** - Show Changes
```python
git_ops(operation="diff")
```
- Shows unstaged and staged changes
- Useful for reviewing changes before commit

#### Example Workflow

```python
# 1. Initialize or check status
git_ops(operation="status")

# 2. Create feature branch
git_ops(
    operation="create_branch",
    branch_name="feature/health-endpoint"
)

# 3. Make changes to code...
# (using fs_ops, shell_exec, etc.)

# 4. Review changes
git_ops(operation="diff")

# 5. Commit changes
git_ops(
    operation="commit",
    message="Add health endpoint for monitoring",
    files=["."]
)

# 6. Push to remote
git_ops(
    operation="push",
    branch_name="feature/health-endpoint"
)

# 7. Create pull request
git_ops(
    operation="create_pr",
    pr_title="Add Health Endpoint",
    pr_body="Implements a /health endpoint for service monitoring"
)
```

---

### 2. Approval Gate System (`approval_gate`)

A safety mechanism that pauses agent execution and requires human approval for critical operations.

#### When to Use

Request approval before:
- Pushing to `main` or `master` branch
- Deploying to production
- Running database migrations
- Deleting important resources
- Making changes to production systems

#### How It Works

1. **Agent requests approval** - Execution pauses
2. **Request appears in UI** - User sees approval panel
3. **User approves/rejects** - Decision sent to backend
4. **Agent continues/stops** - Based on user decision

#### Usage

```python
approval_gate(
    operation="push_to_main",
    description="Push changes to main branch",
    details={
        "branch": "main",
        "files": ["app.js", "routes/health.js", "tests/health.test.js"],
        "risk_level": "high"  # low, medium, or high
    },
    timeout=300  # seconds, optional
)
```

#### Parameters

- **operation** (required): Operation identifier
  - `push_to_main`, `push_to_master`, `deploy`, `db_migration`, etc.
  
- **description** (required): Human-readable description
  - Clear explanation of what will happen
  
- **details** (optional): Additional context
  - `branch`: Branch name
  - `files`: List of affected files
  - `commands`: Commands to be executed
  - `target`: Deployment target
  - `risk_level`: "low", "medium", or "high"
  
- **timeout** (optional): Timeout in seconds (default: 300)
  - Request expires if not responded to in time

#### Return Value

- Returns `True` if approved
- Returns `False` if rejected or timed out
- Throws error if approval fails

#### Best Practices

```python
# Good: Clear description and risk level
approval_gate(
    operation="deploy",
    description="Deploy version 2.1.0 to production",
    details={
        "target": "production",
        "version": "2.1.0",
        "risk_level": "high"
    }
)

# Good: Include commands for transparency
approval_gate(
    operation="db_migration",
    description="Run database migration to add user_preferences table",
    details={
        "commands": ["npm run migrate:up", "npm run migrate:verify"],
        "risk_level": "high"
    }
)

# Good: List affected files
approval_gate(
    operation="push_to_main",
    description="Merge feature branch into main",
    details={
        "branch": "main",
        "files": ["src/app.js", "src/routes/api.js"],
        "risk_level": "medium"
    }
)
```

---

### 3. Approvals Panel UI

A dedicated UI panel that displays pending approval requests and allows users to approve or reject them.

#### Features

- **Real-time updates**: Polls for new approvals every 2 seconds
- **Rich context**: Shows operation type, description, and details
- **Risk indicators**: Color-coded by risk level (green/yellow/red)
- **Quick actions**: One-click approve/reject buttons
- **Visual feedback**: Icons and animations for better UX

#### Location

The approvals panel appears in the **right pane** of the IDE, above the logs section.

#### States

1. **Empty State**: Shows "No pending approvals" when none exist
2. **Pending State**: Lists all approval requests waiting for response
3. **Processing State**: Disables buttons while processing response

#### Risk Levels

- 🔵 **Low Risk** (Blue): Safe operations, minimal impact
- 🟠 **Medium Risk** (Orange): Moderate impact, review recommended
- 🔴 **High Risk** (Red): Critical operations, careful review required

---

## API Endpoints

### List Approvals
```http
GET /api/approvals/
Query Parameters:
  - run_id: Filter by run ID (optional)
  - status: Filter by status (pending, approved, rejected, expired) (optional)

Response:
{
  "approvals": [...],
  "total": 5,
  "pending": 2
}
```

### Get Approval
```http
GET /api/approvals/{approval_id}

Response:
{
  "id": "uuid",
  "operation": "push_to_main",
  "description": "...",
  "status": "pending",
  ...
}
```

### Respond to Approval
```http
POST /api/approvals/{approval_id}/respond
Body:
{
  "approved": true,
  "approved_by": "user"
}

Response:
{
  "id": "uuid",
  "status": "approved",
  "resolved_at": "2024-11-01T12:00:00Z",
  ...
}
```

### Get Pending Approvals for Run
```http
GET /api/approvals/run/{run_id}/pending

Response:
{
  "run_id": "uuid",
  "approvals": [...],
  "count": 2
}
```

### Cleanup Old Approvals
```http
POST /api/approvals/cleanup?max_age_hours=24

Response:
{
  "message": "Cleaned up approvals older than 24 hours"
}
```

---

## Integration with Agent Loop

The orchestrator automatically includes `git_ops` and `approval_gate` tools in the agent's toolkit. The agent can:

1. **Autonomously use Git** for version control
2. **Request approval** when needed
3. **Wait for response** before proceeding
4. **Handle rejections** gracefully

### Example Agent Workflow

```
User: "Fix the bug in app.js and create a PR"

Agent:
1. plan_task(...)
2. git_ops(operation="create_branch", branch_name="fix/bug-123")
3. fs_ops(operation="read", path="app.js")
4. fs_ops(operation="write", path="app.js", content="...")
5. tests_run()
6. git_ops(operation="commit", message="Fix bug #123", files=["."])
7. git_ops(operation="push", branch_name="fix/bug-123")
8. git_ops(operation="create_pr", pr_title="Fix bug #123", ...)
9. "Task completed successfully!"
```

### With Approval Gate

```
User: "Deploy the latest changes to production"

Agent:
1. plan_task(...)
2. approval_gate(
     operation="deploy",
     description="Deploy to production",
     details={"target": "production", "risk_level": "high"}
   )
   [⏸️ PAUSES - Waiting for approval]
   
   [✅ User approves in UI]
   
3. shell_exec(command="npm run deploy:prod")
4. "Deployment completed successfully!"
```

---

## Configuration

### Git Authentication

For private repositories or pushing changes:

1. **SSH Keys**: Recommended for automated operations
   ```bash
   ssh-keygen -t ed25519 -C "your_email@example.com"
   ssh-add ~/.ssh/id_ed25519
   ```

2. **GitHub CLI**: For creating PRs
   ```bash
   gh auth login
   ```

3. **Git Config**: Set identity
   ```bash
   git config --global user.name "FVS Agent"
   git config --global user.email "agent@fvs.local"
   ```

### Approval Timeouts

Default timeout: **300 seconds (5 minutes)**

Customize per operation:
```python
approval_gate(
    operation="deploy",
    description="Deploy to staging",
    timeout=600  # 10 minutes
)
```

---

## Troubleshooting

### Git Operations Fail

**Issue**: `git_ops` returns errors

**Solutions**:
1. Check Git is installed: `git --version`
2. Verify workspace is initialized: `git_ops(operation="status")`
3. Check authentication for remote operations
4. Ensure branch exists before switching

### PR Creation Fails

**Issue**: `create_pr` fails with "GitHub CLI not found"

**Solutions**:
1. Install GitHub CLI: `brew install gh` or `apt install gh`
2. Authenticate: `gh auth login`
3. Or create PR manually using provided instructions

### Approval Timeout

**Issue**: Approval request expires before user responds

**Solutions**:
1. Increase timeout: `timeout=600`
2. Check UI is accessible and displaying approvals
3. Verify polling is working (check browser console)

### Approvals Not Showing in UI

**Issue**: Panel shows "No pending approvals" but agent is waiting

**Solutions**:
1. Check browser console for errors
2. Verify API endpoint is accessible: `GET /api/approvals/`
3. Check correct `run_id` is being used
4. Refresh page to restart polling

---

## Security Considerations

### Approval Gate Best Practices

1. **Always gate critical operations**:
   - Production deployments
   - Main branch pushes
   - Database migrations
   - Resource deletions

2. **Set appropriate risk levels**:
   - High: Production changes, deletions
   - Medium: Main branch operations
   - Low: Development branch operations

3. **Provide clear context**:
   - Describe what will happen
   - List affected files/systems
   - Include relevant commands

4. **Use reasonable timeouts**:
   - Long enough for review
   - Short enough to prevent hanging

### Git Security

1. **Use SSH keys** for authentication
2. **Don't commit secrets** - use `.gitignore`
3. **Review changes** before approval
4. **Use feature branches** - never directly commit to main
5. **Require PRs** for main branch changes

---

## Examples

See `PHASE2_EXAMPLES.md` for detailed workflow examples including:
- Basic Git workflow
- Feature development with approval
- Hotfix workflow
- Multi-file changes
- Database migrations
- Production deployments

---

## Upgrading from Phase 1

Phase 2 is backward compatible with Phase 1. Existing functionality remains unchanged:

- ✅ Plan → Edit → Run → Test cycle still works
- ✅ Existing tools (`fs_ops`, `shell_exec`, `tests_run`) unchanged
- ✅ UI layout and controls remain the same
- ➕ New tools added (`git_ops`, `approval_gate`)
- ➕ New UI panel (Approvals Panel)
- ➕ New API endpoints (`/api/approvals/*`)

No migration needed - just start using the new features!

---

## Architecture Changes

### Backend

**New Files**:
- `backend/app/tools/git_ops_tool.py` - Git operations
- `backend/app/tools/approval_gate_tool.py` - Approval system
- `backend/app/models/approval.py` - Approval models
- `backend/app/api/approvals.py` - Approval API routes

**Modified Files**:
- `backend/app/agent/orchestrator.py` - Added new tools
- `backend/app/tools/tool_registry.py` - Registered git_ops
- `backend/app/main.py` - Added approvals router

### Frontend

**New Files**:
- `frontend/src/components/ApprovalsPanel.jsx` - Approvals UI
- `frontend/src/styles/ApprovalsPanel.css` - Approvals styling

**Modified Files**:
- `frontend/src/components/IDELayout.jsx` - Integrated approval panel
- `frontend/src/styles/IDELayout.css` - Added right-pane-container

---

## Performance Notes

- **Polling**: Approvals panel polls every 2 seconds (minimal overhead)
- **Git operations**: Timeout after 60s (clone: 300s)
- **Approval timeout**: Default 300s (configurable)
- **No blocking**: Other agent operations continue during approval wait

---

## Future Enhancements

Potential Phase 3 features:
- GitLab/Bitbucket support
- Multi-user approval workflows
- Approval rules engine
- Webhook integrations
- Audit logging
- Rollback capabilities
- Branch protection rules

---

## Support

For issues or questions:
1. Check troubleshooting section above
2. Review examples in `PHASE2_EXAMPLES.md`
3. Check API documentation
4. Enable debug logging: Set `LOG_LEVEL=DEBUG` in `.env`

---

**Phase 2 Complete!** 🎉

Git integration and approval workflows are now available in FVS-Agent.
