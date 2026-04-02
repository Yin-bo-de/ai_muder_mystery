"""
对话处理模块测试
"""
import pytest
from backend.core.game.dialogue_handler import parse_message, process_dialogue
from backend.schemas.game import GameSession, CaseData, CaseInfo, Suspect, Clue, GameStatus


def test_parse_message_with_at():
    """测试解析包含@的消息"""
    message = "@张三 你昨晚在哪里？"
    targets, content = parse_message(message)
    assert targets == ["张三"]
    assert content == "你昨晚在哪里？"


def test_parse_message_with_at_and_extra_spaces():
    """测试解析包含@且有多余空格的消息"""
    message = "  @李四   你认识死者吗？  "
    targets, content = parse_message(message)
    assert targets == ["李四"]
    assert content == "你认识死者吗？"


def test_parse_message_without_at():
    """测试解析不包含@的消息"""
    message = "大家都说说昨晚在做什么？"
    targets, content = parse_message(message)
    assert targets == []
    assert content == "大家都说说昨晚在做什么？"


def test_parse_message_chinese_name():
    """测试解析中文用户名"""
    message = "@王警官 有什么发现吗？"
    targets, content = parse_message(message)
    assert targets == ["王警官"]
    assert content == "有什么发现吗？"


def test_parse_message_english_name():
    """测试解析英文用户名"""
    message = "@Alice What's your alibi?"
    targets, content = parse_message(message)
    assert targets == ["Alice"]
    assert content == "What's your alibi?"


def test_parse_message_mixed_name():
    """测试解析混合中英文的用户名"""
    message = "@小明2023 你和死者是什么关系？"
    targets, content = parse_message(message)
    assert targets == ["小明2023"]
    assert content == "你和死者是什么关系？"


def test_parse_message_with_multiple_at():
    """测试解析多个@的消息"""
    message = "@张三 @李四 你们俩昨晚都在做什么？"
    targets, content = parse_message(message)
    assert targets == ["张三", "李四"]
    assert content == "你们俩昨晚都在做什么？"


@pytest.mark.asyncio
async def test_process_dialogue_without_at():
    """测试处理没有@的消息（全员对话）"""
    # 创建测试会话
    case_info = CaseInfo(
        死者信息="张三，男，35岁，公司老板",
        死因="中毒身亡",
        死亡时间="2023年10月15日 22:00",
        案发地点="死者家中书房"
    )

    suspect1 = Suspect(
        id="1",
        姓名="李四",
        年龄=30,
        身份="公司员工",
        背景介绍="李四是张三的下属，最近因为升职问题和张三有矛盾",
        杀人动机="对张三不给自己升职怀恨在心",
        当晚时间线="20:00到过死者家，20:30离开",
        是否真凶=False
    )

    suspect2 = Suspect(
        id="2",
        姓名="王五",
        年龄=28,
        身份="死者妻子",
        背景介绍="王五是张三的妻子，最近发现张三出轨",
        杀人动机="因出轨问题与张三争吵",
        当晚时间线="一直在家",
        是否真凶=False
    )

    case_data = CaseData(
        case_info=case_info,
        suspects=[suspect1, suspect2],
        clues=[],
        truth="测试真相"
    )

    session = GameSession(
        session_id="test_session_1",
        case_data=case_data,
        start_time=1234567890.0,
        remaining_time=1800
    )

    # 测试没有@的消息（全员对话）
    messages, new_clues = await process_dialogue(session, "玩家", "大家好")
    assert len(messages) == 2  # 两个嫌疑人回复
    assert len(new_clues) == 0
    # 每个回复都应该是一个包含 (speaker, content) 的元组
    speakers = [msg[0] for msg in messages]
    assert "李四" in speakers
    assert "王五" in speakers


@pytest.mark.asyncio
async def test_process_dialogue_with_group_keyword():
    """测试使用全员对话关键词的消息"""
    # 创建测试会话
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
        背景介绍="李四是张三的下属，最近因为升职问题和张三有矛盾",
        杀人动机="对张三不给自己升职怀恨在心",
        当晚时间线="20:00到过死者家，20:30离开",
        是否真凶=False
    )

    case_data = CaseData(
        case_info=case_info,
        suspects=[suspect],
        clues=[],
        truth="测试真相"
    )

    session = GameSession(
        session_id="test_session_1",
        case_data=case_data,
        start_time=1234567890.0,
        remaining_time=1800
    )

    # 测试使用全员对话关键词
    messages, new_clues = await process_dialogue(session, "玩家", "大家都说说昨晚在做什么？")
    assert len(messages) == 1  # 一个嫌疑人回复
    assert messages[0][0] == "李四"


@pytest.mark.asyncio
async def test_process_dialogue_with_nonexistent_suspect():
    """测试@不存在的嫌疑人"""
    # 创建测试会话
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
        背景介绍="李四是张三的下属，最近因为升职问题和张三有矛盾",
        杀人动机="对张三不给自己升职怀恨在心",
        当晚时间线="20:00到过死者家，20:30离开",
        是否真凶=False
    )

    case_data = CaseData(
        case_info=case_info,
        suspects=[suspect],
        clues=[],
        truth="测试真相"
    )

    session = GameSession(
        session_id="test_session_2",
        case_data=case_data,
        start_time=1234567890.0,
        remaining_time=1800
    )

    # 测试@不存在的嫌疑人
    messages, new_clues = await process_dialogue(session, "玩家", "@王五 你好")
    assert len(messages) == 1
    assert messages[0][0] == "系统"
    assert "未找到以下嫌疑人" in messages[0][1]
