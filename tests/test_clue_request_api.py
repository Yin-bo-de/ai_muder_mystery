"""
线索公布API接口测试
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from backend.main import app
from backend.schemas.game import GameSession, CaseData, CaseInfo, Suspect, Clue, GameStatus

client = TestClient(app)


@pytest.fixture
def mock_test_session():
    """创建模拟的游戏会话"""
    case_info = CaseInfo(
        死者信息="张三，男，35岁，公司老板",
        死因="中毒身亡",
        死亡时间="2023年10月15日 22:00",
        案发地点="死者家中书房"
    )

    suspect = Suspect(
        id="1",
        姓名="李四",
        年龄=30,
        身份="公司员工",
        背景介绍="李四是张三的下属",
        杀人动机="对张三不给自己升职怀恨在心",
        当晚时间线="20:00到过死者家，20:30离开",
        是否真凶=True
    )

    clue = Clue(
        id="c1",
        线索内容="带血的水果刀，上面有李四的指纹",
        线索类型="物证",
        **{"所属地点/所属人物": "书房书桌下"},
        是否关键线索=True
    )

    case_data = CaseData(
        case_info=case_info,
        suspects=[suspect],
        clues=[clue],
        truth="李四因为升职问题怀恨在心，在给张三送的茶里下毒"
    )

    import time
    session = GameSession(
        session_id="test_session_api",
        case_data=case_data,
        start_time=time.time() - 1201,  # 设置为超过20分钟
        remaining_time=1800,
        accuse_attempts=1  # 满足线索申请条件
    )

    return session


def test_request_clue_session_not_found():
    """测试会话不存在的情况"""
    response = client.post("/api/game/request_clue", json={"session_id": "nonexistent_session"})
    assert response.status_code == 404
    assert "Session not found" in response.json()["detail"]


@patch("backend.api.v1.game.get_session")
def test_request_clue_game_not_in_progress(mock_get_session, mock_test_session):
    """测试游戏不在进行中的情况"""
    mock_test_session.status = GameStatus.FINISHED
    mock_get_session.return_value = mock_test_session

    response = client.post("/api/game/request_clue", json={"session_id": "test_session_api"})
    assert response.status_code == 400
    assert "Game is not in progress" in response.json()["detail"]


@patch("backend.api.v1.game.get_session")
@patch("backend.api.v1.game.save_session")
def test_request_clue_success(mock_save_session, mock_get_session, mock_test_session):
    """测试成功申请线索的情况"""
    mock_get_session.return_value = mock_test_session
    mock_save_session.return_value = None

    response = client.post("/api/game/request_clue", json={"session_id": "test_session_api"})
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert "data" in data
    assert "new_clues" in data["data"]
    assert "message" in data["data"]
