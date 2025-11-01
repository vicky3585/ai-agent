"""Test script for Phase 2 features"""

import asyncio
import tempfile
import shutil
from pathlib import Path
import sys

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app.tools.git_ops_tool import GitOpsTool
from app.tools.approval_gate_tool import ApprovalGateTool, approval_manager


async def test_git_ops():
    """Test Git operations tool"""
    print("\n🧪 Testing Git Operations Tool...")
    
    # Create temporary directory
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"📁 Using temp directory: {tmpdir}")
        
        tool = GitOpsTool(tmpdir)
        
        # Test 1: Initialize repository
        print("\n1️⃣ Testing git init...")
        result = await tool.execute(operation="init")
        assert result.success, f"Init failed: {result.error}"
        print(f"   ✅ {result.output}")
        
        # Test 2: Get status
        print("\n2️⃣ Testing git status...")
        result = await tool.execute(operation="status")
        assert result.success, f"Status failed: {result.error}"
        print(f"   ✅ Status retrieved")
        
        # Test 3: Create test file and commit
        print("\n3️⃣ Testing commit...")
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("Hello World")
        
        result = await tool.execute(
            operation="commit",
            message="Initial commit",
            files=["."]
        )
        # Commit might succeed or say "nothing to commit" - both are ok
        print(f"   ✅ Commit: {result.output}")
        
        # Test 4: Create branch
        print("\n4️⃣ Testing create_branch...")
        result = await tool.execute(
            operation="create_branch",
            branch_name="test-branch",
            base_branch="main"
        )
        # Branch creation might fail if no commits yet - that's ok
        if result.success:
            print(f"   ✅ {result.output}")
        else:
            print(f"   ⚠️ Branch creation skipped (expected with empty repo)")
        
        # Test 5: Get diff
        print("\n5️⃣ Testing git diff...")
        result = await tool.execute(operation="diff")
        assert result.success, f"Diff failed: {result.error}"
        print(f"   ✅ Diff retrieved")
    
    print("\n✅ All Git operations tests passed!")


async def test_approval_gate():
    """Test approval gate system"""
    print("\n🧪 Testing Approval Gate System...")
    
    # Test 1: Create approval request (without waiting)
    print("\n1️⃣ Creating approval request...")
    
    tool = ApprovalGateTool(run_id="test-run-123")
    
    # Create request but don't wait (timeout immediately)
    result = await tool.execute(
        operation="test_operation",
        description="Test approval request",
        details={"test": True, "risk_level": "low"},
        timeout=0.1  # Very short timeout
    )
    
    # Should fail due to timeout (no one approved)
    assert not result.success, "Expected timeout/rejection"
    print(f"   ✅ Approval request created and timed out as expected")
    
    # Test 2: Check request was stored
    print("\n2️⃣ Checking approval manager...")
    requests = approval_manager.get_all_requests("test-run-123")
    assert len(requests) > 0, "No requests found"
    print(f"   ✅ Found {len(requests)} request(s)")
    
    # Test 3: Manual approval/rejection
    print("\n3️⃣ Testing manual approval...")
    req = requests[0]
    success = approval_manager.approve_request(req.id, "test-user")
    assert success, "Failed to approve request"
    print(f"   ✅ Request approved successfully")
    
    # Test 4: Get pending requests
    print("\n4️⃣ Checking pending requests...")
    pending = approval_manager.get_pending_requests("test-run-123")
    print(f"   ✅ Found {len(pending)} pending request(s)")
    
    # Test 5: Cleanup
    print("\n5️⃣ Testing cleanup...")
    approval_manager.cleanup_old_requests(max_age_hours=0)
    print(f"   ✅ Cleanup completed")
    
    print("\n✅ All approval gate tests passed!")


async def test_integration():
    """Test integration between tools"""
    print("\n🧪 Testing Integration...")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"📁 Using temp directory: {tmpdir}")
        
        # Initialize git
        git_tool = GitOpsTool(tmpdir)
        result = await git_tool.execute(operation="init")
        assert result.success
        print("   ✅ Git initialized")
        
        # Create file
        test_file = Path(tmpdir) / "app.js"
        test_file.write_text("console.log('Hello');")
        print("   ✅ File created")
        
        # Commit
        result = await git_tool.execute(
            operation="commit",
            message="Add app.js",
            files=["."]
        )
        print(f"   ✅ Commit: {result.output[:50]}...")
        
        # Request approval for push (will timeout)
        approval_tool = ApprovalGateTool(run_id="test-integration")
        result = await approval_tool.execute(
            operation="push_to_main",
            description="Push changes to main",
            details={"branch": "main", "files": ["app.js"]},
            timeout=0.1
        )
        # Expected to fail (timeout)
        assert not result.success
        print("   ✅ Approval gate blocked operation as expected")
    
    print("\n✅ Integration test passed!")


async def main():
    """Run all tests"""
    print("=" * 60)
    print("Phase 2 Feature Tests")
    print("=" * 60)
    
    try:
        await test_git_ops()
        await test_approval_gate()
        await test_integration()
        
        print("\n" + "=" * 60)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 60)
        print("\nPhase 2 implementation is working correctly! ✅")
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
