"""
🎭 RVC Model Manager for GPT5 Video Translate
จัดการโมเดล RVC (Real-Time Voice Cloning)
"""

import os
import json
import shutil
from pathlib import Path
from typing import List, Dict, Optional, Any
import zipfile
import requests
from urllib.parse import urlparse

class RVCManager:
    """จัดการโมเดล RVC"""
    
    def __init__(self, models_dir: str = "logs"):
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.models_cache_file = self.models_dir / "models_cache.json"
        self.models_cache = self._load_cache()
    
    def _load_cache(self) -> Dict[str, Any]:
        """โหลด cache ของโมเดล"""
        if self.models_cache_file.exists():
            try:
                with open(self.models_cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ Error loading RVC cache: {e}")
        return {"models": {}, "last_refresh": None}
    
    def _save_cache(self):
        """บันทึก cache"""
        try:
            with open(self.models_cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.models_cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Error saving RVC cache: {e}")
    
    def refresh_models(self) -> Dict[str, Any]:
        """รีเฟรชรายการโมเดล RVC"""
        print("🔄 Refreshing RVC models...")
        
        models = {}
        
        # สแกนโฟลเดอร์ logs สำหรับโมเดล RVC
        for item in self.models_dir.iterdir():
            if item.is_dir():
                model_info = self._scan_model_directory(item)
                if model_info:
                    models[item.name] = model_info
                    # แสดงข้อมูลโมเดลที่พบ
                    status = "✅" if model_info.get("complete", False) else "⚠️"
                    print(f"{status} {item.name}: {'Complete' if model_info.get('complete', False) else 'Incomplete'}")
        
        # อัปเดต cache
        self.models_cache["models"] = models
        self.models_cache["last_refresh"] = str(Path.cwd())
        self._save_cache()
        
        print(f"✅ Found {len(models)} RVC models")
        return {
            "models": models,
            "total_count": len(models),
            "models_dir": str(self.models_dir)
        }
    
    def _scan_model_directory(self, model_dir: Path) -> Optional[Dict[str, Any]]:
        """สแกนโฟลเดอร์โมเดลเพื่อหาข้อมูล"""
        try:
            # ตรวจสอบไฟล์ที่จำเป็นสำหรับ RVC model
            # รองรับทั้งชื่อไฟล์มาตรฐานและชื่อไฟล์ที่ใช้จริง
            required_patterns = [
                ["model.pth", "index.pth"],  # ชื่อไฟล์มาตรฐาน
                ["*.pth", "*.index"],        # ชื่อไฟล์ที่ใช้จริง (เช่น STS73.pth, STS73.index)
            ]
            
            model_files = {}
            is_complete = False
            
            # ลองตรวจสอบแต่ละรูปแบบ
            for pattern_pair in required_patterns:
                pth_pattern, index_pattern = pattern_pair
                
                # หาไฟล์ .pth (ไม่รวมไฟล์ training)
                pth_files = list(model_dir.glob(pth_pattern))
                pth_files = [f for f in pth_files if not (f.name.startswith('D_') or f.name.startswith('G_'))]
                
                # หาไฟล์ .index
                index_files = list(model_dir.glob(index_pattern))
                
                if pth_files and index_files:
                    # ใช้ไฟล์แรกที่พบ
                    pth_file = pth_files[0]
                    index_file = index_files[0]
                    
                    model_files = {
                        "model.pth": {
                            "exists": True,
                            "size": pth_file.stat().st_size,
                            "modified": pth_file.stat().st_mtime,
                            "actual_name": pth_file.name
                        },
                        "index.pth": {
                            "exists": True,
                            "size": index_file.stat().st_size,
                            "actual_name": index_file.name
                        }
                    }
                    is_complete = True
                    break
            
            # ถ้าไม่พบไฟล์ที่ตรงกับรูปแบบใดๆ
            if not is_complete:
                model_files = {
                    "model.pth": {"exists": False},
                    "index.pth": {"exists": False}
                }
            
            # ตรวจสอบไฟล์เสริม
            optional_files = ["config.json", "model.yaml", "README.md"]
            for file in optional_files:
                file_path = model_dir / file
                if file_path.exists():
                    model_files[file] = {
                        "exists": True,
                        "size": file_path.stat().st_size
                    }
            
            if is_complete:
                return {
                    "name": model_dir.name,
                    "path": str(model_dir),
                    "files": model_files,
                    "complete": True,
                    "size_mb": sum(
                        model_files[file]["size"] for file in model_files 
                        if model_files[file]["exists"]
                    ) / (1024 * 1024)
                }
            else:
                return {
                    "name": model_dir.name,
                    "path": str(model_dir),
                    "files": model_files,
                    "complete": False,
                    "missing_files": [
                        file for file in required_files 
                        if not model_files[file]["exists"]
                    ]
                }
        
        except Exception as e:
            print(f"⚠️ Error scanning model {model_dir.name}: {e}")
            return None
    
    def get_models(self, force_refresh: bool = False) -> Dict[str, Any]:
        """ได้รับรายการโมเดล"""
        if force_refresh or not self.models_cache["models"]:
            return self.refresh_models()
        return self.models_cache
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """ได้รับข้อมูลโมเดลเฉพาะ"""
        models = self.get_models()
        return models["models"].get(model_name)
    
    def validate_model(self, model_name: str) -> bool:
        """ตรวจสอบว่าโมเดลใช้งานได้หรือไม่"""
        model_info = self.get_model_info(model_name)
        return model_info is not None and model_info.get("complete", False)
    
    def upload_model(self, model_file: Path, model_name: Optional[str] = None) -> Dict[str, Any]:
        """อัปโหลดโมเดล RVC"""
        try:
            if not model_file.exists():
                return {"success": False, "error": "File not found"}
            
            # กำหนดชื่อโมเดล
            if not model_name:
                model_name = model_file.stem
            
            # สร้างโฟลเดอร์สำหรับโมเดล
            model_dir = self.models_dir / model_name
            model_dir.mkdir(parents=True, exist_ok=True)
            
            # ตรวจสอบว่าเป็นไฟล์ zip หรือไม่
            if model_file.suffix.lower() == '.zip':
                # แตกไฟล์ zip
                with zipfile.ZipFile(model_file, 'r') as zip_ref:
                    zip_ref.extractall(model_dir)
                print(f"✅ Extracted model: {model_name}")
            else:
                # คัดลอกไฟล์
                shutil.copy2(model_file, model_dir / model_file.name)
                print(f"✅ Copied model file: {model_file.name}")
            
            # รีเฟรชรายการโมเดล
            self.refresh_models()
            
            return {
                "success": True,
                "model_name": model_name,
                "path": str(model_dir)
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def delete_model(self, model_name: str) -> Dict[str, Any]:
        """ลบโมเดล RVC"""
        try:
            model_dir = self.models_dir / model_name
            if not model_dir.exists():
                return {"success": False, "error": "Model not found"}
            
            # ลบโฟลเดอร์โมเดล
            shutil.rmtree(model_dir)
            
            # รีเฟรชรายการโมเดล
            self.refresh_models()
            
            return {"success": True, "model_name": model_name}
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_download_links(self) -> Dict[str, Any]:
        """ได้รับลิงก์สำหรับดาวน์โหลดโมเดล RVC"""
        return {
            "voice_models_com": "https://voice-models.com/",
            "huggingface_rvc": "https://huggingface.co/lj1995/VoiceConversionWebUI/tree/main/logs",
            "civitai_rvc": "https://civitai.com/models?type=Checkpoint&sortBy=most_relevant&query=rvc",
            "github_rvc_collection": "https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI",
            "instructions": {
                "download": "ดาวน์โหลดไฟล์ .zip ของโมเดล RVC",
                "extract": "แตกไฟล์ .zip ไปยังโฟลเดอร์ logs",
                "structure": "โครงสร้างไฟล์ที่ต้องมี: *.pth และ *.index",
                "upload": "อัปโหลดไฟล์ .zip ผ่านหน้าเว็บ หรือวางไฟล์ในโฟลเดอร์ logs"
            }
        }
    
    def print_model_details(self, model_name: str = None):
        """แสดงรายละเอียดของโมเดล"""
        models = self.get_models()
        
        if model_name:
            # แสดงรายละเอียดโมเดลเฉพาะ
            model_info = models["models"].get(model_name)
            if model_info:
                print(f"\n📋 Model: {model_name}")
                print(f"   Path: {model_info['path']}")
                print(f"   Status: {'✅ Complete' if model_info.get('complete', False) else '⚠️ Incomplete'}")
                
                if model_info.get('files'):
                    print("   Files:")
                    for file_name, file_info in model_info['files'].items():
                        if file_info.get('exists'):
                            size_mb = file_info.get('size', 0) / (1024 * 1024)
                            actual_name = file_info.get('actual_name', file_name)
                            print(f"     ✅ {file_name} -> {actual_name} ({size_mb:.1f} MB)")
                        else:
                            print(f"     ❌ {file_name}")
            else:
                print(f"❌ Model '{model_name}' not found")
        else:
            # แสดงรายการโมเดลทั้งหมด
            print(f"\n📋 RVC Models ({len(models['models'])} total):")
            for name, info in models["models"].items():
                status = "✅" if info.get("complete", False) else "⚠️"
                print(f"   {status} {name}: {'Complete' if info.get('complete', False) else 'Incomplete'}")
    
    def clear_cache(self):
        """ล้าง cache และรีเฟรชใหม่"""
        print("🧹 Clearing RVC models cache...")
        self.models_cache = {"models": {}, "last_refresh": None}
        self._save_cache()
        return self.refresh_models()

# Global RVC manager instance
_rvc_manager = None

def get_rvc_manager(models_dir: str = "logs") -> RVCManager:
    """ได้รับ RVC manager instance"""
    global _rvc_manager
    if _rvc_manager is None:
        _rvc_manager = RVCManager(models_dir)
    return _rvc_manager
