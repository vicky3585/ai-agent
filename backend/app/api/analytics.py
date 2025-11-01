"""Analytics API Endpoints - Phase 6"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

from app.analytics.analytics_tracker import analytics_tracker

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


class AnalyticsRecord(BaseModel):
    """Analytics record model"""
    run_id: str
    timestamp: datetime
    status: str
    build_time: Optional[float] = None
    test_pass_rate: Optional[float] = None
    retry_count: int = 0
    token_usage: int = 0
    avg_latency: Optional[float] = None
    steps_completed: int = 0
    metadata: Optional[Dict[str, Any]] = None


class AggregateStats(BaseModel):
    """Aggregate statistics model"""
    total_runs: int
    successful_runs: int
    success_rate: float
    avg_build_time: Optional[float]
    avg_test_pass_rate: Optional[float]
    total_tokens: int
    avg_tokens_per_run: Optional[float]
    avg_latency_overall: Optional[float]
    avg_retries: Optional[float]


@router.get("/runs")
async def get_analytics_runs(
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    status: Optional[str] = Query(None, description="Filter by status (success/failure)"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of records")
) -> List[Dict[str, Any]]:
    """
    Get analytics data for agent runs
    
    Query Parameters:
        - start_date: Filter runs after this date (ISO format)
        - end_date: Filter runs before this date (ISO format)
        - status: Filter by status (success/failure)
        - limit: Maximum number of records to return (1-500)
        
    Returns:
        List of analytics records
    """
    try:
        # Parse dates if provided
        start_dt = datetime.fromisoformat(start_date) if start_date else None
        end_dt = datetime.fromisoformat(end_date) if end_date else None
        
        # Get analytics data
        runs = analytics_tracker.get_analytics(
            start_date=start_dt,
            end_date=end_dt,
            status=status,
            limit=limit
        )
        
        return runs
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")


@router.get("/stats")
async def get_aggregate_stats(
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
) -> AggregateStats:
    """
    Get aggregate statistics for agent runs
    
    Query Parameters:
        - start_date: Calculate stats from this date (ISO format)
        - end_date: Calculate stats until this date (ISO format)
        
    Returns:
        Aggregate statistics including success rate, avg build time, etc.
    """
    try:
        # Parse dates if provided
        start_dt = datetime.fromisoformat(start_date) if start_date else None
        end_dt = datetime.fromisoformat(end_date) if end_date else None
        
        # Get aggregate stats
        stats = analytics_tracker.get_aggregate_stats(
            start_date=start_dt,
            end_date=end_dt
        )
        
        # Return with defaults if no data
        if not stats:
            return AggregateStats(
                total_runs=0,
                successful_runs=0,
                success_rate=0.0,
                avg_build_time=None,
                avg_test_pass_rate=None,
                total_tokens=0,
                avg_tokens_per_run=None,
                avg_latency_overall=None,
                avg_retries=None
            )
        
        return AggregateStats(**stats)
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


@router.get("/stats/recent")
async def get_recent_stats(
    days: int = Query(7, ge=1, le=90, description="Number of recent days")
) -> AggregateStats:
    """
    Get aggregate statistics for recent days
    
    Query Parameters:
        - days: Number of recent days to include (1-90, default: 7)
        
    Returns:
        Aggregate statistics for the specified time period
    """
    try:
        start_date = datetime.utcnow() - timedelta(days=days)
        
        stats = analytics_tracker.get_aggregate_stats(start_date=start_date)
        
        if not stats:
            return AggregateStats(
                total_runs=0,
                successful_runs=0,
                success_rate=0.0,
                avg_build_time=None,
                avg_test_pass_rate=None,
                total_tokens=0,
                avg_tokens_per_run=None,
                avg_latency_overall=None,
                avg_retries=None
            )
        
        return AggregateStats(**stats)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recent stats: {str(e)}")


@router.get("/timeline")
async def get_analytics_timeline(
    days: int = Query(30, ge=1, le=90, description="Number of days"),
    group_by: str = Query("day", description="Group by: day, week")
) -> List[Dict[str, Any]]:
    """
    Get analytics timeline data for charts
    
    Query Parameters:
        - days: Number of days to include (1-90)
        - group_by: Grouping granularity (day/week)
        
    Returns:
        Timeline data suitable for charting
    """
    try:
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get all runs in the time period
        runs = analytics_tracker.get_analytics(
            start_date=start_date,
            limit=1000
        )
        
        # Group by date
        timeline = {}
        for run in runs:
            date_key = run['timestamp'].date().isoformat()
            
            if date_key not in timeline:
                timeline[date_key] = {
                    'date': date_key,
                    'total_runs': 0,
                    'successful_runs': 0,
                    'failed_runs': 0,
                    'total_tokens': 0,
                    'avg_build_time': []
                }
            
            timeline[date_key]['total_runs'] += 1
            if run['status'] == 'success':
                timeline[date_key]['successful_runs'] += 1
            else:
                timeline[date_key]['failed_runs'] += 1
            
            if run.get('token_usage'):
                timeline[date_key]['total_tokens'] += run['token_usage']
            
            if run.get('build_time'):
                timeline[date_key]['avg_build_time'].append(run['build_time'])
        
        # Calculate averages
        for date_key in timeline:
            if timeline[date_key]['avg_build_time']:
                timeline[date_key]['avg_build_time'] = sum(timeline[date_key]['avg_build_time']) / len(timeline[date_key]['avg_build_time'])
            else:
                timeline[date_key]['avg_build_time'] = None
            
            # Calculate success rate
            if timeline[date_key]['total_runs'] > 0:
                timeline[date_key]['success_rate'] = (timeline[date_key]['successful_runs'] / timeline[date_key]['total_runs']) * 100
            else:
                timeline[date_key]['success_rate'] = 0
        
        # Sort by date
        result = sorted(timeline.values(), key=lambda x: x['date'])
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get timeline: {str(e)}")


@router.delete("/prune")
async def prune_old_analytics(
    days: int = Query(30, ge=7, le=365, description="Keep data newer than this many days")
) -> Dict[str, Any]:
    """
    Delete analytics data older than specified days
    
    Query Parameters:
        - days: Keep data newer than this many days (7-365, default: 30)
        
    Returns:
        Number of records deleted
    """
    try:
        deleted_count = analytics_tracker.prune_old_data(days=days)
        
        return {
            "success": True,
            "deleted_count": deleted_count,
            "message": f"Deleted {deleted_count} records older than {days} days"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to prune data: {str(e)}")
