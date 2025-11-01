
"""Log Streamer - Stream logs from preview instances in real-time"""

import asyncio
import logging
from typing import Optional, Callable, AsyncIterator
from datetime import datetime

from .preview_manager import PreviewManager, PreviewStatus

logger = logging.getLogger(__name__)


class LogStreamer:
    """Streams logs from preview instances"""
    
    def __init__(self, preview_manager: PreviewManager):
        """
        Initialize log streamer
        
        Args:
            preview_manager: Preview manager instance
        """
        self.manager = preview_manager
        self.active_streams = {}  # instance_id -> task
    
    async def stream_logs(
        self,
        instance_id: str,
        callback: Optional[Callable] = None,
        follow: bool = True
    ) -> AsyncIterator[str]:
        """
        Stream logs from a preview instance
        
        Args:
            instance_id: Preview instance ID
            callback: Optional callback function for each log line
            follow: If True, keep streaming new logs
            
        Yields:
            Log lines
        """
        instance = self.manager.get_instance(instance_id)
        if not instance:
            logger.error(f"Instance {instance_id} not found")
            return
        
        if not instance.container_id:
            logger.error(f"Instance {instance_id} has no container")
            return
        
        try:
            # Start docker logs process
            cmd = ["docker", "logs"]
            if follow:
                cmd.append("-f")
            cmd.extend(["--tail", "100", instance.container_id])
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT
            )
            
            # Stream logs
            while True:
                try:
                    line = await asyncio.wait_for(
                        process.stdout.readline(),
                        timeout=1.0
                    )
                    
                    if not line:
                        # EOF
                        break
                    
                    log_line = line.decode('utf-8', errors='replace').rstrip()
                    
                    if callback:
                        await callback(log_line)
                    
                    yield log_line
                
                except asyncio.TimeoutError:
                    if not follow:
                        break
                    
                    # Check if container still running
                    if instance.status != PreviewStatus.RUNNING:
                        break
                    
                    continue
        
        except Exception as e:
            logger.error(f"Error streaming logs for {instance_id}: {e}")
        
        finally:
            if process:
                try:
                    process.kill()
                    await process.wait()
                except:
                    pass
    
    async def get_recent_logs(self, instance_id: str, lines: int = 100) -> list:
        """
        Get recent logs from an instance
        
        Args:
            instance_id: Preview instance ID
            lines: Number of recent lines to retrieve
            
        Returns:
            List of log lines
        """
        logs = await self.manager.get_logs(instance_id, tail=lines)
        return logs
    
    async def start_streaming(
        self,
        instance_id: str,
        callback: Callable
    ) -> bool:
        """
        Start streaming logs in background
        
        Args:
            instance_id: Preview instance ID
            callback: Callback for each log line
            
        Returns:
            True if started successfully
        """
        if instance_id in self.active_streams:
            logger.warning(f"Stream already active for {instance_id}")
            return False
        
        async def stream_task():
            async for log_line in self.stream_logs(instance_id, callback, follow=True):
                pass
        
        task = asyncio.create_task(stream_task())
        self.active_streams[instance_id] = task
        
        logger.info(f"Started log streaming for {instance_id}")
        return True
    
    async def stop_streaming(self, instance_id: str) -> bool:
        """
        Stop streaming logs
        
        Args:
            instance_id: Preview instance ID
            
        Returns:
            True if stopped successfully
        """
        task = self.active_streams.get(instance_id)
        if not task:
            return False
        
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        
        del self.active_streams[instance_id]
        
        logger.info(f"Stopped log streaming for {instance_id}")
        return True
    
    def is_streaming(self, instance_id: str) -> bool:
        """Check if logs are being streamed for an instance"""
        return instance_id in self.active_streams
    
    async def cleanup(self):
        """Stop all active streams"""
        for instance_id in list(self.active_streams.keys()):
            await self.stop_streaming(instance_id)
