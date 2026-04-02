from abc import ABC, abstractmethod
from typing import Any, Optional

class BaseStorage(ABC):
    """存储抽象基类"""

    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """获取值"""
        pass

    @abstractmethod
    async def set(self, key: str, value: Any, expire: Optional[int] = None) -> None:
        """设置值"""
        pass

    @abstractmethod
    async def delete(self, key: str) -> None:
        """删除值"""
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        pass
