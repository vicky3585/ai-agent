# Phase 2 Examples: Git Integration & Approval Workflows

This document provides practical examples of using the new Git and approval features in FVS-Agent.

---

## Example 1: Basic Feature Development

### Scenario
User wants to add a health check endpoint to an Express.js application.

### Agent Prompt
```
"Add a /health endpoint to the Express app that returns {status: 'ok', timestamp: Date.now()}. Create a test for it and submit a PR."
```

### Agent Execution Flow

1. **Plan the task**
```python
plan_task(
    task_description="Add health endpoint to Express app",
    plan_steps=[
        "Check Git status",
        "Create feature branch",
        "Read existing app.js",
        "Add /health endpoint",
        "Create test file",
        "Run tests",
        "Commit changes",
        "Push to remote",
        "Create pull request"
    ]
)
```

2. **Check Git status**
```python
git_ops(operation="status")
# Output: Shows current branch and status
```

3. **Create feature branch**
```python
git_ops(
    operation="create_branch",
    branch_name="feature/health-endpoint",
    base_branch="main"
)
# Output: ✅ Created and switched to branch: feature/health-endpoint
```

4. **Read existing code**
```python
fs_ops(operation="read", path="app.js")
# Output: Returns current app.js content
```

5. **Add health endpoint**
```python
fs_ops(
    operation="write",
    path="app.js",
    content="""
const express = require('express');
const app = express();

// Health endpoint
app.get('/health', (req, res) => {
  res.json({ status: 'ok', timestamp: Date.now() });
});

// ... existing routes ...

module.exports = app;
"""
)
# Output: ✅ Successfully wrote to app.js
```

6. **Create test**
```python
fs_ops(
    operation="write",
    path="tests/health.test.js",
    content="""
const request = require('supertest');
const app = require('../app');

describe('GET /health', () => {
  it('should return health status', async () => {
    const res = await request(app).get('/health');
    expect(res.statusCode).toBe(200);
    expect(res.body).toHaveProperty('status', 'ok');
    expect(res.body).toHaveProperty('timestamp');
  });
});
"""
)
# Output: ✅ Successfully wrote to tests/health.test.js
```

7. **Run tests**
```python
tests_run()
# Output: Tests passed ✓
```

8. **Commit changes**
```python
git_ops(
    operation="commit",
    message="Add health endpoint for monitoring",
    files=["."]
)
# Output: ✅ Successfully committed changes
```

9. **Push to remote**
```python
git_ops(
    operation="push",
    branch_name="feature/health-endpoint"
)
# Output: ✅ Successfully pushed to origin/feature/health-endpoint
```

10. **Create pull request**
```python
git_ops(
    operation="create_pr",
    pr_title="Add Health Endpoint",
    pr_body="Implements a /health endpoint that returns service status and timestamp for monitoring purposes."
)
# Output: ✅ Successfully created PR: https://github.com/user/repo/pull/42
```

11. **Complete**
```
"Task completed successfully! Created PR #42 with health endpoint implementation."
```

---

## Example 2: Hotfix with Approval Gate

### Scenario
Critical bug in production needs immediate fix and deployment.

### Agent Prompt
```
"Fix the authentication bug in auth.js where tokens expire immediately. Deploy to production after fixing."
```

### Agent Execution Flow

1. **Plan**
```python
plan_task(
    task_description="Fix auth token expiration bug and deploy",
    plan_steps=[
        "Create hotfix branch from main",
        "Fix token expiration issue in auth.js",
        "Run tests",
        "Commit fix",
        "Push to remote",
        "Request approval for deployment",
        "Deploy to production if approved"
    ]
)
```

2. **Create hotfix branch**
```python
git_ops(
    operation="create_branch",
    branch_name="hotfix/token-expiration",
    base_branch="main"
)
```

3. **Fix the bug**
```python
fs_ops(operation="read", path="auth.js")
# ... analyze code ...

fs_ops(
    operation="write",
    path="auth.js",
    content="""
// Fixed: Token expiration set to 1 hour instead of 1 second
const TOKEN_EXPIRY = 60 * 60 * 1000; // 1 hour
"""
)
```

4. **Run tests**
```python
tests_run()
# Output: All tests passed ✓
```

5. **Commit fix**
```python
git_ops(
    operation="commit",
    message="Fix token expiration bug (was 1s, now 1h)",
    files=["auth.js"]
)
```

6. **Push hotfix**
```python
git_ops(
    operation="push",
    branch_name="hotfix/token-expiration"
)
```

7. **Request approval for deployment** ⚠️
```python
approval_gate(
    operation="deploy",
    description="Deploy hotfix for token expiration bug to production",
    details={
        "target": "production",
        "branch": "hotfix/token-expiration",
        "fix": "Token expiration changed from 1s to 1h",
        "risk_level": "high",
        "urgency": "critical"
    },
    timeout=600  # 10 minutes
)
```

**[⏸️ Agent pauses - Approval appears in UI]**

**Approval Panel Shows:**
```
🗄️ Deploy
Description: Deploy hotfix for token expiration bug to production
Details:
  Target: production
  Branch: hotfix/token-expiration
  Fix: Token expiration changed from 1s to 1h
  Risk Level: HIGH
  Urgency: critical

[✓ Approve] [✗ Reject]
```

**[✅ User approves]**

8. **Deploy to production**
```python
shell_exec(command="npm run deploy:production")
# Output: Deployment successful ✓
```

9. **Create PR for main**
```python
git_ops(
    operation="create_pr",
    pr_title="Hotfix: Fix token expiration bug",
    pr_body="Critical fix for authentication tokens expiring after 1 second instead of 1 hour."
)
```

10. **Complete**
```
"Hotfix deployed to production and PR created for review. Token expiration issue resolved."
```

---

## Example 3: Database Migration with Multiple Approvals

### Scenario
Add new user_preferences table and migrate existing data.

### Agent Prompt
```
"Create a database migration to add a user_preferences table with user_id, theme, and language columns. Migrate existing preferences from users table."
```

### Agent Execution Flow

1. **Plan**
```python
plan_task(
    task_description="Add user_preferences table with data migration",
    plan_steps=[
        "Create migration branch",
        "Create migration file for new table",
        "Create data migration script",
        "Test migrations on development database",
        "Request approval for migration",
        "Run migration if approved",
        "Commit and create PR"
    ]
)
```

2. **Create branch**
```python
git_ops(
    operation="create_branch",
    branch_name="feature/user-preferences-table"
)
```

3. **Create migration files**
```python
fs_ops(
    operation="write",
    path="migrations/20241101_add_user_preferences.sql",
    content="""
CREATE TABLE user_preferences (
  id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(id),
  theme VARCHAR(50) DEFAULT 'light',
  language VARCHAR(10) DEFAULT 'en',
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_user_preferences_user_id ON user_preferences(user_id);
"""
)

fs_ops(
    operation="write",
    path="migrations/20241101_migrate_preferences_data.sql",
    content="""
INSERT INTO user_preferences (user_id, theme, language)
SELECT id, theme, language FROM users WHERE theme IS NOT NULL;
"""
)
```

4. **Test on development**
```python
shell_exec(command="npm run migrate:dev up")
# Output: Migration successful on dev database ✓
```

5. **Request approval for migration** ⚠️
```python
approval_gate(
    operation="db_migration",
    description="Add user_preferences table and migrate existing data",
    details={
        "database": "production",
        "commands": [
            "CREATE TABLE user_preferences",
            "INSERT INTO user_preferences FROM users"
        ],
        "affected_rows": "~50,000 users",
        "rollback_available": True,
        "risk_level": "high"
    },
    timeout=600
)
```

**[⏸️ Agent pauses - Approval appears]**

**[✅ User reviews schema and approves]**

6. **Run production migration**
```python
shell_exec(command="npm run migrate:production up")
# Output: Migration completed successfully ✓
```

7. **Verify migration**
```python
shell_exec(command="npm run migrate:verify")
# Output: All tables verified ✓
```

8. **Commit changes**
```python
git_ops(
    operation="commit",
    message="Add user_preferences table with data migration",
    files=[
        "migrations/20241101_add_user_preferences.sql",
        "migrations/20241101_migrate_preferences_data.sql"
    ]
)
```

9. **Push and create PR**
```python
git_ops(operation="push")
git_ops(
    operation="create_pr",
    pr_title="Add user_preferences table",
    pr_body="Adds dedicated table for user preferences with migration from users table."
)
```

---

## Example 4: Multi-File Feature with Tests

### Scenario
Implement user authentication with JWT tokens.

### Agent Prompt
```
"Implement JWT authentication with login, register, and protected routes. Include tests."
```

### Agent Execution Flow

1. **Plan**
```python
plan_task(
    task_description="Implement JWT authentication system",
    plan_steps=[
        "Create feature branch",
        "Install JWT dependencies",
        "Create auth middleware",
        "Create auth routes",
        "Update app.js to use auth",
        "Write comprehensive tests",
        "Run tests",
        "Commit all changes",
        "Push and create PR"
    ]
)
```

2. **Create branch**
```python
git_ops(
    operation="create_branch",
    branch_name="feature/jwt-authentication"
)
```

3. **Install dependencies**
```python
shell_exec(command="npm install jsonwebtoken bcrypt express-jwt")
# Output: Packages installed ✓
```

4. **Create auth middleware**
```python
fs_ops(
    operation="write",
    path="middleware/auth.js",
    content="""
const jwt = require('jsonwebtoken');

const authMiddleware = (req, res, next) => {
  const token = req.header('Authorization')?.replace('Bearer ', '');
  
  if (!token) {
    return res.status(401).json({ error: 'No token provided' });
  }
  
  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;
    next();
  } catch (error) {
    res.status(401).json({ error: 'Invalid token' });
  }
};

module.exports = authMiddleware;
"""
)
```

5. **Create auth routes**
```python
fs_ops(
    operation="write",
    path="routes/auth.js",
    content="""
const express = require('express');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const router = express.Router();

router.post('/register', async (req, res) => {
  // Registration logic
});

router.post('/login', async (req, res) => {
  // Login logic
});

module.exports = router;
"""
)
```

6. **Update app.js**
```python
fs_ops(operation="read", path="app.js")
# ... add auth routes ...
fs_ops(
    operation="write",
    path="app.js",
    content="... updated with auth routes ..."
)
```

7. **Create tests**
```python
fs_ops(
    operation="write",
    path="tests/auth.test.js",
    content="""
describe('Authentication', () => {
  describe('POST /auth/register', () => {
    it('should register a new user', async () => {
      // Test implementation
    });
  });
  
  describe('POST /auth/login', () => {
    it('should login existing user', async () => {
      // Test implementation
    });
  });
  
  describe('Protected routes', () => {
    it('should reject without token', async () => {
      // Test implementation
    });
    
    it('should allow with valid token', async () => {
      // Test implementation
    });
  });
});
"""
)
```

8. **Run tests**
```python
tests_run()
# Output: All 12 tests passed ✓
```

9. **Review changes**
```python
git_ops(operation="diff")
# Output: Shows all changes made
```

10. **Commit all files**
```python
git_ops(
    operation="commit",
    message="Implement JWT authentication with login and register",
    files=[
        "middleware/auth.js",
        "routes/auth.js",
        "app.js",
        "tests/auth.test.js",
        "package.json",
        "package-lock.json"
    ]
)
```

11. **Push and create PR**
```python
git_ops(operation="push")
git_ops(
    operation="create_pr",
    pr_title="Implement JWT Authentication",
    pr_body="""
Implements complete JWT authentication system:
- Registration endpoint with password hashing
- Login endpoint with token generation
- Auth middleware for protected routes
- Comprehensive test coverage

Files changed:
- middleware/auth.js (new)
- routes/auth.js (new)
- app.js (modified)
- tests/auth.test.js (new)
"""
)
```

---

## Example 5: Emergency Rollback

### Scenario
Recent deployment caused issues, need to rollback immediately.

### Agent Prompt
```
"The latest deployment broke the payment system. Rollback to the previous version immediately."
```

### Agent Execution Flow

1. **Plan**
```python
plan_task(
    task_description="Emergency rollback of payment system",
    plan_steps=[
        "Identify previous stable version",
        "Request approval for production rollback",
        "Execute rollback if approved",
        "Verify services are operational",
        "Create incident report"
    ]
)
```

2. **Check current version**
```python
shell_exec(command="git log -1 --oneline")
# Output: Current commit hash and message
```

3. **Identify previous version**
```python
shell_exec(command="git log -5 --oneline")
# Output: Shows recent commits to find stable version
```

4. **Request approval** ⚠️
```python
approval_gate(
    operation="production_rollback",
    description="Rollback production to version before payment system changes",
    details={
        "current_version": "a7b3c2d",
        "rollback_to": "f4e5d6c",
        "reason": "Payment system broken",
        "impact": "All payment functionality",
        "risk_level": "high",
        "urgency": "critical"
    },
    timeout=300
)
```

**[⏸️ Agent pauses]**

**[✅ User approves immediately]**

5. **Execute rollback**
```python
shell_exec(command="npm run deploy:rollback f4e5d6c")
# Output: Rollback deployed ✓
```

6. **Verify services**
```python
shell_exec(command="npm run verify:production")
# Output: All services healthy ✓
```

7. **Create incident report**
```python
fs_ops(
    operation="write",
    path="incidents/2024-11-01-payment-system-rollback.md",
    content="""
# Incident Report: Payment System Rollback

**Date**: 2024-11-01
**Severity**: Critical
**Duration**: 5 minutes

## Issue
Payment system stopped processing transactions after deployment a7b3c2d.

## Action Taken
Rolled back to previous stable version f4e5d6c.

## Status
Resolved - payment system operational.

## Follow-up
Investigate root cause in rolled-back changes.
"""
)
```

---

## Example 6: Using Approval for Conditional Logic

### Scenario
Agent asks for approval to proceed with optional optimization.

### Agent Prompt
```
"Optimize the database queries. If needed, rebuild indexes."
```

### Agent Execution Flow

1. **Analyze queries**
```python
shell_exec(command="npm run analyze:queries")
# Output: Shows slow queries and index suggestions
```

2. **Identify optimizations**
```python
# Agent identifies that rebuilding indexes would help
```

3. **Request approval** ⚠️
```python
result = approval_gate(
    operation="db_optimization",
    description="Rebuild database indexes for better query performance",
    details={
        "operation": "REINDEX",
        "tables": ["users", "orders", "products"],
        "estimated_time": "10-15 minutes",
        "downtime": "None (online operation)",
        "risk_level": "medium"
    }
)
```

4. **Conditional execution**
```python
if result:  # Approved
    shell_exec(command="npm run db:reindex")
    # Output: Indexes rebuilt ✓
    
    shell_exec(command="npm run analyze:queries")
    # Output: Shows improved performance ✓
else:  # Rejected
    # Skip index rebuild, just optimize queries
    fs_ops(
        operation="write",
        path="optimized_queries.sql",
        content="... optimized queries without reindex ..."
    )
```

---

## Best Practices from Examples

### 1. Always Plan First
```python
plan_task(...)  # First thing agent should do
```

### 2. Use Feature Branches
```python
git_ops(operation="create_branch", branch_name="feature/xyz")
# Never commit directly to main
```

### 3. Test Before Committing
```python
tests_run()  # Always run tests
git_ops(operation="commit", ...)  # Then commit
```

### 4. Clear Commit Messages
```python
git_ops(
    operation="commit",
    message="Add health endpoint for monitoring"  # ✅ Clear and descriptive
)
```

### 5. Request Approval for Critical Operations
```python
approval_gate(
    operation="deploy",
    description="Clear description of what will happen",
    details={"risk_level": "high", ...}
)
```

### 6. Include Context in PRs
```python
git_ops(
    operation="create_pr",
    pr_title="Short, descriptive title",
    pr_body="Detailed explanation with context and changes"
)
```

---

## Common Patterns

### Pattern 1: Safe Main Branch Push
```python
# Create feature branch
git_ops(operation="create_branch", branch_name="feature/xyz")

# Make changes...
# Test changes...

# Commit to feature branch
git_ops(operation="commit", ...)
git_ops(operation="push")

# Create PR instead of pushing to main
git_ops(operation="create_pr", ...)
```

### Pattern 2: Deployment with Approval
```python
# Request approval first
approved = approval_gate(
    operation="deploy",
    description="...",
    details={"target": "production", "risk_level": "high"}
)

if approved:
    shell_exec(command="deploy command")
else:
    return "Deployment cancelled by user"
```

### Pattern 3: Multi-Stage Approval
```python
# Stage 1: Approve migration
if not approval_gate(operation="db_migration", ...):
    return "Migration cancelled"

# Run migration
shell_exec(command="migrate")

# Stage 2: Approve deployment
if not approval_gate(operation="deploy", ...):
    return "Deployment cancelled, migration completed"

# Deploy
shell_exec(command="deploy")
```

---

These examples demonstrate the power and flexibility of Phase 2's Git integration and approval workflow system. Use them as templates for your own workflows!
