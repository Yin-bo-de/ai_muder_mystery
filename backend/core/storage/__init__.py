from backend.config.settings import settings, StorageType
from backend.core.storage.base import BaseStorage
from backend.core.storage.memory import MemoryStorage
from backend.core.storage.redis import RedisStorage

def get_storage() -> BaseStorage:
    """获取存储实例"""
    if settings.storage_type == StorageType.MEMORY:
        return MemoryStorage()
    elif settings.storage_type == StorageType.REDIS:
        return RedisStorage()
    else:
        raise ValueError(f"Unsupported storage type: {settings.storage_type}")

storage = get_storage()

__all__ = ["storage", "BaseStorage", "get_storage"]
