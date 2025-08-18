#!/usr/bin/env python3
"""
Test script for GPU detection and device selection functionality
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from victor_video_translate.utils.device_manager import (
    device_manager, 
    get_device, 
    set_manual_device, 
    scan_available_gpus,
    get_device_info
)

def test_device_detection():
    """Test basic device detection"""
    print("=== Testing Device Detection ===")
    
    # Test device manager initialization
    print(f"Device manager initialized: {device_manager is not None}")
    
    # Get available devices
    available = device_manager.available_devices
    print(f"Available devices: {available}")
    
    # Get device info
    device_info = device_manager.device_info
    print(f"Device info keys: {list(device_info.keys())}")
    
    # Test CPU info
    if 'cpu' in device_info:
        cpu_info = device_info['cpu']
        print(f"CPU: {cpu_info['name']} ({cpu_info['cores']} cores)")
    
    # Test CUDA info
    if available.get('cuda', False):
        cuda_info = device_info.get('cuda', {})
        if 'devices' in cuda_info:
            print(f"CUDA GPUs found: {cuda_info['count']}")
            for i, gpu in enumerate(cuda_info['devices']):
                print(f"  GPU {gpu['id']}: {gpu['name']} ({gpu['memory']})")
        else:
            print("CUDA available but no device info")
    else:
        print("CUDA not available")
    
    # Test MPS info
    if available.get('mps', False):
        mps_info = device_info.get('mps', {})
        print(f"Apple MPS: {mps_info.get('name', 'Available')}")
    else:
        print("Apple MPS not available")
    
    print()

def test_device_selection():
    """Test device selection functionality"""
    print("=== Testing Device Selection ===")
    
    # Test auto mode
    auto_device = get_device("auto", "general")
    print(f"Auto device selection: {auto_device}")
    
    # Test CPU mode
    cpu_device = get_device("cpu", "general")
    print(f"CPU device selection: {cpu_device}")
    
    # Test GPU mode
    gpu_device = get_device("gpu", "general")
    print(f"GPU device selection: {gpu_device}")
    
    # Test manual device setting
    print("\n--- Manual Device Setting ---")
    
    # Set to CPU
    cpu_manual = set_manual_device("cpu")
    print(f"Manual CPU setting: {cpu_manual}")
    
    # Set to GPU (if available)
    if device_manager.available_devices.get('cuda', False):
        gpu_manual = set_manual_device("gpu", 0)
        print(f"Manual GPU setting: {gpu_manual}")
        
        # Test specific GPU selection if multiple GPUs
        gpu_count = device_manager.device_info.get('cuda', {}).get('count', 0)
        if gpu_count > 1:
            gpu_1_manual = set_manual_device("gpu", 1)
            print(f"Manual GPU 1 setting: {gpu_1_manual}")
    
    print()

def test_gpu_scanning():
    """Test GPU scanning functionality"""
    print("=== Testing GPU Scanning ===")
    
    try:
        gpu_info = scan_available_gpus()
        print(f"GPU scan successful: {gpu_info['cuda_available']}")
        print(f"GPU list count: {len(gpu_info['gpu_list'])}")
        
        for gpu in gpu_info['gpu_list']:
            print(f"  {gpu['device_string']}: {gpu['name']} ({gpu['memory']}) - {gpu['type']}")
    
    except Exception as e:
        print(f"GPU scanning error: {e}")
    
    print()

def test_performance_estimates():
    """Test performance estimation"""
    print("=== Testing Performance Estimates ===")
    
    # Test different tasks and durations
    tasks = ["whisper", "translation", "tts", "total"]
    durations = [1.0, 5.0, 15.0]
    
    for task in tasks:
        print(f"\n{task.upper()} Performance Estimates:")
        for duration in durations:
            estimates = device_manager.estimate_performance(duration, task)
            print(f"  {duration} min file: {estimates}")

def test_device_status():
    """Test device status reporting"""
    print("=== Testing Device Status ===")
    
    status = device_manager.get_device_status()
    
    print(f"Current device: {status['current_device']}")
    print(f"Available devices: {status['available_devices']}")
    print(f"GPU list count: {len(status.get('gpu_list', []))}")
    
    if 'memory_usage' in status:
        memory = status['memory_usage']
        print(f"GPU Memory: {memory['allocated']} allocated, {memory['free']} free")
    
    print(f"Recommendations: {len(status.get('recommendations', {}))}")
    for key, rec in status.get('recommendations', {}).items():
        print(f"  {key}: {rec}")
    
    print()

def test_torch_integration():
    """Test PyTorch integration"""
    print("=== Testing PyTorch Integration ===")
    
    try:
        import torch
        print(f"PyTorch version: {torch.__version__}")
        print(f"CUDA available: {torch.cuda.is_available()}")
        
        if torch.cuda.is_available():
            print(f"CUDA version: {torch.version.cuda}")
            print(f"GPU count: {torch.cuda.device_count()}")
            
            for i in range(torch.cuda.device_count()):
                props = torch.cuda.get_device_properties(i)
                print(f"  GPU {i}: {props.name} ({props.total_memory / 1e9:.1f} GB)")
        
        # Test device configuration
        for device_type in ["cpu", "gpu"]:
            try:
                selected_device = set_manual_device(device_type)
                torch_device = device_manager.configure_torch_device(selected_device)
                print(f"Configured {device_type} -> {torch_device}")
                
                # Simple tensor test
                test_tensor = torch.randn(10, 10).to(torch_device)
                result = torch.sum(test_tensor)
                print(f"  Tensor test passed: {result.item():.4f}")
                
            except Exception as e:
                print(f"  {device_type} test failed: {e}")
    
    except ImportError:
        print("PyTorch not available")
    except Exception as e:
        print(f"PyTorch test error: {e}")
    
    print()

def main():
    """Run all tests"""
    print("🔧 Device Selection and GPU Detection Test")
    print("=" * 50)
    
    try:
        test_device_detection()
        test_device_selection()
        test_gpu_scanning()
        test_performance_estimates()
        test_device_status()
        test_torch_integration()
        
        print("✅ All tests completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
