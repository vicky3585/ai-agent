
#!/usr/bin/env python3
"""
Phase 4 Test Script - CI and Preview Functionality

This script tests the CI and Preview features of Phase 4.
"""

import sys
import os
import asyncio
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.ci import CIConfig, CIRunner, DeployGate
from app.preview import PreviewManager, PreviewService


async def test_ci_system():
    """Test CI system functionality"""
    print("\n" + "="*60)
    print("Testing CI System")
    print("="*60 + "\n")
    
    # Create a temporary workspace
    workspace_path = Path("/tmp/fvs_test_workspace")
    workspace_path.mkdir(exist_ok=True)
    
    # Create a simple Node.js project
    print("📦 Creating sample Node.js project...")
    
    # package.json
    package_json = {
        "name": "test-app",
        "version": "1.0.0",
        "scripts": {
            "test": "echo 'Running tests...' && exit 0",
            "lint": "echo 'Linting code...' && exit 0",
            "build": "echo 'Building project...' && exit 0"
        }
    }
    
    with open(workspace_path / "package.json", "w") as f:
        json.dump(package_json, f, indent=2)
    
    print("✅ Project created\n")
    
    # Test CI Config
    print("🔧 Testing CI Configuration...")
    ci_config = CIConfig(workspace_path)
    print(f"✅ Detected {len(ci_config.checks)} CI checks")
    print(f"   - Enabled: {len(ci_config.get_enabled_checks())}")
    print(f"   - Required: {len(ci_config.get_required_checks())}\n")
    
    # Show checks
    print("📋 Configured Checks:")
    for check in ci_config.checks:
        status = "✅" if check.enabled else "⏭️"
        required = "⚠️ Required" if check.required else "Optional"
        print(f"   {status} {check.name} ({check.check_type.value}) - {required}")
    print()
    
    # Test CI Runner
    print("🏃 Running CI Checks...")
    ci_runner = CIRunner(ci_config)
    summary = await ci_runner.run_all_checks("test_run_123")
    
    print(f"\n📊 CI Results:")
    print(f"   Total Checks: {summary.total_checks}")
    print(f"   ✅ Passed: {summary.passed}")
    print(f"   ❌ Failed: {summary.failed}")
    print(f"   ⏭️ Skipped: {summary.skipped}")
    print(f"   ⏱️ Duration: {summary.total_duration:.2f}s\n")
    
    # Show individual results
    print("📝 Detailed Results:")
    for result in summary.results:
        status_icon = "✅" if result.passed else "❌"
        print(f"   {status_icon} {result.check_name}: {result.status.value} ({result.duration:.2f}s)")
    print()
    
    # Test Deploy Gate
    print("🚪 Testing Deploy Gate...")
    deploy_gate = DeployGate(ci_config)
    deploy_gate.update_ci_results(summary)
    
    try:
        gate_result = deploy_gate.check_deployment_allowed()
        print(f"   Status: {'✅ OPEN' if gate_result['allowed'] else '❌ CLOSED'}")
        print(f"   Reason: {gate_result['reason']}")
        
        if gate_result['checks_passed']:
            print(f"   ✅ All required checks passed - Deployment allowed!")
        else:
            print(f"   ❌ Some checks failed - Deployment blocked!")
    except Exception as e:
        print(f"   ❌ Deploy gate blocked: {e}")
    
    print("\n✅ CI System Test Complete!\n")


async def test_preview_system():
    """Test Preview system functionality"""
    print("\n" + "="*60)
    print("Testing Preview System")
    print("="*60 + "\n")
    
    # Create a temporary workspace with a simple app
    workspace_path = Path("/tmp/fvs_test_preview")
    workspace_path.mkdir(exist_ok=True)
    
    print("📦 Creating sample web app...")
    
    # Create a simple HTML app
    html_content = """<!DOCTYPE html>
<html>
<head>
    <title>FVS Test App</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
            text-align: center;
        }
        h1 { color: #0e639c; }
        .status { 
            background: #1a5734;
            color: #4ec9b0;
            padding: 10px 20px;
            border-radius: 5px;
            display: inline-block;
            margin: 20px 0;
        }
    </style>
</head>
<body>
    <h1>🚀 FVS-Agent Preview</h1>
    <div class="status">✅ Preview is running!</div>
    <p>This is a test application running in Phase 4 preview.</p>
    <p><strong>Timestamp:</strong> <span id="time"></span></p>
    <script>
        setInterval(() => {
            document.getElementById('time').textContent = new Date().toLocaleString();
        }, 1000);
    </script>
</body>
</html>"""
    
    with open(workspace_path / "index.html", "w") as f:
        f.write(html_content)
    
    print("✅ App created\n")
    
    # Test Preview Manager
    print("🔧 Initializing Preview Manager...")
    preview_manager = PreviewManager(base_port=8100)
    preview_service = PreviewService(preview_manager)
    print("✅ Preview Manager initialized\n")
    
    # Create and start preview
    print("🚀 Starting preview...")
    result = await preview_service.create_and_start(
        run_id="test_run_456",
        workspace_path=str(workspace_path)
    )
    
    if result["success"]:
        instance = result["instance"]
        print(f"\n✅ Preview Started Successfully!")
        print(f"   📍 Instance ID: {instance['id']}")
        print(f"   🌐 URL: {instance['preview_url']}")
        print(f"   🔌 Port: {instance['port']}")
        print(f"   📦 Container: {instance['container_name']}")
        print(f"   📂 App Type: {instance['metadata'].get('app_type', 'unknown')}")
        print(f"\n   🎉 Open {instance['preview_url']} in your browser!\n")
        
        # Wait a bit for container to start
        print("⏳ Waiting for container to start...")
        await asyncio.sleep(5)
        
        # Check status
        print("\n📊 Checking preview status...")
        status = await preview_service.get_status("test_run_456")
        
        if status["exists"]:
            print(f"   Status: {status['instance']['status']}")
            health = status["health"]
            print(f"   Health: {'✅ Healthy' if health['healthy'] else '❌ Unhealthy'}")
            
            if health.get('uptime'):
                print(f"   Uptime: {health['uptime']:.0f}s")
        
        # Get logs
        print("\n📋 Fetching preview logs...")
        logs_result = await preview_service.get_logs("test_run_456", tail=20)
        
        if logs_result["success"] and logs_result["logs"]:
            print(f"   Found {len(logs_result['logs'])} log lines:")
            for log in logs_result["logs"][:10]:  # Show first 10
                print(f"      {log}")
            if len(logs_result["logs"]) > 10:
                print(f"      ... and {len(logs_result['logs']) - 10} more lines")
        else:
            print("   (No logs yet - container may still be starting)")
        
        # Stop preview
        print("\n⏹️ Stopping preview...")
        stop_result = await preview_service.stop("test_run_456")
        
        if stop_result["success"]:
            print("   ✅ Preview stopped successfully")
        
        # Cleanup
        await preview_manager.cleanup_instance(instance['id'])
        print("   ✅ Cleanup complete")
    
    else:
        print(f"\n❌ Failed to start preview: {result.get('error')}")
    
    print("\n✅ Preview System Test Complete!\n")


async def test_combined_workflow():
    """Test combined CI + Preview workflow"""
    print("\n" + "="*60)
    print("Testing Combined CI + Preview Workflow")
    print("="*60 + "\n")
    
    # Create workspace with Node.js app
    workspace_path = Path("/tmp/fvs_test_combined")
    workspace_path.mkdir(exist_ok=True)
    
    print("📦 Creating Express.js app...")
    
    # package.json
    package_json = {
        "name": "express-test-app",
        "version": "1.0.0",
        "main": "server.js",
        "scripts": {
            "start": "node server.js",
            "test": "echo 'Tests passed!' && exit 0",
            "lint": "echo 'Linting passed!' && exit 0",
            "build": "echo 'Build successful!' && exit 0"
        },
        "dependencies": {
            "express": "^4.18.0"
        }
    }
    
    with open(workspace_path / "package.json", "w") as f:
        json.dump(package_json, f, indent=2)
    
    # server.js
    server_js = """const express = require('express');
const app = express();
const PORT = process.env.PORT || 8000;

app.get('/', (req, res) => {
  res.json({ 
    message: 'FVS-Agent Test Server',
    status: 'running',
    timestamp: new Date().toISOString()
  });
});

app.get('/health', (req, res) => {
  res.json({ status: 'healthy' });
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
"""
    
    with open(workspace_path / "server.js", "w") as f:
        f.write(server_js)
    
    print("✅ App created\n")
    
    # Step 1: Run CI Checks
    print("🔄 Step 1: Running CI Checks...")
    ci_config = CIConfig(workspace_path)
    ci_runner = CIRunner(ci_config)
    ci_summary = await ci_runner.run_all_checks("test_run_789")
    
    print(f"   ✅ CI Checks: {ci_summary.passed}/{ci_summary.total_checks} passed\n")
    
    # Step 2: Check Deploy Gate
    print("🔄 Step 2: Checking Deploy Gate...")
    deploy_gate = DeployGate(ci_config)
    deploy_gate.update_ci_results(ci_summary)
    
    try:
        gate_result = deploy_gate.check_deployment_allowed()
        print(f"   {'✅' if gate_result['allowed'] else '❌'} Deploy Gate: {gate_result['reason']}\n")
    except Exception as e:
        print(f"   ❌ Deploy Gate: {e}\n")
        return
    
    # Step 3: Start Preview (Note: This would require npm install which we skip)
    print("🔄 Step 3: Preview Creation...")
    print("   ℹ️ Skipping actual preview start (requires npm install)")
    print("   ℹ️ In real usage, agent would run: npm install && npm start\n")
    
    print("✅ Combined Workflow Test Complete!")
    print("\n📝 Summary:")
    print(f"   1. CI Checks: {ci_summary.passed}/{ci_summary.total_checks} passed")
    print(f"   2. Deploy Gate: {'Open ✅' if gate_result['allowed'] else 'Closed ❌'}")
    print(f"   3. Preview: Would start on port 8100+")
    print()


async def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("FVS-Agent Phase 4 Test Suite")
    print("Testing CI and Preview Functionality")
    print("="*60)
    
    try:
        # Test CI
        await test_ci_system()
        
        # Test Preview
        await test_preview_system()
        
        # Test Combined
        await test_combined_workflow()
        
        print("\n" + "="*60)
        print("🎉 All Tests Complete!")
        print("="*60 + "\n")
        
        print("📚 Next Steps:")
        print("   1. Read PHASE4_README.md for full documentation")
        print("   2. Read PHASE4_QUICKSTART.md for quick start guide")
        print("   3. Try CI/Preview from the agent")
        print("   4. Use Preview Panel in the UI")
        print()
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
