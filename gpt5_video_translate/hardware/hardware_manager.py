"""
Hardware Manager for CPU/GPU/Hybrid Processing
"""
import os
import psutil
import torch
import logging
from typing import Dict, List, Optional, Literal
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class ProcessingMode(Enum):
    CPU = "cpu"
    GPU = "gpu"
    HYBRID = "hybrid"

@dataclass
class HardwareInfo:
    cpu_count: int
    cpu_percent: float
    memory_total: int
    memory_available: int
    gpu_available: bool
    gpu_count: int
    gpu_memory: Optional[List[int]] = None

@dataclass
class TaskInfo:
    task_id: str
    task_type: str
    priority: int
    estimated_memory: int
    estimated_time: float
    requires_gpu: bool

class HardwareManager:
    """Manages hardware resources and task distribution"""
    
    def __init__(self):
        self.mode = ProcessingMode.CPU
        self.hardware_info = self._get_hardware_info()
        self.task_queue = []
        self.running_tasks = {}
        self.gpu_tasks = []
        self.cpu_tasks = []
        
    def _get_hardware_info(self) -> HardwareInfo:
        """Get current hardware information"""
        cpu_count = psutil.cpu_count()
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        # Check GPU availability 
        gpu_available = torch.cuda.is_available()
        gpu_count = torch.cuda.device_count() if gpu_available else 0
        gpu_memory = []
        
        if gpu_available:
            for i in range(gpu_count):
                try:
                    gpu_memory.append(torch.cuda.get_device_properties(i).total_memory)
                except Exception:
                    gpu_memory.append(0)
        
        return HardwareInfo(
            cpu_count=cpu_count,
            cpu_percent=cpu_percent,
            memory_total=memory.total,
            memory_available=memory.available,
            gpu_available=gpu_available,
            gpu_count=gpu_count,
            gpu_memory=gpu_memory
        )
    
    def set_processing_mode(self, mode: ProcessingMode):
        """Set processing mode"""
        self.mode = mode
        logger.info(f"Processing mode set to: {mode.value}")
    
    def get_optimal_mode(self) -> ProcessingMode:
        """Determine optimal processing mode based on hardware"""
        if self.hardware_info.gpu_available and self.hardware_info.gpu_count > 0:
            if self.hardware_info.cpu_count >= 8:
                return ProcessingMode.HYBRID
            else:
                return ProcessingMode.GPU
        return ProcessingMode.CPU
    
    def add_task(self, task: TaskInfo):
        """Add task to queue"""
        self.task_queue.append(task)
        self._sort_tasks()
        logger.info(f"Added task {task.task_id} to queue")
    
    def _sort_tasks(self):
        """Sort tasks by priority and requirements"""
        self.task_queue.sort(key=lambda x: (x.priority, x.requires_gpu), reverse=True)
    
    def get_next_task(self) -> Optional[TaskInfo]:
        """Get next task based on current mode and resources"""
        if not self.task_queue:
            return None
        
        if self.mode == ProcessingMode.CPU:
            # Find CPU task
            for task in self.task_queue:
                if not task.requires_gpu:
                    self.task_queue.remove(task)
                    return task
        
        elif self.mode == ProcessingMode.GPU:
            # Find GPU task
            for task in self.task_queue:
                if task.requires_gpu:
                    self.task_queue.remove(task)
                    return task
        
        elif self.mode == ProcessingMode.HYBRID:
            # Balance between CPU and GPU
            cpu_tasks = [t for t in self.task_queue if not t.requires_gpu]
            gpu_tasks = [t for t in self.task_queue if t.requires_gpu]
            
            if len(cpu_tasks) > len(gpu_tasks):
                task = cpu_tasks[0]
            else:
                task = gpu_tasks[0] if gpu_tasks else cpu_tasks[0]
            
            self.task_queue.remove(task)
            return task
        
        return None
    
    def can_process_task(self, task: TaskInfo) -> bool:
        """Check if system can process the task"""
        available_memory = self.hardware_info.memory_available
        
        if task.estimated_memory > available_memory:
            return False
        
        if task.requires_gpu and not self.hardware_info.gpu_available:
            return False
        
        return True
    
    def get_resource_usage(self) -> Dict:
        """Get current resource usage"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        gpu_usage = {}
        if self.hardware_info.gpu_available:
            for i in range(self.hardware_info.gpu_count):
                try:
                    gpu_usage[f"gpu_{i}"] = {
                        "memory_used": torch.cuda.memory_allocated(i),
                        "memory_total": torch.cuda.get_device_properties(i).total_memory,
                        "memory_cached": torch.cuda.memory_reserved(i),
                        "name": torch.cuda.get_device_name(i)
                    }
                except Exception:
                    gpu_usage[f"gpu_{i}"] = {"error": "Unable to get GPU info"}
        
        return {
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_available": memory.available,
            "gpu_usage": gpu_usage,
            "queue_length": len(self.task_queue),
            "running_tasks": len(self.running_tasks)
        }
    
    def optimize_for_task_type(self, task_type: str) -> ProcessingMode:
        """Optimize processing mode for specific task type"""
        task_optimizations = {
            "asr": ProcessingMode.GPU if self.hardware_info.gpu_available else ProcessingMode.CPU,
            "translation": ProcessingMode.CPU,  # Translation is usually CPU-friendly
            "tts": ProcessingMode.GPU if self.hardware_info.gpu_available else ProcessingMode.CPU,
            "diarization": ProcessingMode.GPU if self.hardware_info.gpu_available else ProcessingMode.CPU,
            "voice_matching": ProcessingMode.CPU,  # Voice matching is lightweight
            "audio_processing": ProcessingMode.CPU  # Audio processing is CPU-friendly
        }
        
        return task_optimizations.get(task_type, ProcessingMode.CPU)
    
    def get_recommended_settings(self) -> Dict:
        """Get recommended settings based on hardware"""
        recommendations = {
            "processing_mode": self.get_optimal_mode().value,
            "max_concurrent_tasks": min(self.hardware_info.cpu_count, 4),
            "memory_limit": int(self.hardware_info.memory_total * 0.8),
            "gpu_memory_fraction": 0.9 if self.hardware_info.gpu_available else 0.0,
            "batch_size": {
                "asr": 4 if self.hardware_info.gpu_available else 1,
                "translation": 8,
                "tts": 2 if self.hardware_info.gpu_available else 1
            }
        }
        
        return recommendations

# Global hardware manager instance
hardware_manager = HardwareManager()
