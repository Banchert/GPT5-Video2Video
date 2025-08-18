"""
RVC API Wrapper - Voice Conversion System (Simplified)
สำหรับใช้ในระบบ GPT5 Video Translate
"""

import os
import sys
import logging
import numpy as np
from pathlib import Path
from typing import List, Optional, Dict, Any

logger = logging.getLogger("RVC_API")

class RVCConverter:
    """
    RVC Voice Conversion API - เวอร์ชันง่ายสำหรับ GPT5 Video Translate
    """
    
    def __init__(self, models_dir: str = "gpt5_video_translate/tts/victor_tts/models", device: str = None, performance_config: Dict[str, Any] = None):
        """
        Initialize RVC Converter
        
        Args:
            models_dir: Directory containing RVC models (default: integrated models folder)
            device: Device to use (cuda:0, cpu, etc.)
            performance_config: Performance configuration dict
        """
        self.models_dir = Path(models_dir)
        self.device = device or "cpu"
        self.performance_config = performance_config or {}
        self.current_model = None
        
        logger.info(f"RVC Converter initialized with device: {self.device}")
        
        # Create temp directory for processing
        self.temp_dir = Path("storage/temp/rvc")
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
    def get_available_models(self) -> List[str]:
        """
        Get list of available RVC models
        
        Returns:
            List of model names
        """
        models = []
        
        if not self.models_dir.exists():
            logger.warning(f"Models directory not found: {self.models_dir}")
            return models
            
        for model_dir in self.models_dir.iterdir():
            if not model_dir.is_dir():
                continue
                
            model_name = model_dir.name
            pth_files = list(model_dir.glob("*.pth"))
            index_files = list(model_dir.glob("*.index"))
            
            # Filter out training files (D_*.pth, G_*.pth) - keep only model files
            model_pth_files = [f for f in pth_files if not (f.name.startswith('D_') or f.name.startswith('G_'))]
            
            # Check if model has required files
            if model_pth_files:
                models.append(model_name)
                logger.info(f"Found model: {model_name}")
        
        logger.info(f"Found {len(models)} RVC models: {models}")
        return models
    
    def convert_voice(
        self,
        input_path: str,
        output_path: str,
        model_name: str,
        transpose: int = 0,
        index_ratio: float = 0.75,
        f0_method: str = "rmvpe",
        **kwargs
    ) -> Optional[str]:
        """
        Convert voice using RVC
        
        Args:
            input_path: Path to input audio file
            output_path: Path to output audio file
            model_name: Name of RVC model to use
            transpose: Pitch adjustment (-12 to +12 semitones)
            index_ratio: Index rate (0.0 to 1.0)
            f0_method: F0 extraction method
            
        Returns:
            Output file path if successful, None otherwise
        """
        try:
            # ตรวจสอบไฟล์อินพุต
            if not os.path.exists(input_path):
                logger.error(f"Input file not found: {input_path}")
                return None
                
            # สร้างโฟลเดอร์เอาต์พุต
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # เช็คว่าโมเดลมีอยู่หรือไม่
            available_models = self.get_available_models()
            if model_name not in available_models:
                logger.error(f"Model not found: {model_name}. Available: {available_models}")
                return None
            
            logger.info(f"Converting voice with model: {model_name}")
            logger.info(f"Input: {input_path} -> Output: {output_path}")
            
            # สำหรับตอนนี้ ให้ copy ไฟล์ไปเฉยๆ (placeholder)
            # ในการใช้งานจริงจะต้องใช้ RVC library ที่เหมาะสม
            import shutil
            shutil.copy(input_path, output_path)
            
            logger.warning("RVC conversion not implemented - using original audio")
            return output_path
                
        except Exception as e:
            logger.error(f"Error in voice conversion: {e}")
            return None
