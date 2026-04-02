from typing import Any, Optional
import json
import redis.asyncio as redis
from backend.core.storage.base import BaseStorage
from backend.config.settings import settings

class RedisStorage(BaseStorage):
    """Redis存储实现"""

    def __init__(self):
        self._client = redis.from_url(settings.redis_url, decode_responses=False)

    async def get(self, key: str) -> Optional[Any]:
        value = await self._client.get(key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

    async def set(self, key: str, value: Any, expire: Optional[int] = None) -> None:
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        if expire:
            await self._client.setex(key, expire, value)
        else:
            await self._client.set(key, value)

    async def delete(self, key: str) -> None:
        await self._client.delete(key)

    async def exists(self, key: str) -> bool:
        return await self._client.exists(key) > 0
