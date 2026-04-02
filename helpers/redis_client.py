"""
Redis client for distributed state management.
Provides connection pooling and distributed primitives.
"""

import redis
from typing import Optional, Any
from helpers import settings
from helpers.logging_config import logger

class RedisClient:
    """Singleton Redis client with connection pooling."""

    _instance: Optional['RedisClient'] = None
    _client: Optional[redis.Redis] = None

    def __init__(self):
        self._connect()

    def _connect(self):
        """Establish Redis connection."""
        try:
            redis_url = settings.get_settings().get("redis_url", "redis://localhost:6379")
            self._client = redis.from_url(redis_url, decode_responses=True)
            # Test connection
            self._client.ping()
            logger.info("Connected to Redis", redis_url=redis_url)
        except Exception as e:
            logger.warning("Failed to connect to Redis, falling back to in-memory", error=str(e))
            self._client = None

    @classmethod
    def get_instance(cls) -> 'RedisClient':
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_client(self) -> Optional[redis.Redis]:
        """Get Redis client, or None if unavailable."""
        return self._client

    def is_available(self) -> bool:
        """Check if Redis is available."""
        return self._client is not None

    def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        """Set key-value with optional expiration."""
        if not self._client:
            return False
        try:
            return bool(self._client.set(key, value, ex=ex))
        except Exception as e:
            logger.error("Redis set failed", key=key, error=str(e))
            return False

    def get(self, key: str) -> Optional[str]:
        """Get value by key."""
        if not self._client:
            return None
        try:
            return self._client.get(key)
        except Exception as e:
            logger.error("Redis get failed", key=key, error=str(e))
            return None

    def delete(self, key: str) -> bool:
        """Delete key."""
        if not self._client:
            return False
        try:
            return bool(self._client.delete(key))
        except Exception as e:
            logger.error("Redis delete failed", key=key, error=str(e))
            return False

    def lock(self, name: str, timeout: int = 30) -> Optional['RedisLock']:
        """Acquire a distributed lock."""
        if not self._client:
            return None
        try:
            return RedisLock(self._client, name, timeout)
        except Exception as e:
            logger.error("Redis lock acquisition failed", name=name, error=str(e))
            return None

class RedisLock:
    """Distributed lock using Redis."""

    def __init__(self, client: redis.Redis, name: str, timeout: int = 30):
        self.client = client
        self.name = f"lock:{name}"
        self.timeout = timeout
        self.lock = client.lock(self.name, timeout=timeout)

    def acquire(self, blocking: bool = True, timeout: Optional[float] = None) -> bool:
        """Acquire the lock."""
        try:
            return self.lock.acquire(blocking=blocking, timeout=timeout)
        except Exception as e:
            logger.error("Lock acquisition failed", name=self.name, error=str(e))
            return False

    def release(self) -> None:
        """Release the lock."""
        try:
            self.lock.release()
        except Exception as e:
            logger.error("Lock release failed", name=self.name, error=str(e))

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()

# Global instance
redis_client = RedisClient.get_instance()