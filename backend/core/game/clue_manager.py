"""
线索管理模块
负责管理游戏中线索的收集、查询和验证
"""
from typing import List, Dict, Optional
import random
import time
from backend.utils.logger import logger

from backend.schemas.game import GameSession, Clue
from backend.config.settings import settings


def get_all_clues(session: GameSession) -> List[Dict]:
    """
    获取当前会话中所有已收集的线索

    Args:
        session: 游戏会话对象，包含玩家当前的游戏状态

    Returns:
        List[Dict]: 已收集线索的列表，每个线索包含id、名称、描述、类型、位置等信息

    Raises:
        ValueError: 当session无效时抛出
    """
    if not session or not isinstance(session, GameSession):
        logger.error("无效的游戏会话对象")
        raise ValueError("无效的游戏会话对象")

    try:
        collected_clue_ids = session.collected_clues or []
        logger.debug(f"当前已收集线索ID列表: {collected_clue_ids}")

        # 从案件数据中获取所有已收集线索的详细信息
        clues = []
        all_clues = {clue.id: clue for clue in session.case_data.clues}

        for clue_id in collected_clue_ids:
            if clue_id in all_clues:
                clue = all_clues[clue_id]
                clues.append({
                    "id": clue.id,
                    "name": clue.线索内容[:30] + "..." if len(clue.线索内容) > 30 else clue.线索内容,
                    "content": clue.线索内容,
                    "type": clue.线索类型,
                    "location": clue.所属地点_所属人物,
                    "is_key": clue.是否关键线索,
                    "is_new": False  # 后续可实现新线索标记逻辑
                })
            else:
                logger.warning(f"线索ID {clue_id} 不存在于案件线索中")

        logger.info(f"成功获取已收集线索，共 {len(clues)} 条")
        return clues

    except Exception as e:
        logger.error(f"获取已收集线索失败: {str(e)}", exc_info=True)
        raise


def add_clue(session: GameSession, clue_id: str) -> bool:
    """添加线索到已收集列表"""
    if clue_id not in session.collected_clues:
        # 验证线索是否存在于案件中
        clue_exists = any(clue.id == clue_id for clue in session.case_data.clues)
        if not clue_exists:
            logger.warning(f"线索ID {clue_id} 不存在于案件线索中")
            return False

        session.collected_clues.append(clue_id)
        logger.info(f"成功添加线索 {clue_id} 到已收集列表")
        return True
    return False


def get_uncollected_clues(session: GameSession) -> List[Clue]:
    """获取未收集的线索列表"""
    uncollected = []
    for clue in session.case_data.clues:
        if clue.id not in session.collected_clues:
            uncollected.append(clue)
    return uncollected


def get_uncollected_key_clues(session: GameSession) -> List[Clue]:
    """获取未收集的关键线索列表"""
    uncollected = []
    for clue in session.case_data.clues:
        if clue.id not in session.collected_clues and clue.是否关键线索:
            uncollected.append(clue)
    return uncollected


def get_random_uncollected_clues(session: GameSession, count: int = 1) -> List[Clue]:
    """
    随机获取未收集的关键线索

    Args:
        session: 游戏会话对象
        count: 要获取的线索数量

    Returns:
        List[Clue]: 随机选择的未收集关键线索列表
    """
    key_clues = get_uncollected_key_clues(session)

    if not key_clues:
        return []

    # 随机选择指定数量的线索（不超过可用数量）
    selected_count = min(count, len(key_clues))
    return random.sample(key_clues, selected_count)


def check_clue_request_eligibility(session: GameSession) -> (bool, str):
    """
    检查是否满足申请线索的条件

    Args:
        session: 游戏会话对象

    Returns:
        (bool, str): (是否符合条件, 拒绝原因或提示信息)
    """
    import time

    # 检查是否已收集所有线索
    if not get_uncollected_clues(session):
        return False, "你已经收集了所有线索，快指认凶手吧"

    # 检查申请次数是否过多（限制为3次）
    if session.clue_request_count >= 3:
        return False, "你已经申请过太多次线索了，再仔细调查一下吧"

    # 检查是否满足以下任意条件
    accuse_attempts = session.accuse_attempts
    elapsed_time = int(time.time() - session.start_time)
    current_round = session.current_round

    if accuse_attempts >= 1:
        return True, "已指认错误1次以上，可申请线索"
    if elapsed_time > 1200:  # 20分钟
        return True, "游戏时间已超过20分钟，可申请线索"
    if current_round >= 30:
        return True, "对话轮次已达30轮，可申请线索"

    return False, "你还需要多调查一会儿才能获得线索提示"


def request_clue(session: GameSession) -> (List[Clue], str):
    """
    处理用户的线索申请

    Args:
        session: 游戏会话对象

    Returns:
        (List[Clue], str): (获得的线索列表, 提示信息)
    """
    # 检查申请条件
    is_eligible, message = check_clue_request_eligibility(session)

    if not is_eligible:
        return [], message

    # 增加申请次数
    session.clue_request_count += 1

    # 决定公布线索数量
    accuse_attempts = session.accuse_attempts
    elapsed_time = int(time.time() - session.start_time)
    current_round = session.current_round

    clue_count = 1
    if accuse_attempts >= 2 or elapsed_time > 1800 or current_round >= 50:
        clue_count = 2

    # 获取线索
    clues = get_random_uncollected_clues(session, clue_count)

    # 将线索添加到已收集列表
    for clue in clues:
        add_clue(session, clue.id)

    if not clues:
        return [], "你已经收集了所有关键线索，快指认凶手吧"

    return clues, "获得新线索"

