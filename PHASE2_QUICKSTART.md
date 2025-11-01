# Phase 2 Quick Start Guide

Get started with Git integration and approval workflows in 5 minutes!

## Prerequisites

✅ Phase 1 installed and working  
✅ Git installed: `git --version`  
✅ OpenAI API key configured in `.env`

## Quick Setup

### 1. No Additional Dependencies Required! 🎉

Phase 2 is already integrated into the codebase. Just restart the application:

```bash
cd /home/ubuntu/code_artifacts/ai_agent_framework
./start.sh
```

### 2. Optional: Install GitHub CLI (for PR creation)

```bash
# Ubuntu/Debian
sudo apt install gh

# macOS
brew install gh

# Authenticate
gh auth login
```

### 3. Configure Git Identity (if not already done)

```bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

## Your First Git Workflow

### Step 1: Start the Application

```bash
./start.sh
```

Open browser to `http://localhost:3000`

### Step 2: Create a Simple Task

In the prompt pane, enter:

```
"Create a simple hello.js file that exports a function returning 'Hello World', add it to git, and create a PR"
```

Click **Start Run**

### Step 3: Watch the Agent Work

The agent will:
1. ✅ Plan the task
2. ✅ Initialize Git (if needed)
3. ✅ Create a feature branch
4. ✅ Create hello.js file
5. ✅ Commit the changes
6. ✅ Push to remote (if configured)
7. ✅ Create a PR (if GitHub CLI available)

### Step 4: View Logs

Watch the right pane for:
- 📋 Plan steps
- 🔧 Tool calls (git_ops, fs_ops)
- ✅ Success messages
- 📝 Commit details

## Your First Approval Workflow

### Step 1: Create Task Requiring Approval

In the prompt pane, enter:

```
"Create a deployment script deploy.sh and request approval before running it"
```

### Step 2: Agent Creates Approval Request

The agent will:
1. Create deploy.sh
2. Request approval via `approval_gate`
3. ⏸️ **Pause and wait**

### Step 3: See Approval in UI

The **Approvals Panel** appears in the right pane:

```
⚠️ PENDING APPROVALS
┌─────────────────────────────────────┐
│ 🚀 Deploy                           │
│ Run deployment script               │
│                                     │
│ Details:                            │
│   Script: deploy.sh                 │
│   Risk Level: HIGH                  │
│                                     │
│ [✓ Approve]  [✗ Reject]            │
└─────────────────────────────────────┘
```

### Step 4: Approve or Reject

- Click **✓ Approve** to let agent continue
- Click **✗ Reject** to cancel operation

### Step 5: Agent Continues

After approval:
- ✅ Agent proceeds with deployment
- 📝 Logs show approval granted
- 🎯 Task completes

## Test the Git Tools

### Test 1: Initialize Git

```
"Initialize a git repository if not already done and show the status"
```

Expected output:
```
✅ Initialized Git repository
📊 Git status: On branch main, nothing to commit
```

### Test 2: Create Branch

```
"Create a new branch called 'test-feature'"
```

Expected output:
```
✅ Created and switched to branch: test-feature
```

### Test 3: Commit Changes

```
"Create a file README.txt with 'Hello' and commit it"
```

Expected output:
```
✅ File created
✅ Successfully committed changes: Add README.txt
```

### Test 4: Check Diff

```
"Show me the git diff"
```

Expected output:
```
📋 Shows changes between commits
```

## Test the Approval System

### Test 1: Simple Approval

```
"Request approval to delete a test file"
```

You should see approval request in UI.

### Test 2: High-Risk Operation

```
"Create a script to drop the database and request approval before running"
```

Approval panel shows:
- 🔴 Risk Level: HIGH
- ⚠️ Warning indicators
- Detailed operation description

### Test 3: Approval Timeout

```
"Request approval with 10 second timeout to test timeout behavior"
```

Wait 10+ seconds without responding. Agent should handle timeout gracefully.

## Common Commands

### Check Git Status
```
"What's the current git status?"
```

### Create Feature Branch
```
"Create a feature branch called 'feature/new-thing'"
```

### Commit All Changes
```
"Commit all my changes with message 'Completed feature X'"
```

### Push to Remote
```
"Push my branch to origin"
```

### Create PR
```
"Create a pull request for my changes with title 'Add feature X'"
```

### Request Approval
```
"Request approval before deploying to production"
```

## Troubleshooting

### Git Not Initialized

**Error**: `fatal: not a git repository`

**Solution**:
```
"Initialize git in the current workspace"
```

### No Remote Configured

**Error**: `fatal: No configured push destination`

**Solution**:
```bash
git remote add origin https://github.com/username/repo.git
```

Or let agent know: `"Add remote origin pointing to https://github.com/..."`

### PR Creation Fails

**Error**: `GitHub CLI not found`

**Solution**: Install GitHub CLI (see setup above) or create PR manually.

### Approval Not Showing

**Problem**: Agent waiting but no approval in UI

**Solutions**:
1. Refresh browser page
2. Check browser console for errors
3. Verify API is running: `curl http://localhost:8000/health`

### Approval Timeout

**Problem**: Approval expires before you respond

**Solution**: Increase timeout in prompt:
```
"Request approval with 10 minute timeout for deployment"
```

## Tips & Tricks

### 1. Descriptive Commit Messages
```
"Commit with a clear message explaining what changed and why"
```

### 2. Always Use Feature Branches
```
"Create a feature branch before making changes"
```

### 3. Test Before Committing
```
"Run all tests before committing my changes"
```

### 4. Include Context in Approvals
```
"Request approval to deploy, include details about what's being deployed"
```

### 5. Use Risk Levels
```
"Request high-risk approval for production deployment"
```

## Next Steps

1. **Read Full Documentation**
   - `PHASE2_DOCUMENTATION.md` - Complete reference
   - `PHASE2_EXAMPLES.md` - Detailed examples

2. **Try Advanced Workflows**
   - Multi-file changes
   - Database migrations
   - Production deployments
   - Rollback scenarios

3. **Customize Approval Rules**
   - Modify `approval_gate_tool.py`
   - Add custom operation types
   - Adjust timeout defaults

4. **Integrate with CI/CD**
   - Use git_ops in automation
   - Trigger deployments via approval gates
   - Track all changes in Git

## Video Walkthrough

**Coming Soon**: Video tutorial showing:
- Basic Git workflow
- Creating PRs
- Using approval gates
- Handling rejections
- Advanced scenarios

## Support

Having issues? Check:
1. ✅ Phase 1 working correctly
2. ✅ Git installed and configured
3. ✅ Backend running: `ps aux | grep uvicorn`
4. ✅ Frontend running: `ps aux | grep npm`
5. ✅ Logs: `tail -f backend/logs/agent.log`

## What's Next?

**Phase 3 Preview** (Future):
- Multi-user approvals
- Approval rules engine
- Audit logging
- Webhook integrations
- GitLab/Bitbucket support
- Branch protection

---

**You're Ready!** 🚀

Start using Git integration and approval workflows in FVS-Agent now!

Try this command to get started:
```
"Create a simple todo.txt file, commit it to a new branch called 'feature/todo', and create a PR"
```
