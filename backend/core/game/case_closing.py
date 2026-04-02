"""
结案模块
负责处理用户指认、生成结案报告和统计游戏数据
"""
import time
import json
from typing import Dict, Any, List
from loguru import logger

from backend.schemas.game import GameSession, GameStatus
from backend.core.llm import llm
from backend.config.prompts import CASE_CLOSING_PROMPT
from backend.config.settings import settings
from backend.core.game.session import save_session


async def process_accusation(session: GameSession, suspect_id: str, reason: str) -> Dict[str, Any]:
    """
    处理用户指认，生成结案报告

    Args:
        session: 游戏会话对象
        suspect_id: 用户指认的嫌疑人ID
        reason: 用户的指认理由

    Returns:
        包含以下字段的字典：
        - is_correct: 指认是否正确
        - report: 结案报告内容
        - truth: 案件完整真相
        - stats: 游戏统计数据
    """
    # 增加指认次数
    session.accuse_attempts += 1
    logger.info(f"Processing accusation for session {session.session_id}, attempt {session.accuse_attempts}")

    # 查找真凶信息
    real_killer = next((s for s in session.case_data.suspects if s.是否真凶), None)
    if not real_killer:
        logger.error(f"No real killer found in case data for session {session.session_id}")
        raise ValueError("案件数据中没有真凶信息")

    # 判断用户指认是否正确
    is_correct = suspect_id == real_killer.id

    # 生成游戏统计数据
    stats = _calculate_game_stats(session)

    # 生成对话历史摘要
    dialogue_summary = _generate_dialogue_summary(session.dialogue_history)

    # 准备LLM prompt参数
    prompt_params = {
        "user_guess": next((s.姓名 for s in session.case_data.suspects if s.id == suspect_id), "未知嫌疑人"),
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
        logger.error(f"Failed to generate closing report: {str(e)}")
        # 生成默认报告
        report_data = _generate_default_report(is_correct, session.case_data.truth)

    # 保存指认结果到session
    session.accuse_result = {
        "is_correct": is_correct,
        "feedback": report_data.get("feedback", "") + "\n\n" + report_data.get("comments", "")
    }

    # 更新会话状态
    if is_correct or session.accuse_attempts >= settings.max_accuse_attempts:
        session.status = GameStatus.FINISHED

    # 构造返回结果
    result = {
        "is_correct": is_correct,
        "report": report_data.get("feedback", "") + "\n\n" + report_data.get("comments", ""),
        "truth": session.case_data.truth,
        "stats": stats
    }

    # 保存会话状态（只调用一次）
    await save_session(session)

    logger.info(f"Accusation processed for session {session.session_id}, correct: {is_correct}")
    return result


def _calculate_game_stats(session: GameSession) -> Dict[str, Any]:
    """
    计算游戏统计数据

    Args:
        session: 游戏会话对象

    Returns:
        包含统计数据的字典：
        - total_time: 总用时（秒）
        - total_rounds: 总轮次
        - clue_collection_rate: 线索收集率（百分比）
        - accuracy: 准确率（首次指认正确为100%，第二次为50%）
        - accuse_attempts: 指认次数
    """
    # 计算总用时
    total_time = int(time.time() - session.start_time)

    # 计算线索收集率
    total_clues = len(session.case_data.clues)
    collected_clues = len(session.collected_clues)
    clue_collection_rate = round((collected_clues / total_clues) * 100, 2) if total_clues > 0 else 0

    # 计算准确率
    accuracy = 100 if session.accuse_attempts == 1 else 50

    return {
        "total_time": total_time,
        "total_rounds": session.current_round,
        "clue_collection_rate": clue_collection_rate,
        "accuracy": accuracy,
        "accuse_attempts": session.accuse_attempts,
        "max_attempts": settings.max_accuse_attempts
    }


def _generate_dialogue_summary(dialogue_history: List[Dict[str, str]]) -> str:
    """
    生成对话历史摘要，减少LLM输入长度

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
        role = "用户" if msg.get("role") == "user" else "系统"
        content = msg.get("content", "")[:50] + "..." if len(msg.get("content", "")) > 50 else msg.get("content", "")
        summary.append(f"{i}. {role}: {content}")

    return "\n".join(summary)


def _generate_default_report(is_correct: bool, truth: str) -> Dict[str, str]:
    """
    生成默认结案报告（当LLM调用失败时使用）

    Args:
        is_correct: 指认是否正确
        truth: 案件真相

    Returns:
        默认报告数据
    """
    if is_correct:
        feedback = "恭喜你！指认正确！你成功找出了真凶。"
    else:
        feedback = "很遗憾，你的指认不正确。"

    comments = "感谢你参与本次探案，希望你玩得开心！"

    return {
        "is_correct": is_correct,
        "feedback": feedback,
        "truth": truth,
        "comments": comments
    }
