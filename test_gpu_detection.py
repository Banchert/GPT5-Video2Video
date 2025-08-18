#!/usr/bin/env python3
"""
Test script to verify GPU detection and device prioritization
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'victor_video_translate'))

from victor_video_translate.utils.device_manager import device_manager, get_device

def test_gpu_detection():
    print("🔍 Testing GPU Detection and Device Prioritization")
    print("=" * 60)
    
    # Get device status
    status = device_manager.get_device_status()
    
    print("📊 Available Devices:")
    for device, available in status['available_devices'].items():
        status_icon = "✅" if available else "❌"
        print(f"   {status_icon} {device.upper()}: {available}")
    
    print("\n🖥️ Device Information:")
    for device, info in status['device_info'].items():
        if info['available']:
            print(f"   {device.upper()}:")
            for key, value in info.items():
                if key != 'available':
                    print(f"     {key}: {value}")
    
    print("\n🎯 Device Selection Tests:")
    
    # Test different modes
    test_cases = [
        ("auto", "general"),
        ("auto", "whisper"),
        ("auto", "translation"),
        ("auto", "tts"),
        ("auto", "ffmpeg"),
        ("gpu", "general"),
        ("cpu", "general")
    ]
    
    for mode, task in test_cases:
        selected = get_device(mode=mode, task=task)
        print(f"   Mode: {mode:4} | Task: {task:11} | Selected: {selected}")
    
    print("\n💡 Recommendations:")
    for task, rec in status['recommendations'].items():
        print(f"   {task}: {rec}")
    
    print("\n⚡ Performance Estimates (10-minute file):")
    estimates = device_manager.estimate_performance(10.0, "whisper")
    for device, time in estimates.items():
        print(f"   {device}: {time}")
    
    # Test if GPU is being prioritized
    auto_device = get_device(mode="auto", task="general")
    gpu_available = status['available_devices'].get('cuda', False) or status['available_devices'].get('mps', False)
    
    print(f"\n🚀 GPU Prioritization Test:")
    print(f"   GPU Available: {gpu_available}")
    print(f"   Auto Selected: {auto_device}")
    
    if gpu_available and auto_device in ['cuda', 'mps']:
        print("   ✅ SUCCESS: GPU is being prioritized!")
    elif not gpu_available and auto_device == 'cpu':
        print("   ✅ SUCCESS: CPU fallback working (no GPU available)")
    else:
        print("   ⚠️  WARNING: GPU prioritization may not be working as expected")
    
    return auto_device, gpu_available

if __name__ == "__main__":
    try:
        selected_device, has_gpu = test_gpu_detection()
        
        print(f"\n📋 Summary:")
        print(f"   Selected Device: {selected_device}")
        print(f"   GPU Available: {has_gpu}")
        print(f"   Status: {'GPU Accelerated' if selected_device in ['cuda', 'mps'] else 'CPU Only'}")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
