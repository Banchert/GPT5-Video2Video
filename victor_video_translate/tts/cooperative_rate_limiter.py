"""Cooperative Rate Limiter using Semaphores and Resource Management"""
import asyncio
import time
import json
from pathlib import Path
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager


class CooperativeRateLimiter:
    """
    Cooperative rate limiter that uses semaphores and resource management
    instead of hard rate limits
    """
    
    def __init__(self, config_path: str = None):
        if config_path and Path(config_path).exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            # Default configuration
            config = {
                "tts_max_concurrent": 2,
                "max_workers": 1,
                "rate_limiting": {
                    "use_cooperative": True,
                    "semaphore_based": True,
                    "adaptive_delays": True,
                    "failure_backoff": True
                },
                "edge_tts_limits": {
                    "request_timeout": 30,
                    "retry_delays": [2, 5, 10],
                    "max_retries": 3
                }
            }
        
        self.config = config
        self.rate_config = config.get("rate_limiting", {})
        
        # Semaphore for concurrent control
        max_concurrent = config.get("tts_max_concurrent", 2)
        self.semaphore = asyncio.Semaphore(max_concurrent)
        
        # Statistics tracking
        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "active_requests": 0,
            "average_response_time": 0.0,
            "last_request_time": 0,
            "consecutive_failures": 0
        }
        
        # Adaptive delays
        self.base_delay = 0.1  # 100ms base delay
        self.adaptive_delay = self.base_delay
        self.max_adaptive_delay = 5.0  # 5 seconds max
        
        # Failure backoff
        self.failure_backoff_multiplier = 1.5
        self.max_failure_backoff = 30.0  # 30 seconds max
        
    @asynccontextmanager
    async def acquire(self, operation_id: str = None):
        """
        Acquire a slot for TTS processing with cooperative rate limiting
        """
        # Apply adaptive delay before acquiring semaphore
        if self.rate_config.get("adaptive_delays", True):
            await self._apply_adaptive_delay()
        
        # Apply failure backoff if needed
        if self.rate_config.get("failure_backoff", True):
            await self._apply_failure_backoff()
        
        # Acquire semaphore slot
        async with self.semaphore:
            self.stats["active_requests"] += 1
            start_time = time.time()
            
            try:
                yield self
                
                # Record success
                self.stats["successful_requests"] += 1
                self.stats["consecutive_failures"] = 0
                self._adjust_adaptive_delay(success=True)
                
            except Exception as e:
                # Record failure
                self.stats["failed_requests"] += 1
                self.stats["consecutive_failures"] += 1
                self._adjust_adaptive_delay(success=False)
                raise
                
            finally:
                # Update statistics
                end_time = time.time()
                response_time = end_time - start_time
                self._update_response_time(response_time)
                
                self.stats["active_requests"] -= 1
                self.stats["total_requests"] += 1
                self.stats["last_request_time"] = end_time
    
    async def _apply_adaptive_delay(self):
        """Apply adaptive delay based on system performance"""
        if self.adaptive_delay > self.base_delay:
            print(f"🔄 Adaptive delay: {self.adaptive_delay:.2f}s")
            await asyncio.sleep(self.adaptive_delay)
    
    async def _apply_failure_backoff(self):
        """Apply exponential backoff after consecutive failures"""
        if self.stats["consecutive_failures"] > 0:
            backoff_delay = min(
                self.base_delay * (self.failure_backoff_multiplier ** self.stats["consecutive_failures"]),
                self.max_failure_backoff
            )
            print(f"⏳ Failure backoff: {backoff_delay:.2f}s (failures: {self.stats['consecutive_failures']})")
            await asyncio.sleep(backoff_delay)
    
    def _adjust_adaptive_delay(self, success: bool):
        """Adjust adaptive delay based on success/failure"""
        if success:
            # Gradually reduce delay on success
            self.adaptive_delay = max(
                self.base_delay,
                self.adaptive_delay * 0.9
            )
        else:
            # Increase delay on failure
            self.adaptive_delay = min(
                self.max_adaptive_delay,
                self.adaptive_delay * 1.2
            )
    
    def _update_response_time(self, response_time: float):
        """Update running average of response times"""
        if self.stats["average_response_time"] == 0:
            self.stats["average_response_time"] = response_time
        else:
            # Exponential moving average
            alpha = 0.1
            self.stats["average_response_time"] = (
                alpha * response_time + 
                (1 - alpha) * self.stats["average_response_time"]
            )
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get current performance statistics"""
        total_requests = max(1, self.stats["total_requests"])
        success_rate = self.stats["successful_requests"] / total_requests
        
        return {
            **self.stats,
            "success_rate": success_rate,
            "failure_rate": self.stats["failed_requests"] / total_requests,
            "current_adaptive_delay": self.adaptive_delay,
            "semaphore_available": self.semaphore._value,
            "semaphore_locked": self.semaphore.locked()
        }
    
    def should_process_batch(self, batch_size: int) -> bool:
        """Determine if a batch should be processed based on current load"""
        available_slots = self.semaphore._value
        active_requests = self.stats["active_requests"]
        
        # Don't start large batches if system is under stress
        if self.stats["consecutive_failures"] > 3:
            return batch_size <= 1
        
        # Conservative approach if many active requests
        if active_requests > self.config.get("tts_max_concurrent", 2) * 0.7:
            return batch_size <= available_slots
        
        return True
    
    def reset_stats(self):
        """Reset statistics (useful for testing or long-running processes)"""
        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "active_requests": 0,
            "average_response_time": 0.0,
            "last_request_time": 0,
            "consecutive_failures": 0
        }
        self.adaptive_delay = self.base_delay


# Global instance for the application
_global_rate_limiter: Optional[CooperativeRateLimiter] = None


def get_rate_limiter(config_path: str = None) -> CooperativeRateLimiter:
    """Get or create the global rate limiter instance"""
    global _global_rate_limiter
    
    if _global_rate_limiter is None:
        _global_rate_limiter = CooperativeRateLimiter(config_path)
    
    return _global_rate_limiter


async def test_rate_limiter():
    """Test the cooperative rate limiter"""
    limiter = CooperativeRateLimiter()
    
    async def mock_tts_request(request_id: int):
        async with limiter.acquire(f"request_{request_id}"):
            # Simulate TTS processing
            processing_time = 0.5 + (request_id % 3) * 0.2  # Variable processing time
            await asyncio.sleep(processing_time)
            
            # Simulate occasional failures
            if request_id % 7 == 0:  # Fail every 7th request
                raise Exception(f"Mock failure for request {request_id}")
            
            print(f"✅ Request {request_id} completed in {processing_time:.2f}s")
    
    # Test with multiple concurrent requests
    print("🧪 Testing Cooperative Rate Limiter...")
    tasks = [mock_tts_request(i) for i in range(20)]
    
    try:
        await asyncio.gather(*tasks, return_exceptions=True)
    except Exception as e:
        print(f"Some requests failed (expected): {e}")
    
    # Print final statistics
    stats = limiter.get_performance_stats()
    print("\n📊 Final Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(test_rate_limiter())
