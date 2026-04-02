from pydantic import BaseModel, Field, field_validator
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
    accuse_result: Optional[Dict[str, Any]] = None
    clue_request_count: int = 0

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

class RequestClueRequest(BaseModel):
    session_id: str

class RequestClueResponse(BaseModel):
    message: str
    new_clues: List[Dict[str, Any]]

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

class MessageItem(BaseModel):
    """单条消息项，用于支持多条回复的场景"""
    from_: str = Field(alias="from")
    content: str

class SendMessagesResponse(BaseModel):
    """支持多条回复的响应模型"""
    messages: List[MessageItem]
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
