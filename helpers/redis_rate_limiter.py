"""
Redis-based distributed rate limiter.
Implements token bucket algorithm for distributed rate limiting.
"""

import time
import asyncio
from typing import Optional
from helpers.redis_client import redis_client
from helpers.logging_config import logger


class RedisRateLimiter:
    """Distributed rate limiter using Redis token bucket."""

    def __init__(self, key_prefix: str = "ratelimit"):
        self.key_prefix = key_prefix
        self.redis = redis_client.get_client()

    def _get_bucket_key(self, key: str) -> str:
        """Get Redis key for rate limit bucket."""
        return f"{self.key_prefix}:{key}"

    async def check_limit(self, key: str, limit: int, window_seconds: int) -> tuple[bool, float]:
        """
        Check if rate limit is exceeded.
        Returns (allowed, retry_after_seconds)
        """
        if not self.redis:
            # Fallback to allow if Redis unavailable
            return True, 0.0

        bucket_key = self._get_bucket_key(key)
        now = time.time()

        try:
            # Use Redis pipeline for atomic operations
            pipe = self.redis.pipeline()

            # Remove old entries outside the window
            pipe.zremrangebyscore(bucket_key, 0, now - window_seconds)

            # Count current requests in window
            pipe.zcard(bucket_key)

            # Execute pipeline
            _, count = pipe.execute()

            if count >= limit:
                # Calculate when next request can be made
                # Get the oldest timestamp that would be kept
                oldest_allowed = now - window_seconds
                retry_after = max(0, oldest_allowed - (now - window_seconds))
                return False, retry_after

            return True, 0.0

        except Exception as e:
            logger.error("Rate limit check failed", key=key, error=str(e))
            # Allow on error to avoid blocking
            return True, 0.0

    async def record_request(self, key: str, window_seconds: int) -> bool:
        """Record a request in the rate limit bucket."""
        if not self.redis:
            return True

        bucket_key = self._get_bucket_key(key)
        now = time.time()
        score = now

        try:
            # Add timestamp to sorted set
            self.redis.zadd(bucket_key, {str(score): score})

            # Set expiration on the key (cleanup old data)
            self.redis.expire(bucket_key, window_seconds * 2)

            return True

        except Exception as e:
            logger.error("Rate limit record failed", key=key, error=str(e))
            return False

    async def wait_for_limit(
        self,
        key: str,
        limit: int,
        window_seconds: int,
        callback: Optional[callable] = None
    ) -> bool:
        """
        Wait until rate limit allows the request.
        Returns True if request was allowed, False if timed out.
        """
        while True:
            allowed, retry_after = await self.check_limit(key, limit, window_seconds)

            if allowed:
                await self.record_request(key, window_seconds)
                return True

            if callback:
                msg = f"Rate limit exceeded for {key}, waiting {retry_after:.1f}s"
                if not await callback(msg, key, limit, retry_after):
                    return False

            await asyncio.sleep(min(retry_after, 1.0))  # Don't sleep too long


# Global rate limiter instance
redis_rate_limiter = RedisRateLimiter()