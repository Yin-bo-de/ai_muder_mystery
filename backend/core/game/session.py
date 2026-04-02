"""
游戏会话管理模块
负责游戏会话的创建、获取、保存和删除操作
"""
import uuid
import time
from typing import Optional
from loguru import logger

from backend.core.storage import storage
from backend.schemas.game import GameSession, CaseData, GameStatus
from backend.config.settings import settings

# 会话存储前缀
SESSION_PREFIX = "game:session:"
# 会话过期时间（秒）
SESSION_EXPIRE = 3600


async def create_session(case_data: CaseData) -> GameSession:
    """
    创建新的游戏会话

    Args:
        case_data: 案件数据

    Returns:
        GameSession: 创建的游戏会话对象
    """
    # 生成唯一会话ID
    session_id = str(uuid.uuid4())

    # 创建会话对象
    session = GameSession(
        session_id=session_id,
        case_data=case_data,
        start_time=time.time(),
        remaining_time=settings.max_game_time,
        status=GameStatus.PLAYING
    )

    # 保存到存储
    await save_session(session)

    logger.info(f"Created new game session: {session_id}")
    return session


async def get_session(session_id: str) -> Optional[GameSession]:
    """
    根据会话ID获取游戏会话

    Args:
        session_id: 会话ID

    Returns:
        Optional[GameSession]: 游戏会话对象，如果不存在则返回None
    """
    key = f"{SESSION_PREFIX}{session_id}"

    try:
        session_data = await storage.get(key)
        if session_data:
            logger.debug(f"Retrieved game session: {session_id}")
            return GameSession.model_validate(session_data, by_alias=True)

        logger.warning(f"Game session not found: {session_id}")
        return None
    except Exception as e:
        logger.error(f"Error retrieving session {session_id}: {str(e)}")
        return None


async def save_session(session: GameSession) -> None:
    """
    保存游戏会话到存储

    Args:
        session: 游戏会话对象
    """
    key = f"{SESSION_PREFIX}{session.session_id}"

    try:
        # 转换为字典格式存储（使用alias保持与LLM输出格式一致）
        session_dict = session.model_dump(by_alias=True)
        await storage.set(key, session_dict, expire=SESSION_EXPIRE)
        logger.debug(f"Saved game session: {session.session_id}")
    except Exception as e:
        logger.error(f"Error saving session {session.session_id}: {str(e)}")
        raise


async def delete_session(session_id: str) -> None:
    """
    删除游戏会话

    Args:
        session_id: 会话ID
    """
    key = f"{SESSION_PREFIX}{session_id}"

    try:
        await storage.delete(key)
        logger.info(f"Deleted game session: {session_id}")
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {str(e)}")
        raise


async def session_exists(session_id: str) -> bool:
    """
    检查会话是否存在

    Args:
        session_id: 会话ID

    Returns:
        bool: 会话存在返回True，否则返回False
    """
    key = f"{SESSION_PREFIX}{session_id}"

    try:
        exists = await storage.exists(key)
        return exists
    except Exception as e:
        logger.error(f"Error checking session existence {session_id}: {str(e)}")
        return False
