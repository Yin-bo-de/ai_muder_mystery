"""
线索公布机制测试
"""
import pytest
import time
from backend.core.game.clue_manager import (
    check_clue_request_eligibility,
    request_clue,
    get_uncollected_clues,
    get_uncollected_key_clues,
    get_random_uncollected_clues,
    add_clue
)
from backend.schemas.game import (
    GameSession, CaseData, CaseInfo, Suspect, Clue, GameStatus
)


@pytest.fixture
def test_case_data():
    """测试用例数据"""
    case_info = CaseInfo(
        死者信息="张三，男，35岁，公司老板",
        死因="中毒身亡",
        死亡时间="2023年10月15日 22:00",
        案发地点="死者家中书房"
    )

    suspects = [
        Suspect(
            id="1",
            姓名="李四",
            年龄=30,
            身份="公司员工",
            背景介绍="李四是张三的下属，最近因为升职问题和张三有矛盾",
            杀人动机="对张三不给自己升职怀恨在心",
            当晚时间线="20:00到过死者家，20:30离开",
            是否真凶=True
        ),
        Suspect(
            id="2",
            姓名="王五",
            年龄=28,
            身份="秘书",
            背景介绍="王五是张三的秘书，最近发现张三挪用公款",
            杀人动机="怕被张三牵连",
            当晚时间线="19:00送文件到张三家，19:30离开",
            是否真凶=False
        )
    ]

    clues = [
        Clue(
            id="c1",
            线索内容="带血的水果刀，上面有李四的指纹",
            线索类型="物证",
            **{"所属地点/所属人物": "书房书桌下"},
            是否关键线索=True
        ),
        Clue(
            id="c2",
            线索内容="王五的日记本，记录了张三挪用公款的证据",
            线索类型="物证",
            **{"所属地点/所属人物": "王五办公室"},
            是否关键线索=False
        ),
        Clue(
            id="c3",
            线索内容="监控录像显示李四20:15进入张三家，21:00离开",
            线索类型="物证",
            **{"所属地点/所属人物": "小区监控室"},
            是否关键线索=True
        ),
        Clue(
            id="c4",
            线索内容="张三的死亡时间在20:30-21:00之间",
            线索类型="证词",
            **{"所属地点/所属人物": "法医"},
            是否关键线索=True
        ),
        Clue(
            id="c5",
            线索内容="桌上有两杯喝过的茶，其中一杯有毒",
            线索类型="物证",
            **{"所属地点/所属人物": "客厅茶几"},
            是否关键线索=False
        )
    ]

    case_data = CaseData(
        case_info=case_info,
        suspects=suspects,
        clues=clues,
        truth="李四因为升职问题怀恨在心，在给张三送的茶里下毒，然后用水果刀刺死了张三"
    )

    return case_data


@pytest.fixture
def test_session(test_case_data):
    """测试用游戏会话"""
    session = GameSession(
        session_id="test_session_clue",
        case_data=test_case_data,
        start_time=time.time(),
        remaining_time=1800
    )
    return session


def test_get_uncollected_clues(test_session):
    """测试获取未收集的线索"""
    uncollected = get_uncollected_clues(test_session)
    assert len(uncollected) == 5

    # 添加一个线索
    add_clue(test_session, "c1")
    uncollected = get_uncollected_clues(test_session)
    assert len(uncollected) == 4


def test_get_uncollected_key_clues(test_session):
    """测试获取未收集的关键线索"""
    key_clues = get_uncollected_key_clues(test_session)
    assert len(key_clues) == 3  # c1, c3, c4 是关键线索

    # 添加一个关键线索
    add_clue(test_session, "c1")
    key_clues = get_uncollected_key_clues(test_session)
    assert len(key_clues) == 2


def test_get_random_uncollected_clues(test_session):
    """测试随机获取未收集的关键线索"""
    # 获取1条线索
    clues = get_random_uncollected_clues(test_session, 1)
    assert len(clues) == 1
    assert clues[0].是否关键线索 == True

    # 获取2条线索
    clues = get_random_uncollected_clues(test_session, 2)
    assert len(clues) == 2
    assert all(clue.是否关键线索 == True for clue in clues)

    # 尝试获取超过可用数量的线索
    clues = get_random_uncollected_clues(test_session, 10)
    assert len(clues) == 3  # 只有3条关键线索


def test_check_clue_request_eligibility_not_enough_investigation(test_session):
    """测试未满足线索申请条件的情况"""
    # 初始状态：没有指认错误，时间<20分钟，轮次<30
    is_eligible, message = check_clue_request_eligibility(test_session)
    assert is_eligible == False
    assert "你还需要多调查一会儿" in message


def test_check_clue_request_eligibility_accuse_attempts(test_session):
    """测试指认错误1次以上可申请线索"""
    test_session.accuse_attempts = 1
    is_eligible, message = check_clue_request_eligibility(test_session)
    assert is_eligible == True
    assert "已指认错误1次以上" in message


def test_check_clue_request_eligibility_time_elapsed(test_session):
    """测试游戏时间超过20分钟可申请线索"""
    # 修改start_time使其超过20分钟
    test_session.start_time = time.time() - 1201  # 20分钟+1秒
    is_eligible, message = check_clue_request_eligibility(test_session)
    assert is_eligible == True
    assert "游戏时间已超过20分钟" in message


def test_check_clue_request_eligibility_rounds(test_session):
    """测试对话轮次达30轮可申请线索"""
    test_session.current_round = 30
    is_eligible, message = check_clue_request_eligibility(test_session)
    assert is_eligible == True
    assert "对话轮次已达30轮" in message


def test_check_clue_request_eligibility_all_collected(test_session):
    """测试已收集所有线索的情况"""
    # 收集所有线索
    for clue in test_session.case_data.clues:
        add_clue(test_session, clue.id)

    is_eligible, message = check_clue_request_eligibility(test_session)
    assert is_eligible == False
    assert "你已经收集了所有线索" in message


def test_check_clue_request_eligibility_too_many_requests(test_session):
    """测试申请次数过多的情况"""
    test_session.clue_request_count = 3
    test_session.accuse_attempts = 1  # 满足其他条件

    is_eligible, message = check_clue_request_eligibility(test_session)
    assert is_eligible == False
    assert "你已经申请过太多次线索了" in message


def test_request_clue_not_eligible(test_session):
    """测试不满足条件时申请线索"""
    clues, message = request_clue(test_session)
    assert len(clues) == 0
    assert "你还需要多调查一会儿" in message
    assert test_session.clue_request_count == 0


def test_request_clue_success(test_session):
    """测试成功申请线索"""
    test_session.accuse_attempts = 1  # 满足条件

    clues, message = request_clue(test_session)
    assert len(clues) >= 1
    assert "获得新线索" in message
    assert test_session.clue_request_count == 1

    # 验证线索已添加到已收集列表
    for clue in clues:
        assert clue.id in test_session.collected_clues


def test_request_clue_give_two_clues(test_session):
    """测试满足特定条件时给予2条线索"""
    # 指认错误2次，应该给2条线索
    test_session.accuse_attempts = 2

    clues, message = request_clue(test_session)
    assert len(clues) == 2
    assert test_session.clue_request_count == 1


def test_request_clue_no_key_clues_left(test_session):
    """测试关键线索已收集完毕的情况"""
    # 收集所有关键线索
    key_clues = [c for c in test_session.case_data.clues if c.是否关键线索]
    for clue in key_clues:
        add_clue(test_session, clue.id)

    test_session.accuse_attempts = 1  # 满足条件

    clues, message = request_clue(test_session)
    assert len(clues) == 0
    assert "你已经收集了所有关键线索" in message
