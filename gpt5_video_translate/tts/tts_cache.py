"""TTS Cache System for storing and reusing generated audio"""
import hashlib
import json
import shutil
import time
from pathlib import Path
from typing import Dict, Optional, Tuple, Any
import sqlite3
from datetime import datetime, timedelta


class TTSCache:
    """Cache system for TTS-generated audio files"""
    
    def __init__(self, cache_dir: str = ".tts_cache", max_cache_size_gb: float = 2.0, 
                 max_age_days: int = 30, enable_cache: bool = True):
        self.cache_dir = Path(cache_dir)
        self.max_cache_size_gb = max_cache_size_gb
        self.max_age_days = max_age_days
        self.enable_cache = enable_cache
        
        if not self.enable_cache:
            return
            
        # Create cache directory
        self.cache_dir.mkdir(exist_ok=True)
        self.audio_dir = self.cache_dir / "audio"
        self.audio_dir.mkdir(exist_ok=True)
        
        # Initialize database
        self.db_path = self.cache_dir / "cache.db"
        self._init_database()
        
        print(f"🗄️ TTS Cache initialized: {self.cache_dir} (max: {max_cache_size_gb}GB, age: {max_age_days}d)")
    
    def _init_database(self):
        """Initialize SQLite database for cache metadata"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tts_cache (
                    hash_key TEXT PRIMARY KEY,
                    text TEXT NOT NULL,
                    voice TEXT NOT NULL,
                    language TEXT,
                    file_path TEXT NOT NULL,
                    file_size INTEGER,
                    duration REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    use_count INTEGER DEFAULT 1
                )
            """)
            
            # Create indices for better performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_hash_key ON tts_cache(hash_key)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON tts_cache(created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_last_used ON tts_cache(last_used)")
            
            conn.commit()
    
    def _generate_cache_key(self, text: str, voice: str, language: str = "") -> str:
        """Generate unique cache key for text + voice + language combination"""
        # Normalize text (remove extra whitespace, convert to lowercase)
        normalized_text = " ".join(text.strip().lower().split())
        
        # Create hash from text + voice + language
        cache_string = f"{normalized_text}|{voice}|{language}"
        return hashlib.sha256(cache_string.encode('utf-8')).hexdigest()
    
    def get_cached_audio(self, text: str, voice: str, language: str = "") -> Optional[str]:
        """Get cached audio file path if exists"""
        if not self.enable_cache or not text.strip():
            return None
        
        cache_key = self._generate_cache_key(text, voice, language)
        print(f"   🔑 Cache key: {cache_key[:16]}... for text: '{text[:30]}...'")
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    "SELECT file_path, duration FROM tts_cache WHERE hash_key = ?", 
                    (cache_key,)
                )
                result = cursor.fetchone()
                
                if result:
                    file_path, duration = result
                    audio_file = Path(file_path)
                    
                    # Check if file still exists
                    if audio_file.exists():
                        # Update last_used timestamp and use_count
                        conn.execute(
                            "UPDATE tts_cache SET last_used = CURRENT_TIMESTAMP, use_count = use_count + 1 WHERE hash_key = ?",
                            (cache_key,)
                        )
                        conn.commit()
                        
                        print(f"   🎵 Cache HIT: '{text[:50]}...' -> {audio_file.name} ({duration:.2f}s)")
                        return str(audio_file)
                    else:
                        # File doesn't exist, remove from database
                        conn.execute("DELETE FROM tts_cache WHERE hash_key = ?", (cache_key,))
                        conn.commit()
                        print(f"🗑️ Removed missing cache entry: {file_path}")
                
        except Exception as e:
            print(f"⚠️ Cache lookup error: {e}")
        
        return None
    
    def store_audio(self, text: str, voice: str, source_file: str, duration: float, language: str = "") -> bool:
        """Store generated audio in cache"""
        if not self.enable_cache or not text.strip():
            return False
        
        try:
            source_path = Path(source_file)
            if not source_path.exists():
                print(f"⚠️ Source file doesn't exist: {source_file}")
                return False
            
            cache_key = self._generate_cache_key(text, voice, language)
            
            # Generate cache filename
            file_extension = source_path.suffix
            cache_filename = f"{cache_key}{file_extension}"
            cache_file = self.audio_dir / cache_filename
            
            # Copy file to cache
            shutil.copy2(source_file, cache_file)
            file_size = cache_file.stat().st_size
            
            # Store metadata in database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO tts_cache 
                    (hash_key, text, voice, language, file_path, file_size, duration, created_at, last_used, use_count)
                    VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1)
                """, (cache_key, text, voice, language, str(cache_file), file_size, duration))
                conn.commit()
            
            print(f"💾 Cached: '{text[:50]}...' -> {cache_filename} ({file_size/1024:.1f}KB)")
            
            # Cleanup old cache if needed
            self._cleanup_cache_if_needed()
            
            return True
            
        except Exception as e:
            print(f"⚠️ Cache store error: {e}")
            return False
    
    def _cleanup_cache_if_needed(self):
        """Clean up cache if it exceeds size or age limits"""
        try:
            # Check total cache size
            total_size = sum(f.stat().st_size for f in self.audio_dir.rglob("*") if f.is_file())
            total_size_gb = total_size / (1024**3)
            
            if total_size_gb > self.max_cache_size_gb:
                self._cleanup_by_size()
            
            # Clean up old entries
            cutoff_date = datetime.now() - timedelta(days=self.max_age_days)
            self._cleanup_by_age(cutoff_date)
            
        except Exception as e:
            print(f"⚠️ Cache cleanup error: {e}")
    
    def _cleanup_by_size(self):
        """Remove least recently used files to free up space"""
        print(f"🧹 Cache size exceeded {self.max_cache_size_gb}GB, cleaning up...")
        
        with sqlite3.connect(self.db_path) as conn:
            # Get files ordered by last_used (oldest first)
            cursor = conn.execute("""
                SELECT hash_key, file_path, file_size 
                FROM tts_cache 
                ORDER BY last_used ASC
            """)
            
            removed_count = 0
            freed_space = 0
            
            for hash_key, file_path, file_size in cursor:
                try:
                    audio_file = Path(file_path)
                    if audio_file.exists():
                        audio_file.unlink()
                        freed_space += file_size
                        removed_count += 1
                    
                    # Remove from database
                    conn.execute("DELETE FROM tts_cache WHERE hash_key = ?", (hash_key,))
                    
                    # Check if we've freed enough space
                    current_size = sum(f.stat().st_size for f in self.audio_dir.rglob("*") if f.is_file())
                    current_size_gb = current_size / (1024**3)
                    
                    if current_size_gb <= self.max_cache_size_gb * 0.8:  # Clean to 80% of limit
                        break
                        
                except Exception as e:
                    print(f"⚠️ Error removing cache file {file_path}: {e}")
            
            conn.commit()
            
        if removed_count > 0:
            print(f"🗑️ Removed {removed_count} cache files, freed {freed_space/1024/1024:.1f}MB")
    
    def _cleanup_by_age(self, cutoff_date: datetime):
        """Remove cache entries older than cutoff_date"""
        cutoff_str = cutoff_date.strftime('%Y-%m-%d %H:%M:%S')
        
        with sqlite3.connect(self.db_path) as conn:
            # Get old entries
            cursor = conn.execute(
                "SELECT hash_key, file_path FROM tts_cache WHERE created_at < ?",
                (cutoff_str,)
            )
            
            removed_count = 0
            for hash_key, file_path in cursor:
                try:
                    audio_file = Path(file_path)
                    if audio_file.exists():
                        audio_file.unlink()
                    removed_count += 1
                except Exception as e:
                    print(f"⚠️ Error removing old cache file {file_path}: {e}")
            
            # Remove from database
            conn.execute("DELETE FROM tts_cache WHERE created_at < ?", (cutoff_str,))
            conn.commit()
            
        if removed_count > 0:
            print(f"🕐 Removed {removed_count} old cache entries (older than {self.max_age_days} days)")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        if not self.enable_cache:
            return {"enabled": False}
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Get basic stats
                cursor = conn.execute("SELECT COUNT(*), SUM(file_size), AVG(use_count) FROM tts_cache")
                count, total_size, avg_use_count = cursor.fetchone()
                
                # Get cache hit statistics
                cursor = conn.execute("SELECT SUM(use_count) FROM tts_cache")
                total_uses = cursor.fetchone()[0] or 0
                
                # Calculate actual disk usage
                actual_size = sum(f.stat().st_size for f in self.audio_dir.rglob("*") if f.is_file())
                
                return {
                    "enabled": True,
                    "total_entries": count or 0,
                    "total_size_mb": (total_size or 0) / (1024**2),
                    "actual_size_mb": actual_size / (1024**2),
                    "avg_use_count": round(avg_use_count or 0, 2),
                    "total_cache_hits": total_uses or 0,
                    "cache_efficiency": round((total_uses - count) / max(1, total_uses) * 100, 2) if total_uses else 0,
                    "max_size_gb": self.max_cache_size_gb,
                    "max_age_days": self.max_age_days
                }
                
        except Exception as e:
            return {"enabled": True, "error": str(e)}
    
    def clear_cache(self, older_than_days: Optional[int] = None):
        """Clear cache entries"""
        if not self.enable_cache:
            return
        
        try:
            if older_than_days:
                cutoff_date = datetime.now() - timedelta(days=older_than_days)
                self._cleanup_by_age(cutoff_date)
            else:
                # Clear all cache
                shutil.rmtree(self.audio_dir)
                self.audio_dir.mkdir(exist_ok=True)
                
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute("DELETE FROM tts_cache")
                    conn.commit()
                
                print("🗑️ Cleared all TTS cache")
                
        except Exception as e:
            print(f"⚠️ Error clearing cache: {e}")


# Global cache instance
_tts_cache: Optional[TTSCache] = None


def get_tts_cache(config: Dict[str, Any] = None) -> TTSCache:
    """Get or create global TTS cache instance"""
    global _tts_cache
    
    if _tts_cache is None:
        if config:
            cache_config = config.get("tts_cache", {})
            _tts_cache = TTSCache(
                cache_dir=cache_config.get("cache_dir", ".tts_cache"),
                max_cache_size_gb=cache_config.get("max_size_gb", 2.0),
                max_age_days=cache_config.get("max_age_days", 30),
                enable_cache=cache_config.get("enabled", True)
            )
        else:
            _tts_cache = TTSCache()
    
    return _tts_cache


if __name__ == "__main__":
    # Test the cache system
    cache = TTSCache(cache_dir="test_cache", enable_cache=True)
    
    # Test cache operations
    print("Testing TTS Cache...")
    
    # Simulate storing audio
    test_text = "ສະບາຍດີ ນີ້ແມ່ນການທົດສອບ"
    test_voice = "lo-LA-ChanthavongNeural"
    
    # Check cache miss
    result = cache.get_cached_audio(test_text, test_voice, "lo")
    print(f"Cache lookup result: {result}")
    
    # Get stats
    stats = cache.get_cache_stats()
    print(f"Cache stats: {stats}")
    
    print("✅ TTS Cache test completed")
