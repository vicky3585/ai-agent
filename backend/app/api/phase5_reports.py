"""Phase 5: Run Reports API Endpoints"""

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path
import tempfile

from app.models.phase5_report import Phase5RunReport, phase5_report_manager
from app.db.phase5_db import phase5_db

router = APIRouter(prefix="/api/phase5/reports", tags=["phase5-reports"])


class CreateReportRequest(BaseModel):
    """Create report request model"""
    run_id: str
    prompt: str


class UpdateReportRequest(BaseModel):
    """Update report request model"""
    status: Optional[str] = None
    outcome_summary: Optional[str] = None
    deploy_status: Optional[str] = None
    preview_url: Optional[str] = None
    rollback_script_path: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@router.post("/create")
async def create_report(request: CreateReportRequest):
    """Create a new run report"""
    
    try:
        report = phase5_report_manager.create_report(
            run_id=request.run_id,
            prompt=request.prompt
        )
        
        # Save to database
        success = phase5_db.save_run_report(report)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to save report to database")
        
        return {
            'success': True,
            'run_id': report.run_id,
            'message': 'Report created successfully'
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{run_id}")
async def get_report(run_id: str):
    """Get run report by ID"""
    
    # Try memory first
    report = phase5_report_manager.get_report(run_id)
    
    # If not in memory, try database
    if not report:
        db_report = phase5_db.get_run_report(run_id)
        if not db_report:
            raise HTTPException(status_code=404, detail="Report not found")
        return {
            'success': True,
            'report': db_report
        }
    
    return {
        'success': True,
        'report': report.to_dict()
    }


@router.put("/{run_id}")
async def update_report(run_id: str, request: UpdateReportRequest):
    """Update run report"""
    
    try:
        report = phase5_report_manager.get_report(run_id)
        
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        # Update fields
        if request.status:
            report.status = request.status
        
        if request.outcome_summary:
            report.outcome_summary = request.outcome_summary
        
        if request.deploy_status:
            report.deploy_status = request.deploy_status
        
        if request.preview_url:
            report.preview_url = request.preview_url
        
        if request.rollback_script_path:
            report.rollback_script_path = request.rollback_script_path
            report.rollback_available = True
        
        if request.metadata:
            report.metadata.update(request.metadata)
        
        # Save to database
        success = phase5_db.save_run_report(report)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update report in database")
        
        return {
            'success': True,
            'message': 'Report updated successfully'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{run_id}/json")
async def get_report_json(run_id: str):
    """Get run report as JSON"""
    
    report = phase5_report_manager.get_report(run_id)
    
    if not report:
        # Try database
        db_report = phase5_db.get_run_report(run_id)
        if not db_report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        return JSONResponse(content=db_report)
    
    return Response(
        content=report.to_json(pretty=True),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="report-{run_id}.json"'
        }
    )


@router.get("/{run_id}/markdown")
async def get_report_markdown(run_id: str):
    """Get run report as Markdown"""
    
    report = phase5_report_manager.get_report(run_id)
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    markdown_content = report.to_markdown()
    
    return Response(
        content=markdown_content,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="report-{run_id}.md"'
        }
    )


@router.get("/{run_id}/export/{format}")
async def export_report(run_id: str, format: str):
    """Export run report in specified format (json or markdown)"""
    
    if format not in ['json', 'markdown', 'md']:
        raise HTTPException(status_code=400, detail="Format must be 'json' or 'markdown'")
    
    report = phase5_report_manager.get_report(run_id)
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=f'.{format}') as f:
        if format == 'json':
            f.write(report.to_json(pretty=True))
            media_type = "application/json"
        else:
            f.write(report.to_markdown())
            media_type = "text/markdown"
        
        temp_path = f.name
    
    return FileResponse(
        path=temp_path,
        media_type=media_type,
        filename=f"report-{run_id}.{format}"
    )


@router.get("/list/all")
async def list_reports(limit: int = 50, offset: int = 0, status: Optional[str] = None):
    """List all run reports"""
    
    # Get from database
    reports = phase5_db.list_run_reports(limit=limit, offset=offset)
    
    # Filter by status if provided
    if status:
        reports = [r for r in reports if r.get('status') == status]
    
    return {
        'success': True,
        'reports': reports,
        'count': len(reports),
        'limit': limit,
        'offset': offset
    }


@router.delete("/{run_id}")
async def delete_report(run_id: str):
    """Delete run report"""
    
    try:
        # Delete from memory
        deleted = phase5_report_manager.delete_report(run_id)
        
        # Note: Database deletion would require adding a delete method
        # For now, we just mark as deleted in memory
        
        return {
            'success': deleted,
            'message': 'Report deleted successfully' if deleted else 'Report not found'
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{run_id}/decision")
async def add_decision(run_id: str, decision: Dict[str, Any]):
    """Add a decision to the report"""
    
    try:
        report = phase5_report_manager.get_report(run_id)
        
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        report.add_decision(
            decision_type=decision.get('decision_type', ''),
            reasoning=decision.get('reasoning', ''),
            action_taken=decision.get('action_taken', ''),
            outcome=decision.get('outcome')
        )
        
        # Save to database
        phase5_db.save_run_report(report)
        
        return {
            'success': True,
            'message': 'Decision added successfully'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{run_id}/file-change")
async def add_file_change(run_id: str, file_change: Dict[str, Any]):
    """Add a file change to the report"""
    
    try:
        report = phase5_report_manager.get_report(run_id)
        
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        report.add_file_change(
            path=file_change.get('path', ''),
            operation=file_change.get('operation', 'modified'),
            old_content=file_change.get('old_content'),
            new_content=file_change.get('new_content'),
            diff=file_change.get('diff')
        )
        
        # Save to database
        phase5_db.save_run_report(report)
        
        return {
            'success': True,
            'message': 'File change added successfully'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{run_id}/log")
async def add_log(run_id: str, log: Dict[str, Any]):
    """Add a log entry to the report"""
    
    try:
        report = phase5_report_manager.get_report(run_id)
        
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        report.add_log(
            level=log.get('level', 'info'),
            message=log.get('message', ''),
            context=log.get('context')
        )
        
        # Save to database periodically (not on every log to reduce DB load)
        # For now, we'll save it
        phase5_db.save_run_report(report)
        
        return {
            'success': True,
            'message': 'Log added successfully'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{run_id}/complete")
async def complete_report(run_id: str, completion: Dict[str, Any]):
    """Mark report as complete"""
    
    try:
        report = phase5_report_manager.get_report(run_id)
        
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        report.complete(
            status=completion.get('status', 'completed'),
            outcome_summary=completion.get('outcome_summary', '')
        )
        
        # Save to database
        success = phase5_db.save_run_report(report)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to save completed report")
        
        return {
            'success': True,
            'message': 'Report completed successfully',
            'report': report.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{run_id}/summary")
async def get_report_summary(run_id: str):
    """Get run report summary (lightweight version)"""
    
    report = phase5_report_manager.get_report(run_id)
    
    if not report:
        # Try database
        db_report = phase5_db.get_run_report(run_id)
        if not db_report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        return {
            'success': True,
            'summary': {
                'run_id': db_report['run_id'],
                'status': db_report['status'],
                'deploy_status': db_report.get('deploy_status'),
                'success': db_report.get('success'),
                'duration_seconds': db_report.get('duration_seconds'),
                'files_changed': len(db_report.get('files_changed', [])),
                'decisions_made': len(db_report.get('decisions', [])),
                'retry_attempts': db_report.get('retry_attempts', 0),
                'timestamp': str(db_report.get('timestamp'))
            }
        }
    
    return {
        'success': True,
        'summary': {
            'run_id': report.run_id,
            'status': report.status,
            'deploy_status': report.deploy_status,
            'success': report.success,
            'duration_seconds': report.duration_seconds,
            'files_changed': len(report.files_changed),
            'decisions_made': len(report.decisions),
            'retry_attempts': report.retry_attempts,
            'timestamp': str(report.timestamp)
        }
    }
