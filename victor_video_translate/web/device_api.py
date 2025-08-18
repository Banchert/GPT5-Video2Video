"""
Device Management API endpoints
Handles device detection, GPU scanning, and manual device selection
"""

from flask import Blueprint, request, jsonify
import logging
from ..utils.device_manager import device_manager, scan_available_gpus, set_manual_device
from ..utils.logger import get_logger

logger = get_logger(__name__)

device_api = Blueprint('device_api', __name__)

@device_api.route('/api/device-info', methods=['GET'])
def get_device_info():
    """Get comprehensive device information"""
    try:
        device_status = device_manager.get_device_status()
        
        return jsonify({
            'success': True,
            'device_info': device_status
        })
        
    except Exception as e:
        logger.error(f"Error getting device info: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@device_api.route('/api/scan-gpus', methods=['GET'])
def scan_gpus():
    """Scan and return detailed GPU information"""
    try:
        gpu_info = scan_available_gpus()
        
        return jsonify({
            'success': True,
            'gpu_list': gpu_info['gpu_list'],
            'cuda_available': gpu_info['cuda_available'],
            'mps_available': gpu_info['mps_available'],
            'rocm_available': gpu_info['rocm_available'],
            'device_info': gpu_info['device_info']
        })
        
    except Exception as e:
        logger.error(f"Error scanning GPUs: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@device_api.route('/api/set-device', methods=['POST'])
def set_device():
    """Set device manually with specific GPU selection"""
    try:
        data = request.get_json()
        device_type = data.get('device_type', 'auto')
        gpu_id = data.get('gpu_id', 0)
        
        # Set the device using device manager
        selected_device = set_manual_device(device_type, gpu_id)
        
        # Get updated device status
        device_status = device_manager.get_device_status()
        
        return jsonify({
            'success': True,
            'device': selected_device,
            'current_device': device_status['current_device'],
            'message': f'Device set to {selected_device}'
        })
        
    except Exception as e:
        logger.error(f"Error setting device: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@device_api.route('/api/device-performance', methods=['POST'])
def get_device_performance():
    """Get performance estimates for different devices"""
    try:
        data = request.get_json()
        duration = data.get('duration', 5.0)  # minutes
        task = data.get('task', 'general')
        
        estimates = device_manager.estimate_performance(duration, task)
        
        return jsonify({
            'success': True,
            'estimates': estimates,
            'duration': duration,
            'task': task
        })
        
    except Exception as e:
        logger.error(f"Error getting performance estimates: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@device_api.route('/api/device-memory', methods=['GET'])
def get_device_memory():
    """Get current GPU memory usage"""
    try:
        device_status = device_manager.get_device_status()
        
        memory_info = {
            'current_device': device_status['current_device'],
            'memory_usage': device_status.get('memory_usage', None)
        }
        
        return jsonify({
            'success': True,
            'memory_info': memory_info
        })
        
    except Exception as e:
        logger.error(f"Error getting memory info: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@device_api.route('/api/device-test', methods=['POST'])
def test_device():
    """Test device functionality with a simple operation"""
    try:
        data = request.get_json()
        device_type = data.get('device_type', 'auto')
        gpu_id = data.get('gpu_id', 0)
        
        # Import torch for testing
        import torch
        
        # Set device
        selected_device = set_manual_device(device_type, gpu_id)
        torch_device = torch.device(selected_device)
        
        # Simple test operation
        test_tensor = torch.randn(100, 100).to(torch_device)
        result = torch.matmul(test_tensor, test_tensor.T)
        
        # Measure time for performance test
        import time
        start_time = time.time()
        for _ in range(10):
            _ = torch.matmul(test_tensor, test_tensor.T)
        end_time = time.time()
        
        test_time = (end_time - start_time) / 10 * 1000  # ms per operation
        
        return jsonify({
            'success': True,
            'device': selected_device,
            'test_passed': True,
            'test_time_ms': round(test_time, 2),
            'tensor_shape': list(result.shape),
            'message': f'Device {selected_device} is working correctly'
        })
        
    except Exception as e:
        logger.error(f"Error testing device: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'test_passed': False
        }), 500

@device_api.route('/api/device-recommendations', methods=['POST'])
def get_device_recommendations():
    """Get device recommendations based on task and file characteristics"""
    try:
        data = request.get_json()
        file_duration = data.get('duration', 5.0)  # minutes
        file_size = data.get('size', 100)  # MB
        task_type = data.get('task', 'general')
        
        device_status = device_manager.get_device_status()
        recommendations = device_status['recommendations']
        
        # Add specific recommendations based on input
        custom_recommendations = []
        
        if file_duration > 15:
            custom_recommendations.append("GPU mode strongly recommended for files longer than 15 minutes")
        elif file_duration > 5:
            custom_recommendations.append("GPU mode recommended for better performance")
        else:
            custom_recommendations.append("CPU mode is sufficient for short files")
            
        if file_size > 500:
            custom_recommendations.append("Large file detected - ensure sufficient GPU memory")
            
        if task_type == 'whisper':
            custom_recommendations.append("Whisper ASR benefits significantly from GPU acceleration")
        elif task_type == 'translation':
            custom_recommendations.append("Translation models run efficiently on both CPU and GPU")
        elif task_type == 'tts':
            custom_recommendations.append("TTS processing can benefit from GPU for large batches")
        
        return jsonify({
            'success': True,
            'recommendations': recommendations,
            'custom_recommendations': custom_recommendations,
            'optimal_mode': 'gpu' if file_duration > 10 and device_status['available_devices'].get('cuda', False) else 'auto'
        })
        
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
