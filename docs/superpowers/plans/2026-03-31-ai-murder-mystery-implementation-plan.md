# AI单人剧本杀项目 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 开发AI驱动的单人剧本杀MVP版本，包含完整实现从案件生成、探案互动到结案复盘的全流程，支持Web端访问，30分钟内完成一局游戏。

**Architecture:** 前后端分离架构，后端使用FastAPI提供RESTful API，抽象会话存储层支持内存/Redis双模式切换，大模型层抽象支持多LLM接入；前端使用React实现单页应用，三栏沉浸式界面设计。

**Tech Stack:** Python 3.10+, FastAPI, loguru, React 18+, 支持多LLM API接入

---

## 项目文件结构
```
AI_jubensha/
├── backend/                  # 后端代码
│   ├── main.py            # FastAPI入口
│   ├── config/            # 配置文件
│   │   ├── settings.py    # 项目配置
│   │   └── prompts.py       # 大模型Prompt模板
│   ├── core/              # 核心业务逻辑
│   │   ├── storage/       # 存储层
│   │   │   ├── base.py    # 存储抽象接口
│   │   │   ├── memory.py  # 内存存储实现
│   │   │   └── redis.py   # Redis存储实现
│   │   ├── llm/           # 大模型层
│   │   │   ├── base.py    # LLM抽象接口
│   │   │   └── factory.py # LLM工厂类
│   │   ├── game/          # 游戏核心逻辑
│   │   │   ├── session.py # 会话管理
│   │   │   ├── case_generator.py # 案件生成
│   │   │   ├── dialogue_handler.py # 对话处理
│   │   │   ├── clue_manager.py # 线索管理
│   │   │   ├── game_controller.py # 游戏控制
│   │   │   └结案模块.py
│   ├── api/               # API路由
│   │   ├── v1/
│   │   │   └── game.py    # 游戏相关接口
│   ├── schemas/          # Pydantic模型
│   │   ├── game.py        # 游戏相关数据结构
│   └── utils/             # 工具类
│       ├── logger.py      # loguru日志配置
├── frontend/              # 前端React代码
├── tests/                 # 测试文件
│   ├── backend/
│   └── frontend/
├── docs/                  # 文档
├── requirements.txt       # Python依赖
└── README.md              # 项目说明
```

---

## 开发任务分解
### 第一阶段：项目初始化与基础架构搭建（P0，3天）

---

#### Task 1: 项目初始化与配置

**Files:**
- Create: `requirements.txt`
- Create: `backend/config/settings.py`
- Create: `backend/utils/logger.py`
- Create: `backend/main.py`
- Test: `tests/backend/test_main.py`

- [ ] **Step 1: 写入依赖清单到requirements.txt**
```txt
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.5.0
loguru>=0.7.2
python-multipart>=0.0.6
redis>=5.0.1
openai>=1.3.0
python-dotenv>=1.0.0
pytest>=7.4.0
```

- [ ] **Step 2: 安装依赖**
Run: `pip install -r requirements.txt`
Expected: All dependencies installed successfully

- [ ] **Step 3: 编写日志配置`backend/utils/logger.py`**
```python
import sys
from pathlib import Path
from loguru import logger

# 日志目录
LOG_DIR = Path("log")
LOG_DIR.mkdir(exist_ok=True)

# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)
logger.add(
    LOG_DIR / "{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="30 days",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG"
)

__all__ = ["logger"]
```

- [ ] **Step 4: 编写配置文件`backend/config/settings.py`**
```python
from pydantic_settings import BaseSettings
from enum import Enum

class StorageType(str, Enum):
    MEMORY = "memory"
    REDIS = "redis"

class Settings(BaseSettings):
    # 项目名称: str = "AI Murder Mystery"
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
    openai_api_key: str = ""
    openai_base_url: str = ""
    
    # 游戏配置
    max_game_time: int = 1800  # 30分钟
    max_rounds: int = 100
    max_accuse_attempts: int = 2

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
```

- [ ] **Step 5: 编写FastAPI入口`backend/main.py`**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.utils.logger import logger
from backend.config.settings import settings

app = FastAPI(title=settings.项目名称, version=settings.版本)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    logger.info("Health check requested")
    return {"code": 0, "msg": "success", "data": {"status": "ok", "version": settings.版本}}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)
```

- [ ] **Step 6: 编写测试文件`tests/backend/test_main.py`**
```python
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert data["data"]["status"] == "ok"
```

- [ ] **Step 7: 运行测试验证通过**
Run: `pytest tests/backend/test_main.py -v`
Expected: PASS

- [ ] **Step 8: 提交代码**
```bash
git add requirements.txt backend/config/settings.py backend/utils/logger.py backend/main.py tests/backend/test_main.py
git commit -m "feat: project initialization and basic configuration"
```

---

#### Task 2: 抽象存储层实现

**Files:**
- Create: `backend/core/storage/base.py`
- Create: `backend/core/storage/memory.py`
- Create: `backend/core/storage/redis.py`
- Test: `tests/backend/core/storage/test_storage.py`

- [ ] **Step 1: 编写存储抽象接口`backend/core/storage/base.py`**
```python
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
```

- [ ] **Step 2: 编写内存存储实现`backend/core/storage/memory.py`**
```python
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
```

- [ ] **Step 3: 编写Redis存储实现`backend/core/storage/redis.py`**
```python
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
```

- [ ] **Step 4: 编写存储工厂类`backend/core/storage/__init__.py`**
```python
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
```

- [ ] **Step 5: 编写测试文件`tests/backend/core/storage/test_storage.py`**
```python
import pytest
import asyncio
from backend.core.storage.memory import MemoryStorage

@pytest.mark.asyncio
async def test_memory_storage_basic():
    storage = MemoryStorage()
    
    # Test set and get
    await storage.set("test_key", "test_value")
    assert await storage.get("test_key") == "test_value"
    
    # Test exists
    assert await storage.exists("test_key") == True
    assert await storage.exists("non_exist") == False
    
    # Test delete
    await storage.delete("test_key")
    assert await storage.get("test_key") == None
    
    # Test expire
    await storage.set("expire_key", "expire_value", expire=1)
    assert await storage.get("expire_key") == "expire_value"
    await asyncio.sleep(1.1)
    assert await storage.get("expire_key") == None
```

- [ ] **Step 6: 运行测试验证通过**
Run: `pytest tests/backend/core/storage/test_storage.py -v`
Expected: PASS

- [ ] **Step 7: 提交代码**
```bash
git add backend/core/storage/ tests/backend/core/storage/
git commit -m "feat: implement abstract storage layer with memory and redis implementations"
```

---

#### Task 3: LLM抽象层与Prompt模板

**Files:**
- Create: `backend/config/prompts.py`
- Create: `backend/core/llm/base.py`
- Create: `backend/core/llm/factory.py`
- Test: `tests/backend/core/llm/test_llm.py`

- [ ] **Step 1: 编写Prompt模板`backend/config/prompts.py`**
```python
# 案件生成Prompt
CASE_GENERATION_PROMPT = """
你是专业的剧本杀编剧，请生成一个完整的单人推理案件：
要求：
1. 案件类型：现代都市悬疑杀人案
2. 嫌疑人数量：3-5人，每人有完整的背景、动机、时间线
3. 真凶只有1个，作案手法逻辑自洽，有明确的物证支持
4. 证据链完整，所有线索足以推理出真凶
5. 整体难度中等，适合普通人30分钟内破解
6. 输出格式：JSON，包含：
{
  "case_info": {
    "死者信息": "string",
    "死因": "string",
    "死亡时间": "string",
    "案发地点": "string"
  },
  "suspects": [
    {
      "id": "string",
      "姓名": "string",
      "年龄": "int",
      "身份": "string",
      "背景介绍": "string",
      "杀人动机": "string",
      "当晚时间线": "string",
      "是否真凶": "bool"
    }
  ],
  "clues": [
    {
      "id": "string",
      "线索内容": "string",
      "线索类型": "string",
      "所属地点/所属人物": "string",
      "是否关键线索": "bool"
    }
  ],
  "truth": "string"
}
"""

# 对话互动Prompt
DIALOGUE_PROMPT = """
你现在在扮演剧本杀中的{角色名}，你的人设是：{人物背景}
当前案件背景：{案件信息}
其他在场人员：{其他嫌疑人列表}
已收集线索：{已获得的线索列表}
对话历史：{最近10轮对话}

请严格按照你的人设进行回复，要求：
1. 如果你是真凶，请合理掩盖你的作案行为，不要自爆
2. 只说你这个角色应该知道的信息，不要说上帝视角的内容
3. 回复符合当前语境和你的性格，不要超过200字
4. 如果用户要求你安静/不要说话，请直接回复"好的"
"""

# 结案复盘Prompt
CASE_CLOSING_PROMPT = """
用户指认的凶手是：{user_guess}
真凶是：{real_killer}
完整案件真相：{truth}
用户探案过程：{对话历史摘要}

请生成结案报告：
1. 首先判断用户是否指认正确，给出明确反馈
2. 然后完整叙述案件真相
3. 最后点评用户的探案表现，指出做得好的地方和遗漏的线索
输出格式为JSON：
{
  "is_correct": "bool",
  "feedback": "string",
  "truth": "string",
  "comments": "string"
}
"""
```

- [ ] **Step 2: 编写LLM抽象接口`backend/core/llm/base.py`**
```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseLLM(ABC):
    """LLM抽象基类"""
    
    @abstractmethod
    async def generate(self, prompt: str, system_prompt: str = None, temperature: float = 0.7) -> str:
        """生成文本"""
        pass
    
    @abstractmethod
    async def generate_json(self, prompt: str, system_prompt: str = None, temperature: float = 0.7) -> Dict[str, Any]:
        """生成JSON格式数据"""
        pass
```

- [ ] **Step 3: 编写OpenAI实现`backend/core/llm/providers/openai.py`**
```python
import json
from typing import Dict, Any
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
    
    async def generate(self, prompt: str, system_prompt: str = None, temperature: float = 0.7) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                temperature=temperature
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI generate error: {e}")
            raise
    
    async def generate_json(self, prompt: str, system_prompt: str = None, temperature: float = 0.7) -> Dict[str, Any]:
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
```

- [ ] **Step 4: 编写LLM工厂类`backend/core/llm/factory.py`**
```python
from backend.config.settings import settings
from backend.core.llm.base import BaseLLM

def get_llm() -> BaseLLM:
    """获取LLM实例"""
    if settings.llm_provider == "openai":
        from backend.core.llm.providers.openai import OpenAILLM
        return OpenAILLM()
    else:
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")

llm = get_llm()

__all__ = ["llm", "BaseLLM", "get_llm"]
```

- [ ] **Step 5: 提交代码**
```bash
git add backend/config/prompts.py backend/core/llm/
git commit -m "feat: implement LLM abstraction layer and prompt templates"
```

---

### 第二阶段：后端核心业务逻辑开发（P0，3天）

#### Task 4: 数据模型定义
**Files:**
- Create: `backend/schemas/game.py`

- [ ] **Step 1: 编写Pydantic数据模型`backend/schemas/game.py`**
```python
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from enum import Enum

class GameStatus(str, Enum):
    PLAYING = "playing"
    FINISHED = "finished"
    FAILED = "failed"

class CaseInfo(BaseModel):
    死者信息: str
    死因: str
    死亡时间: str
    案发地点: str

class Suspect(BaseModel):
    id: str
    姓名: str
    年龄: int
    身份: str
    背景介绍: str
    杀人动机: str
    当晚时间线: str
    是否真凶: bool

class Clue(BaseModel):
    id: str
    线索内容: str
    线索类型: str  # "证词" / "物证"
    所属地点_所属人物: str = Field(alias="所属地点/所属人物")
    是否关键线索: bool

class CaseData(BaseModel):
    case_info: CaseInfo
    suspects: List[Suspect]
    clues: List[Clue]
    truth: str

class GameSession(BaseModel):
    session_id: str
    case_data: CaseData
    dialogue_history: List[Dict[str, str]] = []
    collected_clues: List[str] = []
    current_round: int = 0
    start_time: float
    remaining_time: int
    accuse_attempts: int = 0
    status: GameStatus = GameStatus.PLAYING

# 请求模型
class StartGameRequest(BaseModel):
    pass

class SendMessageRequest(BaseModel):
    session_id: str
    message: str

class AccuseRequest(BaseModel):
    session_id: str
    suspect_id: str
    reason: str

# 响应模型
class StartGameResponse(BaseModel):
    session_id: str
    case_intro: str
    suspects: List[Dict[str, str]]
    max_time: int
    max_round: int

class SendMessageResponse(BaseModel):
    from_: str = Field(alias="from")
    content: str
    new_clues: List[Dict[str, Any]]
    round: int
    game_status: GameStatus

class ClueResponse(BaseModel):
    clues: List[Dict[str, Any]]

class AccuseResponse(BaseModel):
    is_correct: bool
    report: str
    truth: str
    stats: Dict[str, Any]
```

- [ ] **Step 2: 提交代码**
```bash
git add backend/schemas/game.py
git commit -m "feat: define game data models"
```

---

#### Task 5: 案件生成模块开发
**Files:**
- Create: `backend/core/game/case_generator.py`
- Test: `tests/backend/core/game/test_case_generator.py`

- [ ] **Step 1: 编写案件生成逻辑`backend/core/game/case_generator.py`**
```python
from backend.core.llm.factory import llm
from backend.config.prompts import CASE_GENERATION_PROMPT
from backend.schemas.game import CaseData
from backend.utils.logger import logger

async def generate_case() -> CaseData:
    """生成完整案件"""
    logger.info("Generating new case...")
    
    case_json = await llm.generate_json(CASE_GENERATION_PROMPT, temperature=0.8)
    case_data = CaseData(**case_json)
    
    logger.info(f"Generated case with {len(case_data.suspects)} suspects, {len(case_data.clues)} clues")
    return case_data

def generate_case_intro(case_data: CaseData) -> str:
    """生成案件开场介绍"""
    intro = f"【系统提示】你是刑侦队长林默，现在站在{case_data.case_info.案发地点}，地上是{case_data.case_info.死者信息}的尸体，死亡时间大概在{case_data.case_info.死亡时间}。\n"
    intro += "旁边站着几个惊魂未定的嫌疑人：\n"
    for suspect in case_data.suspects:
        intro += f"▫️ {suspect.姓名}（{suspect.年龄}岁，{suspect.身份}）\n"
    intro += "\n说说你想先做什么？"
    return intro
```

- [ ] **Step 2: 提交代码**
```bash
git add backend/core/game/case_generator.py
git commit -m "feat: implement case generation module"
```

---

#### Task 6: 会话管理模块开发
**Files:**
- Create: `backend/core/game/session.py`
- Test: `tests/backend/core/game/test_session.py`

- [ ] **Step 1: 编写会话管理逻辑`backend/core/game/session.py`**
```python
import uuid
import time
from typing import Optional
from backend.core.storage import storage
from backend.schemas.game import GameSession, CaseData, GameStatus
from backend.config.settings import settings
from backend.utils.logger import logger

SESSION_PREFIX = "game:session:"
SESSION_EXPIRE = 3600  # 会话过期时间1小时

async def create_session(case_data: CaseData) -> GameSession:
    """创建新游戏会话"""
    session_id = str(uuid.uuid4())
    now = time.time()
    
    session = GameSession(
        session_id=session_id,
        case_data=case_data,
        start_time=now,
        remaining_time=settings.max_game_time
    )
    
    # 保存到存储
    await storage.set(
        f"{SESSION_PREFIX}{session_id}",
        session.model_dump(),
        expire=SESSION_EXPIRE
    )
    
    logger.info(f"Created new game session: {session_id}")
    return session

async def get_session(session_id: str) -> Optional[GameSession]:
    """获取会话"""
    data = await storage.get(f"{SESSION_PREFIX}{session_id}")
    if not data:
        return None
    return GameSession(**data)

async def save_session(session: GameSession) -> None:
    """保存会话"""
    await storage.set(
        f"{SESSION_PREFIX}{session.session_id}",
        session.model_dump(),
        expire=SESSION_EXPIRE
    )

async def delete_session(session_id: str) -> None:
    """删除会话"""
    await storage.delete(f"{SESSION_PREFIX}{session_id}")
```

- [ ] **Step 2: 提交代码**
```bash
git add backend/core/game/session.py
git commit -m "feat: implement session management module"
```

---

#### Task 7: 对话处理模块开发
**Files:**
- Create: `backend/core/game/dialogue_handler.py`
- Test: `tests/backend/core/game/test_dialogue_handler.py`

- [ ] **Step 1: 编写对话处理逻辑`backend/core/game/dialogue_handler.py`**
```python
import re
from typing import Tuple, List, Dict
from backend.core.llm.factory import llm
from backend.config.prompts import DIALOGUE_PROMPT
from backend.schemas.game import GameSession, Clue
from backend.utils.logger import logger

def parse_message(message: str) -> Tuple[Tuple[str, str]]:
    """解析用户消息，判断是否@某人
    返回: (target_name, content)
    """
    # 匹配@格式
    match = re.match(r'@([^\\s]+)\\s*(.*)', message)
    if match:
        return (match.group(1), match.group(2))
    return (None, message)

async def process_dialogue(session: GameSession, user_message: str) -> Tuple[str, str, List[Clue]]:
    """处理用户对话
    返回: (speaker, reply, new_clues)
    """
    target_name, content = parse_message(user_message)
    logger.info(f"Processing dialogue: target={target_name}, content={content}")
    
    # 构造Prompt
    other_suspects = [s.姓名 for s in session.case_data.suspects if s.姓名 != target_name]
    collected_clues = [c for c in session.case_data.clues if c.id in session.collected_clues]
    
    prompt = DIALOGUE_PROMPT.format(
        角色名=target_name,
        人物背景=next(s.背景介绍 for s in session.case_data.suspects if s.姓名 == target_name),
        案件信息=session.case_data.case_info.model_dump_json(),
        其他嫌疑人列表=", ".join(other_suspects),
        已获得的线索列表="\n".join([c.线索内容 for c in collected_clues]),
        最近10轮对话="\n".join([f"{msg['role']}: {msg['content']}" for msg in session.dialogue_history[-10:]])
    )
    
    # 调用LLM生成回复
    reply = await llm.generate(prompt, temperature=0.7)
    
    # 检查是否有新线索（简单匹配，后续可优化）
    new_clues = []
    # TODO: 实现线索提取逻辑
    
    # 保存对话历史
    session.dialogue_history.append({"role": "user", "content": user_message})
    session.dialogue_history.append({"role": target_name, "content": reply})
    session.current_round += 1
    
    return (target_name, reply, new_clues)
```

- [ ] **Step 2: 提交代码**
```bash
git add backend/core/game/dialogue_handler.py
git commit -m "feat: implement dialogue handling module"
```

---

#### Task 8: 线索管理与游戏控制模块开发
**Files:**
- Create: `backend/core/game/clue_manager.py`
- Create: `backend/core/game/game_controller.py`

- [ ] **Step 1: 编写线索管理逻辑`backend/core/game/clue_manager.py`**
```python
from typing import List, Dict
from backend.schemas.game import GameSession, Clue

def get_all_clues(session: GameSession) -> List[Dict]:
    """获取所有已收集的线索"""
    collected = []
    for clue_id in session.collected_clues:
        clue = next(c for c in session.case_data.clues if c.id == clue_id)
        collected.append({
            "id": clue.id,
            "name": clue.线索内容[:20] + "..." if len(clue.线索内容) > 20 else clue.线索内容,
            "content": clue.线索内容,
            "type": clue.线索类型,
            "location": clue.所属地点_所属人物,
            "is_new": False  # 后续可实现新线索标记逻辑
        })
    return collected

def add_clue(session: GameSession, clue_id: str) -> bool:
    """添加线索到已收集列表"""
    if clue_id not in session.collected_clues:
        session.collected_clues.append(clue_id)
        return True
    return False
```

- [ ] **Step 2: 编写游戏控制逻辑`backend/core/game/game_controller.py`**
```python
import time
from backend.schemas.game import GameSession, GameStatus
from backend.config.settings import settings
from backend.utils.logger import logger

def update_game_time(session: GameSession) -> None:
    """更新游戏剩余时间"""
    elapsed = int(time.time() - session.start_time)
    session.remaining_time = max(0, settings.max_game_time - elapsed)
    
    # 检查是否超时
    if session.remaining_time <= 0:
        session.status = GameStatus.FINISHED
        logger.info(f"Session {session.session_id} timed out")

def check_game_end(session: GameSession) -> bool:
    """检查游戏是否结束"""
    update_game_time(session)
    return (
        session.status != GameStatus.PLAYING or
        session.current_round >= settings.max_rounds or
        session.accuse_attempts >= settings.max_accuse_attempts
    )
```

- [ ] **Step 3: 提交代码**
```bash
git add backend/core/game/clue_manager.py backend/core/game/game_controller.py
git commit -m "feat: implement clue manager and game controller modules"
```

---

#### Task 9: 结案模块开发
**Files:**
- Create: `backend/core/game/case_closing.py`

- [ ] **Step 1: 编写结案逻辑`backend/core/game/case_closing.py`**
```python
from backend.core.llm.factory import llm
from backend.config.prompts import CASE_CLOSING_PROMPT
from backend.schemas.game import GameSession
from backend.utils.logger import logger

async def process_accusation(session: GameSession, suspect_id: str, reason: str) -> dict:
    """处理用户指认"""
    session.accuse_attempts += 1
    
    # 找到用户指认的嫌疑人
    suspect = next(s for s in session.case_data.suspects if s.id == suspect_id)
    real_killer = next(s for s in session.case_data.suspects if s.是否真凶)
    
    # 调用LLM生成结案报告
    prompt = CASE_CLOSING_PROMPT.format(
        user_guess=suspect.姓名,
        real_killer=real_killer.姓名,
        truth=session.case_data.truth,
        对话历史摘要="\n".join([f"{msg['role']}: {msg['content']}" for msg in session.dialogue_history])
    )
    
    report = await llm.generate_json(prompt)
    
    # 统计数据
    elapsed = int(time.time() - session.start_time)
    stats = {
        "time_used": elapsed,
        "round_used": session.current_round,
        "clue_rate": len(session.collected_clues) / len(session.case_data.clues),
        "accuracy": 0.8  # TODO: 实现准确率计算逻辑
    }
    
    session.status = "finished" if report["is_correct"] or session.accuse_attempts >= 2 else "playing"
    
    return {
        "is_correct": report["is_correct"],
        "report": report["feedback"],
        "truth": report["truth"],
        "stats": stats
    }
```

- [ ] **Step 2: 提交代码**
```bash
git add backend/core/game/case_closing.py
git commit -m "feat: implement case closing module"
```

---

#### Task 10: API接口开发
**Files:**
- Create: `backend/api/v1/game.py`
- Modify: `backend/main.py`

- [ ] **Step 1: 编写游戏API接口`backend/api/v1/game.py`**
```python
from fastapi import APIRouter, HTTPException
from backend.schemas.game import (
    StartGameRequest, StartGameResponse,
    SendMessageRequest, SendMessageResponse,
    AccuseRequest, AccuseResponse,
    ClueResponse, GameStatus
)
from backend.core.game.case_generator import generate_case, generate_case_intro
from backend.core.game.session import create_session, get_session, save_session
from backend.core.game.dialogue_handler import process_dialogue
from backend.core.game.clue_manager import get_all_clues
from backend.core.game.game_controller import check_game_end
from backend.core.game.case_closing import process_accusation
from backend.utils.logger import logger

router = APIRouter(prefix="/api/game", tags=["game"])

@router.post("/start", response_model=StartGameResponse)
async def start_game(request: StartGameRequest):
    """开始新游戏"""
    try:
        # 生成案件
        case_data = await generate_case()
        # 创建会话
        session = await create_session(case_data)
        # 生成案件介绍
        case_intro = generate_case_intro(case_data)
        # 构造嫌疑人列表
        suspects = [
            {
                "id": s.id,
                "name": s.姓名,
                "identity": s.身份,
                "desc": s.背景介绍[:50] + "..."
            } for s in case_data.suspects
        ]
        
        return StartGameResponse(
            session_id=session.session_id,
            case_intro=case_intro,
            suspects=suspects,
            max_time=1800,
            max_round=100
        )
    except Exception as e:
        logger.error(f"Start game error: {e}")
        raise HTTPException(status_code=500, detail="Failed to start game")

@router.post("/send_message", response_model=SendMessageResponse)
async def send_message(request: SendMessageRequest):
    """发送消息"""
    session = await get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if check_game_end(session):
        raise HTTPException(status_code=400, detail="Game has ended")
    
    try:
        speaker, reply, new_clues = await process_dialogue(session, request.message)
        await save_session(session)
        
        return SendMessageResponse(
            from=speaker,
            content=reply,
            new_clues=[],
            round=session.current_round,
            game_status=session.status
        )
    except Exception as e:
        logger.error(f"Send message error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process message")

@router.get("/clues", response_model=ClueResponse)
async def get_clues(session_id: str):
    """获取线索列表"""
    session = await get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    clues = get_all_clues(session)
    return ClueResponse(clues=clues)

@router.post("/accuse", response_model=AccuseResponse)
async def accuse(request: AccuseRequest):
    """指认凶手"""
    session = await get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        result = await process_accusation(session, request.suspect_id, request.reason)
        await save_session(session)
        return AccuseResponse(**result)
    except Exception as e:
        logger.error(f"Accuse error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process accusation")

@router.get("/status")
async def get_game_status(session_id: str):
    """获取游戏状态"""
    session = await get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    check_game_end(session)
    return {
        "code": 0,
        "msg": "success",
        "data": {
            "game_status": session.status,
            "remaining_time": session.remaining_time,
            "current_round": session.current_round
        }
    }
```

- [ ] **Step 2: 修改`backend/main.py`注册路由**
```python
from backend.api.v1.game import router as game_router

# ... 现有代码 ...

app.include_router(game_router)
```

- [ ] **Step 3: 提交代码**
```bash
git add backend/api/v1/game.py backend/main.py
git commit -m "feat: implement game API endpoints"
```

---

### 第三阶段：前端开发（P0，3天）
#### Task 11: 前端项目初始化
#### Task 12: 首页开发
#### Task 13: 游戏主界面开发
#### Task 14: 结案报告页开发
#### Task 15: 前后端联调

---

### 第四阶段：测试与优化（P1，2天）
#### Task 16: 核心流程测试
#### Task 17: AI行为规则校验
#### Task 18: 性能优化

---

### 第五阶段：可选功能开发（P2，2天）
#### Task 19: 个人中心页开发
#### Task 20: 分享功能开发

---

## 自测清单
- [ ] 核心流程通：从开局到结案完整走通
- [ ] AI角色行为符合规则：人设一致、服从指令、真凶不自爆
- [ ] 案件逻辑自洽：证据链完整，可推理出真凶
- [ ] 体验流畅：响应时间<5秒，界面操作符合直觉
- [ ] 一局游戏时长控制在30分钟内
