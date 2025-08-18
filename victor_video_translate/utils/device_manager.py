"""
Device Manager for CPU/GPU compute mode selection
Handles device detection and model placement optimization
"""

import torch
import platform
import subprocess
from typing import Literal, Dict, Any
from ..utils.logger import get_logger

logger = get_logger(__name__)

DeviceMode = Literal["auto", "cpu", "gpu"]

class DeviceManager:
    """Manages compute device selection and optimization"""
    
    def __init__(self):
        self.available_devices = self._detect_devices()
        self.current_device = "cpu"
        self.device_info = self._get_device_info()
        
    def _detect_devices(self) -> Dict[str, bool]:
        """Detect available compute devices with detailed scanning"""
        devices = {
            "cpu": True,  # Always available
            "cuda": False,
            "rocm": False,
            "mps": False  # Apple Silicon
        }
        
        try:
            # Check CUDA with detailed info
            if torch.cuda.is_available():
                devices["cuda"] = True
                device_count = torch.cuda.device_count()
                logger.info(f"CUDA detected: {device_count} device(s)")
                for i in range(device_count):
                    gpu_name = torch.cuda.get_device_name(i)
                    memory_gb = torch.cuda.get_device_properties(i).total_memory / 1e9
                    logger.info(f"  GPU {i}: {gpu_name} ({memory_gb:.1f} GB)")
            
            # Check MPS (Apple Silicon)
            if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                devices["mps"] = True
                logger.info("Apple MPS detected")
                
            # Check ROCm (AMD)
            try:
                import torch_directml
                devices["rocm"] = True
                logger.info("ROCm/DirectML detected")
            except ImportError:
                pass
                
        except Exception as e:
            logger.warning(f"Device detection error: {e}")
            
        return devices
    
    def _get_device_info(self) -> Dict[str, Any]:
        """Get detailed device information with comprehensive GPU scanning"""
        info = {
            "cpu": {
                "name": platform.processor() or f"{platform.machine()} CPU",
                "cores": torch.get_num_threads(),
                "available": True,
                "type": "CPU"
            }
        }
        
        # CUDA info with multiple GPU support
        if self.available_devices["cuda"]:
            try:
                cuda_devices = []
                device_count = torch.cuda.device_count()
                
                for i in range(device_count):
                    props = torch.cuda.get_device_properties(i)
                    cuda_device = {
                        "id": i,
                        "name": torch.cuda.get_device_name(i),
                        "memory": f"{props.total_memory / 1e9:.1f} GB",
                        "compute_capability": f"{props.major}.{props.minor}",
                        "multiprocessors": props.multi_processor_count,
                        "available": True,
                        "type": "NVIDIA GPU"
                    }
                    cuda_devices.append(cuda_device)
                
                info["cuda"] = {
                    "devices": cuda_devices,
                    "count": device_count,
                    "driver_version": torch.version.cuda,
                    "available": True
                }
            except Exception as e:
                logger.warning(f"CUDA info error: {e}")
        
        # MPS info
        if self.available_devices["mps"]:
            info["mps"] = {
                "name": "Apple Silicon GPU",
                "available": True,
                "type": "Apple GPU"
            }
        
        # ROCm info
        if self.available_devices["rocm"]:
            info["rocm"] = {
                "name": "AMD GPU (ROCm)",
                "available": True,
                "type": "AMD GPU"
            }
            
        return info
    
    def get_optimal_device(self, mode: DeviceMode = "auto", task: str = "general", gpu_id: int = 0) -> str:
        """Get optimal device for specific task with manual GPU selection"""
        
        if mode == "cpu":
            self.current_device = "cpu"
            logger.info("Manual CPU selection - using CPU for processing")
            return "cpu"
        
        if mode == "gpu":
            # Manual GPU selection with specific GPU ID support
            if self.available_devices["cuda"]:
                device_count = torch.cuda.device_count()
                if gpu_id < device_count:
                    self.current_device = f"cuda:{gpu_id}"
                    gpu_name = torch.cuda.get_device_name(gpu_id)
                    logger.info(f"Manual GPU selection - using GPU {gpu_id}: {gpu_name}")
                    return f"cuda:{gpu_id}"
                else:
                    logger.warning(f"GPU {gpu_id} not available, using GPU 0")
                    self.current_device = "cuda:0"
                    return "cuda:0"
            elif self.available_devices["mps"]:
                self.current_device = "mps"
                logger.info("Manual GPU selection - using Apple MPS")
                return "mps"
            elif self.available_devices["rocm"]:
                self.current_device = "cuda"  # ROCm uses cuda syntax
                logger.info("Manual GPU selection - using AMD ROCm")
                return "cuda"
            else:
                logger.warning("GPU requested but not available, falling back to CPU")
                self.current_device = "cpu"
                return "cpu"
        
        # Auto mode - intelligent selection based on task
        if mode == "auto":
            return self._auto_select_device(task)
            
        return "cpu"
    
    def _auto_select_device(self, task: str) -> str:
        """
        Automatically select the best device for the task with a GPU-first approach.
        """
        
        # Check for available GPU
        has_cuda = self.available_devices.get("cuda", False)
        has_mps = self.available_devices.get("mps", False)
        has_gpu = has_cuda or has_mps

        if not has_gpu:
            self.current_device = "cpu"
            return "cpu"

        # Task-specific preferences
        cpu_preferred_tasks = [
            "ffmpeg", "audio_processing", 
            "file_io", "lightweight"
        ]
        
        task_lower = task.lower()

        # If task is explicitly CPU-preferred, use CPU
        if any(cpu_task in task_lower for cpu_task in cpu_preferred_tasks):
            self.current_device = "cpu"
            return "cpu"

        # Otherwise, default to GPU
        if has_cuda:
            self.current_device = "cuda"
            return "cuda"
        if has_mps:
            self.current_device = "mps"
            return "mps"
        
        # Fallback just in case
        self.current_device = "cpu"
        return "cpu"
    
    def get_device_status(self) -> Dict[str, Any]:
        """Get current device status and capabilities with detailed GPU info"""
        status = {
            "current_device": self.current_device,
            "available_devices": self.available_devices,
            "device_info": self.device_info,
            "recommendations": self._get_recommendations(),
            "gpu_list": self._get_gpu_list()
        }
        
        # Add memory info if using GPU
        if "cuda" in self.current_device:
            try:
                gpu_id = 0
                if ":" in self.current_device:
                    gpu_id = int(self.current_device.split(":")[1])
                
                memory_allocated = torch.cuda.memory_allocated(gpu_id) / 1e9
                memory_reserved = torch.cuda.memory_reserved(gpu_id) / 1e9
                memory_total = torch.cuda.get_device_properties(gpu_id).total_memory / 1e9
                
                status["memory_usage"] = {
                    "allocated": f"{memory_allocated:.1f} GB",
                    "reserved": f"{memory_reserved:.1f} GB",
                    "total": f"{memory_total:.1f} GB",
                    "free": f"{memory_total - memory_reserved:.1f} GB",
                    "usage_percent": f"{(memory_reserved / memory_total) * 100:.1f}%"
                }
            except Exception as e:
                logger.warning(f"GPU memory info error: {e}")
                
        return status
    
    def _get_gpu_list(self) -> list:
        """Get list of available GPUs for selection"""
        gpu_list = []
        
        if self.available_devices["cuda"]:
            device_count = torch.cuda.device_count()
            for i in range(device_count):
                try:
                    props = torch.cuda.get_device_properties(i)
                    gpu_info = {
                        "id": i,
                        "name": torch.cuda.get_device_name(i),
                        "memory": f"{props.total_memory / 1e9:.1f} GB",
                        "compute_capability": f"{props.major}.{props.minor}",
                        "type": "NVIDIA CUDA",
                        "device_string": f"cuda:{i}"
                    }
                    gpu_list.append(gpu_info)
                except Exception as e:
                    logger.warning(f"Error getting GPU {i} info: {e}")
        
        if self.available_devices["mps"]:
            gpu_list.append({
                "id": 0,
                "name": "Apple Silicon GPU",
                "memory": "Shared",
                "compute_capability": "N/A",
                "type": "Apple MPS",
                "device_string": "mps"
            })
        
        if self.available_devices["rocm"]:
            gpu_list.append({
                "id": 0,
                "name": "AMD GPU",
                "memory": "Unknown",
                "compute_capability": "N/A", 
                "type": "AMD ROCm",
                "device_string": "cuda"
            })
        
        return gpu_list
    
    def _get_recommendations(self) -> Dict[str, str]:
        """Get device usage recommendations"""
        recommendations = {}
        
        if not self.available_devices["cuda"] and not self.available_devices["mps"]:
            recommendations["general"] = "Consider using GPU for faster processing"
            
        if self.available_devices["cuda"]:
            recommendations["whisper"] = "Use GPU mode for Whisper (5-10x faster)"
            recommendations["translation"] = "Use GPU mode for large translation models"
            
        recommendations["small_files"] = "CPU mode is sufficient for files < 5 minutes"
        recommendations["large_files"] = "GPU mode recommended for files > 10 minutes"
        
        return recommendations
    
    def configure_torch_device(self, device: str) -> torch.device:
        """Configure PyTorch device with optimal settings"""
        torch_device = torch.device(device)
        
        if device == "cuda":
            # Optimize CUDA settings
            torch.backends.cudnn.benchmark = True
            torch.backends.cudnn.deterministic = False
            
        elif device == "cpu":
            # Optimize CPU settings
            torch.set_num_threads(min(8, torch.get_num_threads()))
            
        logger.info(f"Configured PyTorch device: {torch_device}")
        return torch_device
    
    def estimate_performance(self, file_duration_minutes: float, task: str) -> Dict[str, str]:
        """Estimate processing time for different devices"""
        estimates = {}
        
        # Base estimates (very rough)
        base_cpu_ratio = {
            "whisper": 0.3,      # 1 min audio = ~20 sec processing
            "translation": 0.1,   # Very fast
            "tts": 0.2,          # Moderate
            "total": 0.6
        }
        
        base_gpu_ratio = {
            "whisper": 0.05,     # 1 min audio = ~3 sec processing  
            "translation": 0.02,  # Very fast
            "tts": 0.08,         # Faster
            "total": 0.15
        }
        
        task_ratio = base_cpu_ratio.get(task, base_cpu_ratio["total"])
        cpu_time = file_duration_minutes * task_ratio
        
        estimates["cpu"] = f"~{cpu_time:.1f} min"
        
        if self.available_devices["cuda"] or self.available_devices["mps"]:
            gpu_ratio = base_gpu_ratio.get(task, base_gpu_ratio["total"])
            gpu_time = file_duration_minutes * gpu_ratio
            estimates["gpu"] = f"~{gpu_time:.1f} min"
            estimates["speedup"] = f"{cpu_time/gpu_time:.1f}x faster"
        else:
            estimates["gpu"] = "Not available"
            
        return estimates

# Global device manager instance
device_manager = DeviceManager()

def get_device(mode: DeviceMode = "auto", task: str = "general", gpu_id: int = 0) -> str:
    """Convenience function to get optimal device with GPU selection"""
    return device_manager.get_optimal_device(mode, task, gpu_id)

def set_manual_device(device_type: str, gpu_id: int = 0) -> str:
    """Set device manually with specific GPU selection"""
    if device_type.lower() == "cpu":
        return device_manager.get_optimal_device("cpu", "manual")
    elif device_type.lower() in ["gpu", "cuda"]:
        return device_manager.get_optimal_device("gpu", "manual", gpu_id)
    else:
        return device_manager.get_optimal_device("auto", "manual")

def scan_available_gpus() -> Dict[str, Any]:
    """Scan and return detailed information about available GPUs"""
    return {
        "gpu_list": device_manager._get_gpu_list(),
        "cuda_available": device_manager.available_devices["cuda"],
        "mps_available": device_manager.available_devices["mps"],
        "rocm_available": device_manager.available_devices["rocm"],
        "device_info": device_manager.device_info
    }

def get_device_info() -> Dict[str, Any]:
    """Convenience function to get device information"""
    return device_manager.get_device_status()

# Example usage and testing
if __name__ == "__main__":
    dm = DeviceManager()
    
    print("=== Device Detection ===")
    status = dm.get_device_status()
    print(f"Available devices: {status['available_devices']}")
    print(f"Current device: {status['current_device']}")
    
    print("\n=== Device Recommendations ===")
    for task, rec in status['recommendations'].items():
        print(f"{task}: {rec}")
    
    print("\n=== Performance Estimates ===")
    estimates = dm.estimate_performance(10.0, "whisper")  # 10-minute file
    for device, time in estimates.items():
        print(f"{device}: {time}")
