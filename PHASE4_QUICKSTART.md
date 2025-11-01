
# Phase 4 Quick Start Guide

Get started with CI/CD and Preview functionality in 5 minutes!

---

## Prerequisites

- ✅ Docker installed and running
- ✅ FVS-Agent backend running (from Phase 1-3)
- ✅ A project workspace

---

## 1. Test CI System (2 minutes)

### Auto-Configuration

The CI system automatically detects your project type and configures checks.

```bash
cd backend
python -m examples.test_phase4_ci
```

This will:
1. Create a sample Node.js project
2. Auto-configure CI checks (ESLint, Build, Tests)
3. Run all CI checks
4. Show CI results and deploy gate status

**Expected Output:**
```
✅ CI Checks Complete:
  Total: 3
  ✅ Passed: 3
  ❌ Failed: 0
  ⏱️ Duration: 12.5s

🚪 Deploy Gate: ✅ OPEN (can deploy)
```

### Custom CI Configuration

Create `.fvs-ci.json` in your workspace:

```json
{
  "version": "1.0",
  "checks": [
    {
      "name": "Lint",
      "check_type": "lint",
      "command": "npm run lint",
      "required": true,
      "enabled": true
    }
  ]
}
```

---

## 2. Test Preview System (2 minutes)

### Start a Preview

```bash
python -m examples.test_phase4_preview
```

This will:
1. Create a simple web app
2. Start a preview in Docker
3. Show preview URL
4. Stream logs

**Expected Output:**
```
✅ Preview Started!
  🌐 URL: http://localhost:8100
  📦 Container: fvs_preview_run123_abc456
  🔌 Port: 8100
  📂 App Type: nodejs

The application is now running and accessible at http://localhost:8100
```

### Open Preview

Click the URL or open in browser:
```bash
open http://localhost:8100  # macOS
xdg-open http://localhost:8100  # Linux
```

---

## 3. Use from Agent (1 minute)

### CI Checks

Ask the agent:
```
"Run CI checks and tell me if we can deploy"
```

Agent will:
```python
ci_check(operation="run_all", run_id="current_run")
ci_check(operation="check_deploy_gate", run_id="current_run")
```

### Preview

Ask the agent:
```
"Start a preview of the application"
```

Agent will:
```python
preview(operation="start", run_id="current_run")
preview(operation="status", run_id="current_run")
```

---

## 4. Use Preview Panel UI

The Preview Panel is integrated into the IDE layout:

1. **Start a Run**: Create a new conversation and start coding
2. **Open Preview Panel**: Click the Preview tab (right side)
3. **Start Preview**: Click "Start" button
4. **View URL**: Click the URL to open in browser
5. **Monitor Logs**: Watch live logs in the panel

**UI Features:**
- 🟢 Status indicator (running, stopped, error)
- 🔗 Clickable preview URL
- ❤️ Health status
- 📋 Live logs with auto-scroll
- 🔄 Start/Stop/Restart controls

---

## 5. Complete Workflow Example

### Scenario: Build a Web App with CI/Preview

```
User: "Create a simple Express API with a /health endpoint, 
       run CI checks, and start a preview"

Agent Workflow:
1. ✅ plan_task() - Plans the implementation
2. ✅ fs_ops() - Creates package.json, app.js
3. ✅ shell_exec() - npm install
4. ✅ tests_run() - Runs tests
5. ✅ ci_check(operation="run_all") - Runs CI
6. ✅ ci_check(operation="check_deploy_gate") - Checks gate
7. ✅ preview(operation="start") - Starts preview
8. ✅ preview(operation="status") - Shows URL

Result:
✅ All CI checks passed
🚪 Deploy gate open
🌐 Preview running at http://localhost:8100
```

---

## Common Commands

### CI Commands (API)

```bash
# Run all CI checks
curl -X POST http://localhost:8000/api/ci/run \
  -H "Content-Type: application/json" \
  -d '{"run_id": "your_run_id"}'

# Get CI config
curl http://localhost:8000/api/ci/config/your_run_id

# Validate config
curl -X POST http://localhost:8000/api/ci/config/your_run_id/validate
```

### Preview Commands (API)

```bash
# Start preview
curl -X POST http://localhost:8000/api/preview/start \
  -H "Content-Type: application/json" \
  -d '{"run_id": "your_run_id"}'

# Get status
curl http://localhost:8000/api/preview/status/your_run_id

# Get logs
curl http://localhost:8000/api/preview/logs/your_run_id?tail=50

# Stop preview
curl -X POST http://localhost:8000/api/preview/stop \
  -H "Content-Type: application/json" \
  -d '{"run_id": "your_run_id"}'
```

### Docker Commands

```bash
# List running previews
docker ps | grep fvs_preview

# View preview logs
docker logs <container_id>

# Stop preview manually
docker stop <container_id>

# Clean up all previews
docker ps -a | grep fvs_preview | awk '{print $1}' | xargs docker rm -f
```

---

## Troubleshooting

### CI Issues

**Issue: "No CI checks configured"**
- Solution: Auto-detection failed. Create `.fvs-ci.json` manually

**Issue: "Check timed out"**
- Solution: Increase timeout in config or check command is valid

**Issue: "Deploy gate blocked"**
- Solution: Run `ci_check(operation="get_status")` to see issues

### Preview Issues

**Issue: "Failed to start preview"**
- Check Docker: `docker ps`
- Check logs: `docker logs <container_id>`
- Verify workspace has valid files

**Issue: "Preview URL not accessible"**
- Check container running: `docker ps | grep fvs_preview`
- Try different port: Update base_port in code
- Check firewall settings

**Issue: "No logs appearing"**
- Wait a few seconds for app to start
- Check WebSocket connection in browser console
- Restart preview

---

## Next Steps

1. **Customize CI**: Create `.fvs-ci.json` with your own checks
2. **Test Thoroughly**: Use preview to test changes before deploying
3. **Integrate with Git**: Run CI before pushing (Phase 2 integration)
4. **Monitor Health**: Check preview health regularly
5. **Use UI**: Try the Preview Panel in the IDE

---

## Tips & Tricks

### CI Tips

- ✅ Start with auto-detected config, customize later
- ✅ Mark only critical checks as "required"
- ✅ Set reasonable timeouts (5 min for build, 2 min for tests)
- ✅ Use `required_only` for faster validation during development

### Preview Tips

- ✅ Start preview early to test as you code
- ✅ Monitor logs for errors
- ✅ Restart preview after major changes
- ✅ Stop preview when done to free resources
- ✅ Use multiple ports for multiple runs

### Workflow Tips

- ✅ Edit → Test → CI → Preview → Commit
- ✅ Always run CI before deploying
- ✅ Use preview to test manually
- ✅ Check deploy gate before critical operations

---

## Resources

- **Full Documentation**: [PHASE4_README.md](PHASE4_README.md)
- **CI Config Example**: [.fvs-ci.example.json](.fvs-ci.example.json)
- **API Docs**: http://localhost:8000/docs
- **Phase 1-3 Docs**: See README.md

---

**That's it! You're ready to use CI/CD and Preview in FVS-Agent! 🚀**

Start by asking the agent:
```
"Create a simple web app, run CI checks, and start a preview"
```

The agent will handle everything automatically! ✨
