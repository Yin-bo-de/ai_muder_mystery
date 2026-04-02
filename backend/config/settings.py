from pydantic_settings import BaseSettings
from enum import Enum
from pathlib import Path

# 确保从项目根目录读取.env文件
# settings.py在backend/config目录下，需要向上两级找到项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent
ENV_FILE = PROJECT_ROOT / ".env"

class StorageType(str, Enum):
    MEMORY = "memory"
    REDIS = "redis"

class Settings(BaseSettings):
    # 项目配置
    项目名称: str = "AI Murder Mystery"
    版本: str = "1.0.0"
    环境: str = "development"

    # 服务配置
    host: str = "0.0.0.0"
    port: int = 8000

    # 存储配置
    storage_type: StorageType = StorageType.MEMORY
    redis_url: str = "redis://localhost:6379/0"

    # LLM配置
    llm_provider: str = "openai"  # openai/claude/zhipu
    llm_model: str = "gpt-4o"  # LLM模型名称
    openai_api_key: str = ""
    openai_base_url: str = ""

    # 游戏配置
    max_game_time: int = 1800  # 30分钟
    max_rounds: int = 100
    max_accuse_attempts: int = 2

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"
        case_sensitive = False

settings = Settings()
print(settings)
