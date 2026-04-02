import json
import asyncio
from typing import Dict, Any, Optional
from openai import AsyncOpenAI
from backend.core.llm.base import BaseLLM
from backend.config.settings import settings
from backend.utils.logger import logger

class OpenAILLM(BaseLLM):
    """OpenAI LLM实现"""

    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url
        )

    async def generate(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            logger.info(f"Sending request to OpenAI, base url: {settings.openai_base_url}, model: {settings.llm_model}, api key: {settings.openai_api_key}")
            # 60秒超时
            response = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model=settings.llm_model,
                    messages=messages,
                    temperature=temperature,
                    extra_body={
                        "enable_thinking": False # 是否开启深度思考
                    }
                ),
                timeout=60
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI generate error: {e}")
            raise

    async def generate_json(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7) -> Dict[str, Any]:
        result = await self.generate(prompt, system_prompt, temperature)
        # 尝试解析JSON
        try:
            # 清理可能的markdown标记
            if "```json" in result:
                result = result.split("```json")[1].split("```")[0].strip()
            elif "```" in result:
                result = result.split("```")[1].strip()
            return json.loads(result)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}, result: {result}")
            raise

    async def chat(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7, response_format: Optional[str] = None) -> str:
        """对话模式生成文本"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            kwargs = {
                "model": settings.llm_model,
                "messages": messages,
                "temperature": temperature,
                "extra_body": {"enable_thinking": False}
            }
            # 支持指定返回格式（如 "json"）
            if response_format:
                # 将 "json" 转换为 "json_object"，因为 OpenAI API 只支持 "json_object" 和 "text"
                format_type = "json_object" if response_format == "json" else response_format
                kwargs["response_format"] = {"type": format_type}

            # 60秒超时
            response = await asyncio.wait_for(
                self.client.chat.completions.create(**kwargs),
                timeout=60
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI chat error: {e}")
            raise