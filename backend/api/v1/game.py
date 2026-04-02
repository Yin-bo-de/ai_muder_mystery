from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.schemas.game import (
    StartGameRequest, StartGameResponse,
    SendMessageRequest, SendMessageResponse,
    AccuseRequest, AccuseResponse,
    ClueResponse, GameStatus
)
from backend.core.game.case_generator import generate_case, generate_case_intro
from backend.core.game.session import create_session, get_session, save_session
from backend.core.game.dialogue_handler import process_dialogue
from backend.core.game.clue_manager import get_all_clues, request_clue
from backend.core.game.game_controller import check_game_end, force_end_game, update_game_time, get_game_end_notification
from backend.core.game.case_closing import process_accusation
from backend.utils.logger import logger
from backend.config.settings import settings

class RequestClueRequest(BaseModel):
    session_id: str

router = APIRouter(prefix="/api/game", tags=["game"])

@router.post("/start")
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

        return {
            "code": 0,
            "msg": "success",
            "data": {
                "session_id": session.session_id,
                "case_intro": case_intro,
                "suspects": suspects,
                "max_time": 1800,
                "max_round": 100
            }
        }
    except Exception as e:
        logger.error(f"Start game error: {e}")
        raise HTTPException(status_code=500, detail="Failed to start game")

@router.post("/send_message")
async def send_message(request: SendMessageRequest):
    """发送消息"""
    session = await get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # 检查游戏是否已结束
    is_ended, end_reason = check_game_end(session)
    if is_ended and session.status == GameStatus.FINISHED:
        # 游戏已结束，返回系统通知
        notification = get_game_end_notification(end_reason or "游戏已结束")
        return {
            "code": 0,
            "msg": "success",
            "data": {
                "from": notification["from"],
                "content": notification["content"],
                "new_clues": [],
                "current_round": session.current_round,
                "max_round": settings.max_rounds,
                "game_status": session.status,
                "game_ended": True
            }
        }

    try:
        logger.info(f"Processing message for session {session.session_id}: {request.message}")
        messages, new_clues = await process_dialogue(session, "玩家", request.message)

        # 再次检查游戏是否因本轮操作而结束
        is_ended, end_reason = check_game_end(session)
        if is_ended:
            # 游戏结束，保存状态
            session.status = GameStatus.FINISHED
            await save_session(session)

            # 转换新线索格式
            new_clues_formatted = []
            for clue in new_clues:
                new_clues_formatted.append({
                    "id": clue.id,
                    "name": clue.线索内容[:30] + "..." if len(clue.线索内容) > 30 else clue.线索内容,
                    "content": clue.线索内容,
                    "type": clue.线索类型,
                    "location": clue.所属地点_所属人物,
                    "is_key": clue.是否关键线索
                })

            # 获取游戏结束通知
            notification = get_game_end_notification(end_reason or "游戏已结束")

            # 转换消息格式
            messages_formatted = []
            for speaker, content in messages:
                messages_formatted.append({
                    "from": speaker,
                    "content": content
                })

            # 添加系统通知到消息列表
            messages_formatted.append({
                "from": notification["from"],
                "content": notification["content"]
            })

            return {
                "code": 0,
                "msg": "success",
                "data": {
                    "messages": messages_formatted,
                    "new_clues": new_clues_formatted,
                    "current_round": session.current_round,
                "max_round": settings.max_rounds,
                    "game_status": session.status,
                    "game_ended": True
                }
            }

        # 游戏未结束，正常返回
        await save_session(session)

        # 转换新线索格式
        new_clues_formatted = []
        for clue in new_clues:
            new_clues_formatted.append({
                "id": clue.id,
                "name": clue.线索内容[:30] + "..." if len(clue.线索内容) > 30 else clue.线索内容,
                "content": clue.线索内容,
                "type": clue.线索类型,
                "location": clue.所属地点_所属人物,
                "is_key": clue.是否关键线索
            })

        # 转换消息格式
        messages_formatted = []
        for speaker, content in messages:
            messages_formatted.append({
                "from": speaker,
                "content": content
            })

        return {
            "code": 0,
            "msg": "success",
            "data": {
                "messages": messages_formatted,
                "new_clues": new_clues_formatted,
                "current_round": session.current_round,
                "max_round": settings.max_rounds,
                "game_status": session.status,
                "game_ended": False
            }
        }
    except Exception as e:
        logger.error(f"Send message error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process message")

@router.get("/clues")
async def get_clues(session_id: str):
    """获取线索列表"""
    session = await get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    clues = get_all_clues(session)
    return {
        "code": 0,
        "msg": "success",
        "data": {
            "clues": clues
        }
    }

@router.post("/accuse")
async def accuse(request: AccuseRequest):
    """指认凶手"""
    session = await get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        result = await process_accusation(session, request.suspect_id, request.reason)
        await save_session(session)
        return {
            "code": 0,
            "msg": "success",
            "data": {
                "is_correct": result["is_correct"],
                "report": result["report"],
                "truth": result["truth"],
                "stats": result["stats"]
            }
        }
    except Exception as e:
        logger.error(f"Accuse error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process accusation")

@router.get("/status")
async def get_game_status(session_id: str):
    """获取游戏状态"""
    session = await get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # 检查游戏是否需要强制结束
    if session.status == GameStatus.PLAYING:
        is_ended, end_reason = check_game_end(session)
        if is_ended:
            # 触发强制结案逻辑
            end_result = await force_end_game(session)
            await save_session(session)
            # 返回包含结案数据的状态
            return {
                "code": 0,
                "msg": "success",
                "data": {
                    "game_status": session.status,
                    "remaining_time": session.remaining_time,
                    "current_round": session.current_round,
                    "max_round": settings.max_rounds,
                    "game_ended": True,
                    "end_reason": end_reason,
                    "end_result": end_result,
                    "notification": get_game_end_notification(end_reason)
                }
            }

    return {
        "code": 0,
        "msg": "success",
        "data": {
            "game_status": session.status,
            "remaining_time": session.remaining_time,
            "current_round": session.current_round,
            "max_round": settings.max_rounds,
            "game_ended": False,
            "notification": None
        }
    }

@router.get("/report")
async def get_game_report(session_id: str):
    """获取结案报告"""
    session = await get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status != GameStatus.FINISHED:
        raise HTTPException(status_code=400, detail="Game is not finished yet")

    try:
        # 查找真凶信息
        real_killer = next((s for s in session.case_data.suspects if s.是否真凶), None)
        if not real_killer:
            raise ValueError("案件数据中没有真凶信息")

        # 计算统计数据
        from backend.core.game.case_closing import _calculate_game_stats
        stats = _calculate_game_stats(session)

        # 构造返回结果
        result = {
            "is_correct": session.accuse_result.get("is_correct", False) if hasattr(session, 'accuse_result') else False,
            "feedback": session.accuse_result.get("feedback", "") if hasattr(session, 'accuse_result') else "游戏已结束",
            "truth": session.case_data.truth,
            "stats": stats
        }

        return {
            "code": 0,
            "msg": "success",
            "data": result
        }
    except Exception as e:
        logger.error(f"Get report error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get game report")


@router.post("/request_clue")
async def request_clue_endpoint(request: RequestClueRequest):
    """申请线索提示"""
    session = await get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status != GameStatus.PLAYING:
        raise HTTPException(status_code=400, detail="Game is not in progress")

    try:
        logger.info(f"Processing clue request for session {session.session_id}")
        clues, message = request_clue(session)
        await save_session(session)

        if clues:
            # 格式化线索返回
            clues_formatted = []
            for clue in clues:
                clues_formatted.append({
                    "id": clue.id,
                    "name": clue.线索内容[:30] + "..." if len(clue.线索内容) > 30 else clue.线索内容,
                    "content": clue.线索内容,
                    "type": clue.线索类型,
                    "location": clue.所属地点_所属人物,
                    "is_key": clue.是否关键线索
                })
            return {
                "code": 0,
                "msg": "success",
                "data": {
                    "new_clues": clues_formatted,
                    "message": message
                }
            }
        else:
            return {
                "code": 0,
                "msg": "success",
                "data": {
                    "new_clues": [],
                    "message": message
                }
            }
    except Exception as e:
        logger.error(f"Request clue error: {e}")
        raise HTTPException(status_code=500, detail="Failed to request clue")
