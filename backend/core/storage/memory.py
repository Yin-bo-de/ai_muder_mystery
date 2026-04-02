import asyncio
from typing import Any, Optional
from datetime import datetime, timedelta
from backend.core.storage.base import BaseStorage

class MemoryStorage(BaseStorage):
    """内存存储实现"""

    def __init__(self):
        self._storage = {}
        self._expire = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            # 检查是否过期
            if key in self._expire:
                if datetime.now() > self._expire[key]:
                    del self._storage[key]
                    del self._expire[key]
                    return None
            return self._storage.get(key)

    async def set(self, key: str, value: Any, expire: Optional[int] = None) -> None:
        async with self._lock:
            self._storage[key] = value
            if expire:
                self._expire[key] = datetime.now() + timedelta(seconds=expire)
            elif key in self._expire:
                del self._expire[key]

    async def delete(self, key: str) -> None:
        async with self._lock:
            if key in self._storage:
                del self._storage[key]
            if key in self._expire:
                del self._expire[key]

    async def exists(self, key: str) -> bool:
        async with self._lock:
            if key in self._expire and datetime.now() > self._expire[key]:
                del self._storage[key]
                del self._expire[key]
                return False
            return key in self._storage
