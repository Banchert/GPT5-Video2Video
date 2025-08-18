"""Background tasks for cleanup and maintenance"""
import asyncio
import time
import shutil
from pathlib import Path
from typing import Dict, Any, Optional
import json
import logging

logger = logging.getLogger(__name__)


class BackgroundTaskManager:
    """Manages background tasks like cleanup, monitoring, etc."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {
            "temp_cleanup_interval": 300,  # 5 minutes
            "stats_report_interval": 3600,  # 60 minutes (changed from 10 minutes)
            "max_temp_age_hours": 24,      # 24 hours
            "max_temp_size_gb": 5          # 5GB
        }
        
        self.cleanup_task = None
        self.stats_task = None
        self.running = False
        self.first_run_completed = False
        
    async def start(self):
        """Start background tasks"""
        if self.running:
            return
        
        self.running = True
        logger.info("🚀 Starting background tasks...")
        
        # Start cleanup task
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        # Start stats reporting task
        self.stats_task = asyncio.create_task(self._stats_loop())
        
    async def stop(self):
        """Stop background tasks"""
        if not self.running:
            return
        
        self.running = False
        logger.info("🛑 Stopping background tasks...")
        
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        if self.stats_task:
            self.stats_task.cancel()
            try:
                await self.stats_task
            except asyncio.CancelledError:
                pass
    
    async def _cleanup_loop(self):
        """Periodic cleanup of temporary files"""
        while self.running:
            try:
                await self._perform_cleanup()
                await asyncio.sleep(self.config["temp_cleanup_interval"])
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def _stats_loop(self):
        """Periodic stats reporting"""
        # First wait a bit to let system initialize
        await asyncio.sleep(30)
        
        while self.running:
            try:
                await self._report_stats()
                
                # Skip first warning after initialization
                if not self.first_run_completed:
                    self.first_run_completed = True
                
                await asyncio.sleep(self.config["stats_report_interval"])
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in stats loop: {e}")
                await asyncio.sleep(60)
    
    async def _perform_cleanup(self):
        """Perform cleanup of temporary files"""
        temp_dirs = [
            Path(".temp"),
            Path("outputs") / "temp",
            Path("/tmp") / "tts_temp" if Path("/tmp").exists() else None
        ]
        
        cleaned_files = 0
        freed_space = 0
        
        for temp_dir in temp_dirs:
            if not temp_dir or not temp_dir.exists():
                continue
            
            try:
                result = await self._cleanup_directory(temp_dir)
                cleaned_files += result["files"]
                freed_space += result["space"]
            except Exception as e:
                logger.error(f"Failed to cleanup {temp_dir}: {e}")
        
        if cleaned_files > 0:
            freed_mb = freed_space / (1024 * 1024)
            logger.info(f"🧹 Cleanup: Removed {cleaned_files} files, freed {freed_mb:.1f}MB")
    
    async def _cleanup_directory(self, directory: Path) -> Dict[str, int]:
        """Clean up a specific directory"""
        now = time.time()
        max_age_seconds = self.config["max_temp_age_hours"] * 3600
        
        cleaned_files = 0
        freed_space = 0
        
        for file_path in directory.rglob("*"):
            if not file_path.is_file():
                continue
            
            try:
                # Check file age
                file_age = now - file_path.stat().st_mtime
                if file_age > max_age_seconds:
                    file_size = file_path.stat().st_size
                    file_path.unlink()
                    cleaned_files += 1
                    freed_space += file_size
                    
            except Exception as e:
                logger.warning(f"Failed to remove {file_path}: {e}")
        
        # Clean up empty directories
        try:
            for dir_path in directory.rglob("*"):
                if dir_path.is_dir() and not any(dir_path.iterdir()):
                    dir_path.rmdir()
        except Exception as e:
            logger.warning(f"Failed to remove empty directories: {e}")
        
        return {"files": cleaned_files, "space": freed_space}
    
    async def _report_stats(self):
        """Report system statistics"""
        try:
            # Get rate limiter stats if available
            from ..tts.cooperative_rate_limiter import get_rate_limiter
            rate_limiter = get_rate_limiter()
            stats = rate_limiter.get_performance_stats()
            
            # Report key metrics
            logger.info("📊 System Stats:")
            logger.info(f"  TTS Success Rate: {stats['success_rate']:.2%}")
            logger.info(f"  Active Requests: {stats['active_requests']}")
            logger.info(f"  Average Response Time: {stats['average_response_time']:.2f}s")
            
            # Check for concerning metrics - only log warnings after initial run
            if stats['success_rate'] < 0.8 and self.first_run_completed:
                logger.warning(f"⚠️ Low TTS success rate: {stats['success_rate']:.2%}")
            
            if stats['consecutive_failures'] > 5 and self.first_run_completed:
                logger.warning(f"⚠️ High consecutive failures: {stats['consecutive_failures']}")
            
        except Exception as e:
            logger.error(f"Failed to report stats: {e}")
    
    def schedule_cleanup(self, file_path: str, delay_seconds: int = 300):
        """Schedule a specific file for cleanup after delay"""
        async def delayed_cleanup():
            await asyncio.sleep(delay_seconds)
            try:
                path = Path(file_path)
                if path.exists():
                    if path.is_file():
                        path.unlink()
                    elif path.is_dir():
                        shutil.rmtree(path)
                    logger.info(f"🗑️ Scheduled cleanup completed: {file_path}")
            except Exception as e:
                logger.error(f"Scheduled cleanup failed for {file_path}: {e}")
        
        if self.running:
            try:
                # Check if there's a running event loop
                loop = asyncio.get_running_loop()
                loop.create_task(delayed_cleanup())
            except RuntimeError:
                # No running event loop, create a new one
                logger.warning(f"No running event loop for cleanup task, skipping cleanup for {file_path}")
                # Alternative: schedule cleanup using a different method or just log it
                pass


# Global instance
_background_manager: Optional[BackgroundTaskManager] = None


def get_background_manager(config: Dict[str, Any] = None) -> BackgroundTaskManager:
    """Get or create global background task manager"""
    global _background_manager
    
    if _background_manager is None:
        _background_manager = BackgroundTaskManager(config)
    
    return _background_manager


async def initialize_background_tasks(config: Dict[str, Any] = None):
    """Initialize and start background tasks"""
    manager = get_background_manager(config)
    await manager.start()
    return manager


async def cleanup_background_tasks():
    """Stop and cleanup background tasks"""
    global _background_manager
    
    if _background_manager:
        await _background_manager.stop()
        _background_manager = None


# Convenience functions for FastAPI background tasks
def schedule_file_cleanup(file_path: str, delay_seconds: int = 300):
    """Schedule a file for cleanup (can be used with FastAPI BackgroundTasks)"""
    manager = get_background_manager()
    manager.schedule_cleanup(file_path, delay_seconds)


async def cleanup_temp_files():
    """One-time cleanup of temp files (can be used with FastAPI BackgroundTasks)"""
    manager = get_background_manager()
    await manager._perform_cleanup()


if __name__ == "__main__":
    # Test the background task manager
    async def test_background_tasks():
        print("🧪 Testing background task manager...")
        
        # Create some test files
        test_dir = Path(".temp/test_cleanup")
        test_dir.mkdir(parents=True, exist_ok=True)
        
        for i in range(5):
            test_file = test_dir / f"test_{i}.txt"
            test_file.write_text(f"Test file {i}")
        
        # Start background tasks
        manager = await initialize_background_tasks({
            "temp_cleanup_interval": 5,  # 5 seconds for testing
            "stats_report_interval": 10,
            "max_temp_age_hours": 0.001   # Very short for testing
        })
        
        # Wait for cleanup
        await asyncio.sleep(15)
        
        # Stop tasks
        await cleanup_background_tasks()
        
        print("✅ Background task test completed")
    
    asyncio.run(test_background_tasks())
