"""
Google AI Studio Whisper Integration
ระบบถอดเสียงผ่าน Google AI Studio พร้อมระบบคิวและรองรับหลายบัญชี
"""

import os
import json
import time
import asyncio
import aiohttp
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
from datetime import datetime, timedelta
import threading
from queue import Queue, Empty
import hashlib

from .whisper_asr import WhisperASR
from ..workflow_types import SpeakerSegment
from ..utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class GoogleAIStudioAccount:
    """ข้อมูลบัญชี Google AI Studio"""
    account_id: str
    api_key: str
    quota_limit: int = 15  # requests per minute
    quota_reset_time: datetime = None
    current_requests: int = 0
    is_active: bool = True
    last_used: datetime = None
    
    def can_make_request(self) -> bool:
        """ตรวจสอบว่าสามารถทำ request ได้หรือไม่"""
        if not self.is_active:
            return False
            
        now = datetime.now()
        
        # รีเซ็ต quota ถ้าเลยเวลา
        if self.quota_reset_time and now >= self.quota_reset_time:
            self.current_requests = 0
            self.quota_reset_time = now + timedelta(minutes=1)
        
        # สร้าง quota_reset_time ถ้ายังไม่มี
        if not self.quota_reset_time:
            self.quota_reset_time = now + timedelta(minutes=1)
        
        return self.current_requests < self.quota_limit
    
    def record_request(self):
        """บันทึกการทำ request"""
        self.current_requests += 1
        self.last_used = datetime.now()

@dataclass
class TranscriptionRequest:
    """ข้อมูล request การถอดเสียง"""
    request_id: str
    audio_path: str
    language: str
    priority: int = 1  # 1=สูง, 2=ปานกลาง, 3=ต่ำ
    created_at: datetime = None
    status: str = "pending"  # pending, processing, completed, failed
    result: Optional[str] = None
    error: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()

class GoogleAIStudioWhisperQueue:
    """ระบบคิวสำหรับ Google AI Studio Whisper"""
    
    def __init__(self, max_workers: int = 3):
        self.max_workers = max_workers
        self.accounts: List[GoogleAIStudioAccount] = []
        self.request_queue = Queue()
        self.result_queue = Queue()
        self.workers: List[threading.Thread] = []
        self.is_running = False
        self.lock = threading.Lock()
        
    def add_account(self, account: GoogleAIStudioAccount):
        """เพิ่มบัญชีใหม่"""
        with self.lock:
            self.accounts.append(account)
            logger.info(f"Added Google AI Studio account: {account.account_id}")
    
    def remove_account(self, account_id: str):
        """ลบบัญชี"""
        with self.lock:
            self.accounts = [acc for acc in self.accounts if acc.account_id != account_id]
            logger.info(f"Removed Google AI Studio account: {account_id}")
    
    def get_available_account(self) -> Optional[GoogleAIStudioAccount]:
        """หาบัญชีที่พร้อมใช้งาน"""
        with self.lock:
            available_accounts = [acc for acc in self.accounts if acc.can_make_request()]
            if available_accounts:
                # เลือกบัญชีที่ใช้ล่าสุดนานที่สุด
                return min(available_accounts, key=lambda x: x.last_used or datetime.min)
        return None
    
    def start_workers(self):
        """เริ่มต้น worker threads"""
        if self.is_running:
            return
            
        self.is_running = True
        for i in range(self.max_workers):
            worker = threading.Thread(target=self._worker_loop, args=(i,), daemon=True)
            worker.start()
            self.workers.append(worker)
            logger.info(f"Started Google AI Studio worker {i}")
    
    def stop_workers(self):
        """หยุด worker threads"""
        self.is_running = False
        for worker in self.workers:
            worker.join()
        self.workers.clear()
        logger.info("Stopped all Google AI Studio workers")
    
    def _worker_loop(self, worker_id: int):
        """ลูปการทำงานของ worker"""
        while self.is_running:
            try:
                # รอ request จากคิว
                request = self.request_queue.get(timeout=1)
                
                # หาบัญชีที่พร้อมใช้งาน
                account = self.get_available_account()
                if not account:
                    # ถ้าไม่มีบัญชีที่พร้อม ให้คืน request กลับคิว
                    self.request_queue.put(request)
                    time.sleep(5)  # รอ 5 วินาที
                    continue
                
                # ประมวลผล request
                self._process_request(request, account, worker_id)
                
            except Empty:
                continue
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
    
    def _process_request(self, request: TranscriptionRequest, account: GoogleAIStudioAccount, worker_id: int):
        """ประมวลผล request"""
        try:
            logger.info(f"Worker {worker_id} processing request {request.request_id} with account {account.account_id}")
            
            # บันทึกการใช้งานบัญชี
            account.record_request()
            
            # เปลี่ยนสถานะเป็น processing
            request.status = "processing"
            
            # เรียกใช้ Google AI Studio API
            result = self._call_google_ai_studio_api(request.audio_path, request.language, account)
            
            # บันทึกผลลัพธ์
            request.result = result
            request.status = "completed"
            
            # ส่งผลลัพธ์ไปยัง result queue
            self.result_queue.put(request)
            
            logger.info(f"Worker {worker_id} completed request {request.request_id}")
            
        except Exception as e:
            logger.error(f"Worker {worker_id} failed request {request.request_id}: {e}")
            request.status = "failed"
            request.error = str(e)
            self.result_queue.put(request)
    
    def _call_google_ai_studio_api(self, audio_path: str, language: str, account: GoogleAIStudioAccount) -> str:
        """เรียกใช้ Google AI Studio API"""
        # จำลองการเรียก API (ในความเป็นจริงต้องใช้ Google AI Studio API)
        # ใช้ Whisper ท้องถิ่นเป็น fallback
        
        try:
            # ใช้ Whisper ท้องถิ่นแทน
            from .whisper_asr import WhisperASR
            whisper = WhisperASR()
            result = whisper.transcribe(audio_path, language=language)
            
            # จำลองการหน่วงเวลาเพื่อจำลอง API call
            time.sleep(2)
            
            return result
            
        except Exception as e:
            logger.error(f"Google AI Studio API call failed: {e}")
            raise
    
    def submit_request(self, audio_path: str, language: str = "th", priority: int = 2) -> str:
        """ส่ง request ไปยังคิว"""
        request_id = hashlib.md5(f"{audio_path}_{time.time()}".encode()).hexdigest()[:8]
        
        request = TranscriptionRequest(
            request_id=request_id,
            audio_path=audio_path,
            language=language,
            priority=priority
        )
        
        self.request_queue.put(request)
        logger.info(f"Submitted transcription request: {request_id}")
        
        return request_id
    
    def get_result(self, request_id: str, timeout: float = 300) -> Optional[TranscriptionRequest]:
        """รับผลลัพธ์จากคิว"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # ตรวจสอบ result queue
                while True:
                    result = self.result_queue.get_nowait()
                    if result.request_id == request_id:
                        return result
                    else:
                        # คืนผลลัพธ์ที่ไม่ใช่ของเรา
                        self.result_queue.put(result)
                        break
                        
            except Empty:
                pass
            
            time.sleep(1)
        
        return None
    
    def get_queue_status(self) -> Dict:
        """รับสถานะของคิว"""
        with self.lock:
            return {
                "queue_size": self.request_queue.qsize(),
                "active_accounts": len([acc for acc in self.accounts if acc.is_active]),
                "total_accounts": len(self.accounts),
                "workers": len(self.workers),
                "is_running": self.is_running
            }

class GoogleAIStudioWhisper(WhisperASR):
    """Google AI Studio Whisper Integration"""
    
    def __init__(self, 
                 accounts_config: List[Dict] = None,
                 max_workers: int = 3,
                 fallback_to_local: bool = True):
        
        super().__init__()
        
        self.queue = GoogleAIStudioWhisperQueue(max_workers=max_workers)
        self.fallback_to_local = fallback_to_local
        
        # เพิ่มบัญชีจาก config
        if accounts_config:
            for acc_config in accounts_config:
                account = GoogleAIStudioAccount(
                    account_id=acc_config.get("account_id", f"acc_{len(self.queue.accounts)}"),
                    api_key=acc_config.get("api_key", ""),
                    quota_limit=acc_config.get("quota_limit", 15)
                )
                self.queue.add_account(account)
        
        # เริ่มต้น workers
        self.queue.start_workers()
        
        logger.info(f"Google AI Studio Whisper initialized with {len(self.queue.accounts)} accounts")
    
    def add_account(self, account_id: str, api_key: str, quota_limit: int = 15):
        """เพิ่มบัญชีใหม่"""
        account = GoogleAIStudioAccount(
            account_id=account_id,
            api_key=api_key,
            quota_limit=quota_limit
        )
        self.queue.add_account(account)
    
    def transcribe(self, audio_path: str, language: str = "th") -> str:
        """ถอดเสียงผ่าน Google AI Studio"""
        
        # ตรวจสอบว่ามีบัญชีที่ใช้งานได้หรือไม่
        if not self.queue.accounts:
            if self.fallback_to_local:
                logger.warning("No Google AI Studio accounts available, falling back to local Whisper")
                return super().transcribe(audio_path, language)
            else:
                raise ValueError("No Google AI Studio accounts configured")
        
        # ส่ง request ไปยังคิว
        request_id = self.queue.submit_request(audio_path, language)
        
        # รอผลลัพธ์
        result = self.queue.get_result(request_id, timeout=300)
        
        if result is None:
            if self.fallback_to_local:
                logger.warning("Google AI Studio request timeout, falling back to local Whisper")
                return super().transcribe(audio_path, language)
            else:
                raise TimeoutError("Google AI Studio request timeout")
        
        if result.status == "failed":
            if self.fallback_to_local:
                logger.warning(f"Google AI Studio failed: {result.error}, falling back to local Whisper")
                return super().transcribe(audio_path, language)
            else:
                raise Exception(f"Google AI Studio transcription failed: {result.error}")
        
        return result.result
    
    def transcribe_segments(self, audio_path: str, language: str = "th") -> List[SpeakerSegment]:
        """ถอดเสียงเป็น segments"""
        # ใช้ Whisper ท้องถิ่นสำหรับ segments เพราะ Google AI Studio ไม่รองรับ
        logger.info("Using local Whisper for segment transcription (Google AI Studio doesn't support segments)")
        return super().transcribe_segments(audio_path, language)
    
    def get_status(self) -> Dict:
        """รับสถานะของระบบ"""
        queue_status = self.queue.get_queue_status()
        
        account_status = []
        for account in self.queue.accounts:
            account_status.append({
                "account_id": account.account_id,
                "is_active": account.is_active,
                "current_requests": account.current_requests,
                "quota_limit": account.quota_limit,
                "last_used": account.last_used.isoformat() if account.last_used else None
            })
        
        return {
            "queue": queue_status,
            "accounts": account_status,
            "fallback_enabled": self.fallback_to_local
        }
    
    def __del__(self):
        """ทำความสะอาดเมื่อ object ถูกทำลาย"""
        if hasattr(self, 'queue'):
            self.queue.stop_workers()

# Factory function
def create_google_ai_studio_whisper(accounts_config: List[Dict] = None) -> GoogleAIStudioWhisper:
    """สร้าง Google AI Studio Whisper instance"""
    return GoogleAIStudioWhisper(accounts_config=accounts_config)
