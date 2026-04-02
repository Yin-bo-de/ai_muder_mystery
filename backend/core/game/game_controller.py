"""
游戏控制模块
负责游戏核心逻辑的控制，包括时间管理、结束条件检查等
"""
import time
import json
from typing import Dict, Any, Optional, Tuple
from loguru import logger

from backend.schemas.game import GameSession, GameStatus
from backend.config.settings import settings
from backend.core.llm import llm
from backend.config.prompts import CASE_CLOSING_PROMPT


def update_game_time(session: GameSession) -> None:
    """更新游戏剩余时间"""
    elapsed = int(time.time() - session.start_time)
    session.remaining_time = max(0, settings.max_game_time - elapsed)

    # 检查是否超时
    if session.remaining_time <= 0 and session.status == GameStatus.PLAYING:
        session.status = GameStatus.FINISHED
        logger.info(f"Session {session.session_id} timed out")


def check_game_end(session: GameSession) -> Tuple[bool, Optional[str]]:
    """
    检查游戏是否结束

    Returns:
        (is_ended, end_reason): 是否结束及结束原因
    """
    update_game_time(session)

    if session.status != GameStatus.PLAYING:
        return True, None

    if session.remaining_time <= 0:
        return True, "时间已到"

    if session.current_round >= settings.max_rounds:
        return True, "轮次已用尽"

    if session.accuse_attempts >= settings.max_accuse_attempts:
        return True, "指认次数已用尽"

    return False, None


def increment_round(session: GameSession) -> None:
    """
    增加轮次计数

    Args:
        session: 游戏会话对象
    """
    session.current_round += 1
    logger.debug(f"Session {session.session_id} round incremented to {session.current_round}")


def get_game_end_notification(end_reason: str) -> Dict[str, str]:
    """
    获取游戏结束通知消息

    Args:
        end_reason: 结束原因

    Returns:
        包含通知消息的字典
    """
    return {
        "from": "系统",
        "content": f"【系统通知】{end_reason}！游戏已结束，请立即指认凶手。你可以通过 POST /api/game/accuse 接口进行指认。"
    }


async def force_end_game(session: GameSession) -> Dict[str, Any]:
    """
    强制结束游戏（超时或超轮次时调用）

    Args:
        session: 游戏会话对象

    Returns:
        包含以下字段的字典：
        - is_correct: 指认是否正确（强制结束时为False）
        - report: 结案报告内容
        - truth: 案件完整真相
        - stats: 游戏统计数据
    """
    logger.info(f"Force ending game for session {session.session_id}")

    # 设置游戏状态为已结束
    session.status = GameStatus.FINISHED

    # 查找真凶信息
    real_killer = next((s for s in session.case_data.suspects if s.是否真凶), None)
    if not real_killer:
        logger.error(f"No real killer found in case data for session {session.session_id}")
        raise ValueError("案件数据中没有真凶信息")

    # 判断结束原因
    if session.remaining_time <= 0:
        end_reason = "时间到"
    elif session.current_round >= settings.max_rounds:
        end_reason = "轮次耗尽"
    else:
        end_reason = "游戏结束"

    # 生成游戏统计数据
    stats = _calculate_game_stats(session)

    # 生成对话历史摘要
    dialogue_summary = _generate_dialogue_summary(session.dialogue_history)

    # 准备LLM prompt参数
    prompt_params = {
        "user_guess": "未指认（" + end_reason + "）",
        "real_killer": real_killer.姓名,
        "truth": session.case_data.truth,
        "对话历史摘要": dialogue_summary
    }

    # 调用LLM生成结案报告
    try:
        llm_response = await llm.chat(
            prompt=CASE_CLOSING_PROMPT.format(**prompt_params),
            response_format="json"
        )
        report_data = json.loads(llm_response)
    except Exception as e:
        logger.error(f"Failed to generate forced closing report: {str(e)}")
        # 生成默认报告
        report_data = _generate_default_report(False, session.case_data.truth, end_reason)

    # 构造返回结果
    result = {
        "is_correct": False,
        "report": report_data.get("feedback", "") + "\n\n" + report_data.get("comments", ""),
        "truth": session.case_data.truth,
        "stats": stats
    }

    # 保存指认结果到session
    session.accuse_result = {
        "is_correct": False,
        "feedback": report_data.get("feedback", "") + "\n\n" + report_data.get("comments", "")
    }

    logger.info(f"Game force ended for session {session.session_id}, reason: {end_reason}")
    return result


def _calculate_game_stats(session: GameSession) -> Dict[str, Any]:
    """
    计算游戏统计数据

    Args:
        session: 游戏会话对象

    Returns:
        包含统计数据的字典
    """
    # 计算总用时
    total_time = int(time.time() - session.start_time)

    # 计算线索收集率
    total_clues = len(session.case_data.clues)
    collected_clues = len(session.collected_clues)
    clue_collection_rate = round((collected_clues / total_clues) * 100, 2) if total_clues > 0 else 0

    # 强制结束时准确率为0
    accuracy = 0

    return {
        "total_time": total_time,
        "total_rounds": session.current_round,
        "clue_collection_rate": clue_collection_rate,
        "accuracy": accuracy,
        "accuse_attempts": session.accuse_attempts,
        "max_attempts": settings.max_accuse_attempts
    }


def _generate_dialogue_summary(dialogue_history: list) -> str:
    """
    生成对话历史摘要

    Args:
        dialogue_history: 完整对话历史

    Returns:
        对话历史摘要字符串
    """
    if not dialogue_history:
        return "无对话历史"

    # 只保留最近10轮对话
    recent_dialogues = dialogue_history[-10:]
    summary = []
    for i, msg in enumerate(recent_dialogues, 1):
        role = "用户" if msg.get("from") == "玩家" else msg.get("from", "系统")
        content = msg.get("content", "")[:50] + "..." if len(msg.get("content", "")) > 50 else msg.get("content", "")
        summary.append(f"{i}. {role}: {content}")

    return "\n".join(summary)


def _generate_default_report(is_correct: bool, truth: str, end_reason: str = "游戏结束") -> Dict[str, str]:
    """
    生成默认结案报告（当LLM调用失败时使用）

    Args:
        is_correct: 指认是否正确
        truth: 案件真相
        end_reason: 结束原因

    Returns:
        默认报告数据
    """
    if is_correct:
        feedback = f"恭喜你！指认正确！你成功找出了真凶。"
    else:
        feedback = f"很遗憾，由于{end_reason}，你未能成功指认真凶。"

    comments = f"感谢你参与本次探案，希望你玩得开心！"

    return {
        "is_correct": is_correct,
        "feedback": feedback,
        "truth": truth,
        "comments": comments
    }

