from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class BaseLLM(ABC):
    """LLM抽象基类"""

    @abstractmethod
    async def generate(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7) -> str:
        """生成文本"""
        pass

    @abstractmethod
    async def generate_json(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7) -> Dict[str, Any]:
        """生成JSON格式数据"""
        pass

    @abstractmethod
    async def chat(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7, response_format: Optional[str] = None) -> str:
        """对话模式生成文本"""
        pass
