

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

from app.models.run import Run, LogMessage, StartRunRequest, ApprovalRequest, RunStatus, LogLevel
from app.models.report import report_manager
from app.agent.orchestrator import AgentOrchestrator
from app.agent.workspace import WorkspaceManager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/runs", tags=["runs"])

# In-memory storage for demo
runs_storage: Dict[str, Run] = {}
logs_storage: Dict[str, List[LogMessage]] = {}
run_tasks: Dict[str, asyncio.Task] = {}

# Global workspace manager and orchestrator
workspace_manager: Optional[WorkspaceManager] = None
agent_orchestrator: Optional[AgentOrchestrator] = None


def get_workspace_manager() -> WorkspaceManager:
    """Get workspace manager instance"""
    global workspace_manager
    if workspace_manager is None:
        workspace_manager = WorkspaceManager()
    return workspace_manager


def get_agent_orchestrator() -> AgentOrchestrator:
    """Get agent orchestrator instance"""
    global agent_orchestrator
    if agent_orchestrator is None:
        agent_orchestrator = AgentOrchestrator(get_workspace_manager())
    return agent_orchestrator


async def execute_agent_run(run_id: str, prompt: str):
    """Execute a real agent run with OpenAI"""
    try:
        # Update run status
        if run_id in runs_storage:
            runs_storage[run_id].status = RunStatus.RUNNING
            runs_storage[run_id].started_at = datetime.utcnow()
        
        # Initialize logs
        if run_id not in logs_storage:
            logs_storage[run_id] = []
        
        # Log callback for the orchestrator
        async def log_callback(level: str, message: str, metadata: Optional[Dict] = None):
            """Callback to stream logs from orchestrator"""
            log_msg = LogMessage(
                id=str(uuid.uuid4()),
                run_id=run_id,
                level=LogLevel(level),
                message=message,
                timestamp=datetime.utcnow(),
                metadata=metadata
            )
            logs_storage[run_id].append(log_msg)
        
        # Get orchestrator and run agent
        orchestrator = get_agent_orchestrator()
        report = await orchestrator.run(run_id, prompt, log_callback)
        
        # Update run status based on report
        if run_id in runs_storage:
            if report.status == "success":
                runs_storage[run_id].status = RunStatus.COMPLETED
            elif report.status == "cancelled":
                runs_storage[run_id].status = RunStatus.CANCELLED
            else:
                runs_storage[run_id].status = RunStatus.ERROR
                runs_storage[run_id].error_message = report.error_message
            
            runs_storage[run_id].completed_at = datetime.utcnow()
            
    except asyncio.CancelledError:
        # Handle cancellation
        if run_id in runs_storage:
            runs_storage[run_id].status = RunStatus.CANCELLED
            runs_storage[run_id].completed_at = datetime.utcnow()
            
            # Add cancellation log
            cancel_log = LogMessage(
                id=str(uuid.uuid4()),
                run_id=run_id,
                level=LogLevel.WARNING,
                message="⚠️  Run cancelled by user",
                timestamp=datetime.utcnow()
            )
            logs_storage[run_id].append(cancel_log)
            
    except Exception as e:
        logger.error(f"Agent execution error: {str(e)}", exc_info=True)
        # Handle errors
        if run_id in runs_storage:
            runs_storage[run_id].status = RunStatus.ERROR
            runs_storage[run_id].error_message = str(e)
            runs_storage[run_id].completed_at = datetime.utcnow()
            
            # Add error log
            error_log = LogMessage(
                id=str(uuid.uuid4()),
                run_id=run_id,
                level=LogLevel.ERROR,
                message=f"❌ Error: {str(e)}",
                timestamp=datetime.utcnow()
            )
            logs_storage[run_id].append(error_log)
    
    finally:
        # Clean up task reference
        if run_id in run_tasks:
            del run_tasks[run_id]


@router.post("/", response_model=Run)
async def start_run(request: StartRunRequest):
    """Start a new run"""
    try:
        run_id = str(uuid.uuid4())
        
        run = Run(
            id=run_id,
            prompt=request.prompt,
            files=request.files,
            status=RunStatus.IDLE
        )
        
        runs_storage[run_id] = run
        logs_storage[run_id] = []
        
        # Start the agent run task
        task = asyncio.create_task(execute_agent_run(run_id, request.prompt))
        run_tasks[run_id] = task
        
        return run
        
    except Exception as e:
        logger.error(f"Error starting run: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{run_id}", response_model=Run)
async def get_run(run_id: str):
    """Get run by ID"""
    if run_id not in runs_storage:
        raise HTTPException(status_code=404, detail="Run not found")
    return runs_storage[run_id]


@router.get("/{run_id}/stream")
async def stream_logs(run_id: str):
    """Stream logs for a run using Server-Sent Events"""
    if run_id not in runs_storage:
        raise HTTPException(status_code=404, detail="Run not found")
    
    async def generate_logs():
        last_log_count = 0
        
        while True:
            try:
                # Get current logs
                current_logs = logs_storage.get(run_id, [])
                
                # Send new logs
                if len(current_logs) > last_log_count:
                    for log in current_logs[last_log_count:]:
                        yield {
                            "event": "log",
                            "data": log.model_dump_json()
                        }
                    last_log_count = len(current_logs)
                
                # Send status updates
                run = runs_storage.get(run_id)
                if run:
                    yield {
                        "event": "status", 
                        "data": f'{{"status": "{run.status}"}}'
                    }
                    
                    # If run is completed, cancelled, or errored, close the stream
                    if run.status in [RunStatus.COMPLETED, RunStatus.CANCELLED, RunStatus.ERROR]:
                        break
                
                await asyncio.sleep(0.1)  # Prevent tight loop
                
            except Exception as e:
                logger.error(f"Error in log stream: {str(e)}")
                yield {
                    "event": "error",
                    "data": f'{{"error": "{str(e)}"}}'
                }
                break
    
    return EventSourceResponse(generate_logs())


@router.post("/{run_id}/approve")
async def approve_run(run_id: str, request: ApprovalRequest):
    """Approve a run step"""
    if run_id not in runs_storage:
        raise HTTPException(status_code=404, detail="Run not found")
    
    run = runs_storage[run_id]
    
    if request.approved:
        # Add approval log
        approval_log = LogMessage(
            id=str(uuid.uuid4()),
            run_id=run_id,
            level=LogLevel.SUCCESS,
            message="✅ Step approved by user",
            timestamp=datetime.utcnow()
        )
        logs_storage[run_id].append(approval_log)
        
        return {"status": "approved"}
    else:
        # Cancel the run
        if run_id in run_tasks:
            run_tasks[run_id].cancel()
            
        run.status = RunStatus.CANCELLED
        
        return {"status": "rejected"}


@router.post("/{run_id}/cancel")
async def cancel_run(run_id: str):
    """Cancel a running run"""
    if run_id not in runs_storage:
        raise HTTPException(status_code=404, detail="Run not found")
    
    # Cancel the task
    if run_id in run_tasks:
        run_tasks[run_id].cancel()
        
    return {"status": "cancelled"}


@router.get("/{run_id}/logs", response_model=List[LogMessage])
async def get_logs(run_id: str):
    """Get all logs for a run"""
    if run_id not in runs_storage:
        raise HTTPException(status_code=404, detail="Run not found")
    
    return logs_storage.get(run_id, [])


@router.get("/{run_id}/report")
async def get_run_report(run_id: str):
    """Get detailed report for a run"""
    if run_id not in runs_storage:
        raise HTTPException(status_code=404, detail="Run not found")
    
    report = report_manager.get_report(run_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return report.to_dict()


@router.get("/{run_id}/workspace/files")
async def get_workspace_files(run_id: str):
    """Get file tree for run workspace"""
    if run_id not in runs_storage:
        raise HTTPException(status_code=404, detail="Run not found")
    
    ws_manager = get_workspace_manager()
    file_tree = ws_manager.get_file_tree(run_id)
    
    if not file_tree:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    return file_tree


@router.get("/{run_id}/workspace/files/{file_path:path}")
async def get_workspace_file(run_id: str, file_path: str):
    """Get file content from workspace"""
    if run_id not in runs_storage:
        raise HTTPException(status_code=404, detail="Run not found")
    
    ws_manager = get_workspace_manager()
    content = ws_manager.read_file(run_id, file_path)
    
    if content is None:
        raise HTTPException(status_code=404, detail="File not found")
    
    return {"path": file_path, "content": content}

