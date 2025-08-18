"""
Secure credential management system for API keys and social media accounts
"""
import os
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
from cryptography.fernet import Fernet
from dataclasses import dataclass, asdict
import sqlite3
import hashlib

logger = logging.getLogger(__name__)

@dataclass
class CredentialEntry:
    """Represents a stored credential"""
    id: str
    platform: str
    credential_type: str  # api_key, oauth_token, client_credentials
    name: str
    encrypted_data: str
    created_at: str
    updated_at: str
    expires_at: Optional[str] = None
    is_active: bool = True
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

class CredentialManager:
    """Secure credential storage and management"""
    
    def __init__(self, storage_dir: Path = None):
        self.storage_dir = storage_dir or Path("storage/credentials")
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize encryption
        self.key_file = self.storage_dir / ".key"
        self.db_file = self.storage_dir / "credentials.db"
        
        self._init_encryption()
        self._init_database()
    
    def _init_encryption(self):
        """Initialize encryption key"""
        if self.key_file.exists():
            with open(self.key_file, 'rb') as f:
                key = f.read()
        else:
            key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(key)
            # Set restrictive permissions
            os.chmod(self.key_file, 0o600)
        
        self.cipher = Fernet(key)
    
    def _init_database(self):
        """Initialize SQLite database for credential metadata"""
        with sqlite3.connect(self.db_file) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS credentials (
                    id TEXT PRIMARY KEY,
                    platform TEXT NOT NULL,
                    credential_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    encrypted_data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    expires_at TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    metadata TEXT
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_platform 
                ON credentials(platform)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_active 
                ON credentials(is_active)
            """)
    
    def _generate_id(self, platform: str, name: str) -> str:
        """Generate unique ID for credential"""
        data = f"{platform}:{name}:{datetime.now().isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def store_credential(self, 
                        platform: str, 
                        credential_type: str,
                        name: str, 
                        credential_data: Dict[str, Any],
                        expires_at: Optional[datetime] = None,
                        metadata: Dict[str, Any] = None) -> str:
        """Store encrypted credential"""
        try:
            # Encrypt credential data
            data_json = json.dumps(credential_data)
            encrypted_data = self.cipher.encrypt(data_json.encode()).decode()
            
            # Create credential entry
            cred_id = self._generate_id(platform, name)
            now = datetime.now().isoformat()
            
            entry = CredentialEntry(
                id=cred_id,
                platform=platform,
                credential_type=credential_type,
                name=name,
                encrypted_data=encrypted_data,
                created_at=now,
                updated_at=now,
                expires_at=expires_at.isoformat() if expires_at else None,
                is_active=True,
                metadata=metadata or {}
            )
            
            # Store in database
            with sqlite3.connect(self.db_file) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO credentials 
                    (id, platform, credential_type, name, encrypted_data, 
                     created_at, updated_at, expires_at, is_active, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    entry.id, entry.platform, entry.credential_type, entry.name,
                    entry.encrypted_data, entry.created_at, entry.updated_at,
                    entry.expires_at, entry.is_active, json.dumps(entry.metadata)
                ))
            
            logger.info(f"Stored credential for {platform}:{name}")
            return cred_id
            
        except Exception as e:
            logger.error(f"Error storing credential: {e}")
            raise
    
    def get_credential(self, credential_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve and decrypt credential"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute("""
                    SELECT encrypted_data, expires_at, is_active 
                    FROM credentials WHERE id = ?
                """, (credential_id,))
                
                row = cursor.fetchone()
                if not row:
                    return None
                
                encrypted_data, expires_at, is_active = row
                
                # Check if credential is active
                if not is_active:
                    logger.warning(f"Credential {credential_id} is inactive")
                    return None
                
                # Check expiration
                if expires_at:
                    exp_time = datetime.fromisoformat(expires_at)
                    if datetime.now() > exp_time:
                        logger.warning(f"Credential {credential_id} has expired")
                        return None
                
                # Decrypt data
                decrypted_data = self.cipher.decrypt(encrypted_data.encode()).decode()
                return json.loads(decrypted_data)
                
        except Exception as e:
            logger.error(f"Error retrieving credential {credential_id}: {e}")
            return None
    
    def get_credentials_by_platform(self, platform: str) -> List[CredentialEntry]:
        """Get all credentials for a platform"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute("""
                    SELECT id, platform, credential_type, name, encrypted_data,
                           created_at, updated_at, expires_at, is_active, metadata
                    FROM credentials 
                    WHERE platform = ? AND is_active = 1
                    ORDER BY updated_at DESC
                """, (platform,))
                
                credentials = []
                for row in cursor.fetchall():
                    metadata = json.loads(row[9]) if row[9] else {}
                    entry = CredentialEntry(
                        id=row[0], platform=row[1], credential_type=row[2],
                        name=row[3], encrypted_data=row[4], created_at=row[5],
                        updated_at=row[6], expires_at=row[7], is_active=bool(row[8]),
                        metadata=metadata
                    )
                    credentials.append(entry)
                
                return credentials
                
        except Exception as e:
            logger.error(f"Error getting credentials for {platform}: {e}")
            return []
    
    def list_platforms(self) -> List[Dict[str, Any]]:
        """List all platforms with credential counts"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute("""
                    SELECT platform, COUNT(*) as count,
                           MAX(updated_at) as last_updated
                    FROM credentials 
                    WHERE is_active = 1
                    GROUP BY platform
                    ORDER BY last_updated DESC
                """)
                
                platforms = []
                for row in cursor.fetchall():
                    platforms.append({
                        "platform": row[0],
                        "credential_count": row[1],
                        "last_updated": row[2]
                    })
                
                return platforms
                
        except Exception as e:
            logger.error(f"Error listing platforms: {e}")
            return []
    
    def update_credential(self, credential_id: str, 
                         credential_data: Dict[str, Any],
                         expires_at: Optional[datetime] = None) -> bool:
        """Update existing credential"""
        try:
            # Encrypt new data
            data_json = json.dumps(credential_data)
            encrypted_data = self.cipher.encrypt(data_json.encode()).decode()
            
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute("""
                    UPDATE credentials 
                    SET encrypted_data = ?, updated_at = ?, expires_at = ?
                    WHERE id = ?
                """, (
                    encrypted_data, 
                    datetime.now().isoformat(),
                    expires_at.isoformat() if expires_at else None,
                    credential_id
                ))
                
                if cursor.rowcount > 0:
                    logger.info(f"Updated credential {credential_id}")
                    return True
                else:
                    logger.warning(f"Credential {credential_id} not found for update")
                    return False
                    
        except Exception as e:
            logger.error(f"Error updating credential {credential_id}: {e}")
            return False
    
    def delete_credential(self, credential_id: str) -> bool:
        """Soft delete credential (mark as inactive)"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute("""
                    UPDATE credentials 
                    SET is_active = 0, updated_at = ?
                    WHERE id = ?
                """, (datetime.now().isoformat(), credential_id))
                
                if cursor.rowcount > 0:
                    logger.info(f"Deleted credential {credential_id}")
                    return True
                else:
                    logger.warning(f"Credential {credential_id} not found for deletion")
                    return False
                    
        except Exception as e:
            logger.error(f"Error deleting credential {credential_id}: {e}")
            return False
    
    def cleanup_expired(self) -> int:
        """Remove expired credentials"""
        try:
            now = datetime.now().isoformat()
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute("""
                    UPDATE credentials 
                    SET is_active = 0, updated_at = ?
                    WHERE expires_at IS NOT NULL AND expires_at < ?
                """, (now, now))
                
                count = cursor.rowcount
                if count > 0:
                    logger.info(f"Cleaned up {count} expired credentials")
                
                return count
                
        except Exception as e:
            logger.error(f"Error cleaning up expired credentials: {e}")
            return 0
    
    def get_credential_summary(self) -> Dict[str, Any]:
        """Get summary of stored credentials"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                # Total active credentials
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM credentials WHERE is_active = 1
                """)
                total_active = cursor.fetchone()[0]
                
                # Credentials by platform
                cursor = conn.execute("""
                    SELECT platform, COUNT(*) 
                    FROM credentials 
                    WHERE is_active = 1 
                    GROUP BY platform
                """)
                by_platform = dict(cursor.fetchall())
                
                # Expiring soon (within 7 days)
                week_from_now = (datetime.now() + timedelta(days=7)).isoformat()
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM credentials 
                    WHERE is_active = 1 AND expires_at IS NOT NULL 
                    AND expires_at < ?
                """, (week_from_now,))
                expiring_soon = cursor.fetchone()[0]
                
                return {
                    "total_active": total_active,
                    "by_platform": by_platform,
                    "expiring_soon": expiring_soon,
                    "last_updated": datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error getting credential summary: {e}")
            return {
                "total_active": 0,
                "by_platform": {},
                "expiring_soon": 0,
                "error": str(e)
            }

# Global credential manager instance
_credential_manager = None

def get_credential_manager() -> CredentialManager:
    """Get global credential manager instance"""
    global _credential_manager
    if _credential_manager is None:
        _credential_manager = CredentialManager()
    return _credential_manager

# Convenience functions for common credential types
def store_api_key(platform: str, name: str, api_key: str, 
                 additional_data: Dict[str, Any] = None) -> str:
    """Store API key credential"""
    manager = get_credential_manager()
    credential_data = {"api_key": api_key}
    if additional_data:
        credential_data.update(additional_data)
    
    return manager.store_credential(
        platform=platform,
        credential_type="api_key",
        name=name,
        credential_data=credential_data
    )

def store_oauth_credentials(platform: str, name: str, 
                          client_id: str, client_secret: str,
                          access_token: str = None, refresh_token: str = None,
                          expires_at: datetime = None) -> str:
    """Store OAuth credentials"""
    manager = get_credential_manager()
    credential_data = {
        "client_id": client_id,
        "client_secret": client_secret
    }
    
    if access_token:
        credential_data["access_token"] = access_token
    if refresh_token:
        credential_data["refresh_token"] = refresh_token
    
    return manager.store_credential(
        platform=platform,
        credential_type="oauth_token",
        name=name,
        credential_data=credential_data,
        expires_at=expires_at
    )

def get_api_key(platform: str, name: str = None) -> Optional[str]:
    """Get API key for platform"""
    manager = get_credential_manager()
    credentials = manager.get_credentials_by_platform(platform)
    
    # Find matching credential
    for cred in credentials:
        if cred.credential_type == "api_key":
            if name is None or cred.name == name:
                data = manager.get_credential(cred.id)
                return data.get("api_key") if data else None
    
    return None

def get_oauth_credentials(platform: str, name: str = None) -> Optional[Dict[str, str]]:
    """Get OAuth credentials for platform"""
    manager = get_credential_manager()
    credentials = manager.get_credentials_by_platform(platform)
    
    # Find matching credential
    for cred in credentials:
        if cred.credential_type == "oauth_token":
            if name is None or cred.name == name:
                return manager.get_credential(cred.id)
    
    return None
