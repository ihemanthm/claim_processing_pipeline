"""Redis caching utilities"""
import redis
import json
from typing import Any, Optional
from app.config import settings


class RedisCache:
    """Redis cache wrapper"""
    
    def __init__(self):
        self.redis_client = redis.from_url(settings.redis_url)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        value = self.redis_client.get(key)
        if value:
            return json.loads(value)
        return None
    
    def set(self, key: str, value: Any, ttl_seconds: int = 3600) -> bool:
        """Set value in cache with TTL"""
        try:
            self.redis_client.setex(
                key,
                ttl_seconds,
                json.dumps(value)
            )
            return True
        except Exception:
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            self.redis_client.delete(key)
            return True
        except Exception:
            return False
    
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        return self.redis_client.exists(key) > 0


cache = RedisCache()
