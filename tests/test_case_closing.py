"""
结案模块单元测试
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import asyncio
from unittest.mock import Mock, patch
from backend.schemas.game import GameSession, CaseData, CaseInfo, Suspect, Clue, GameStatus
from backend.core.game.case_closing import process_accusation, _calculate_game_stats, _generate_dialogue_summary


@pytest.fixture
def mock_game_session():
    """创建模拟游戏会话"""
    case_info = CaseInfo(
        死者信息="张三，男，35岁，公司CEO",
        死因="中毒身亡",
        死亡时间="2023年10月15日 22:00",
        案发地点="豪华别墅书房"
    )

    suspects = [
        Suspect(
            id="1",
            姓名="李四",
            年龄=30,
            身份="公司副总",
            背景介绍="死者下属，因晋升问题与死者有矛盾",
            杀人动机="被死者打压多年，怀恨在心",
            当晚时间线="20:00到过书房，20:30离开",
            是否真凶=False
        ),
        Suspect(
            id="2",
            姓名="王五",
            年龄=28,
            身份="死者秘书",
            背景介绍="与死者有不正当关系",
            杀人动机="被死者抛弃，因爱生恨",
            当晚时间线="21:00到过书房，21:20离开",
            是否真凶=True
        ),
        Suspect(
            id="3",
            姓名="赵六",
            年龄=40,
            身份="死者合伙人",
            背景介绍="与死者有经济纠纷",
            杀人动机="被死者坑害了一大笔钱",
            当晚时间线="19:00到过书房，19:30离开",
            是否真凶=False
        )
    ]

    clues = [
        Clue(
            id="1",
            线索内容="书房里有一个喝过的咖啡杯，检测出氰化物残留",
            线索类型="物证",
            **{"所属地点/所属人物": "书房"},
            是否关键线索=True
        ),
        Clue(
            id="2",
            线索内容="王五的包里有一瓶未开封的氰化物",
            线索类型="物证",
            **{"所属地点/所属人物": "王五"},
            是否关键线索=True
        ),
        Clue(
            id="3",
            线索内容="李四20:30之后一直和朋友在一起，有不在场证明",
            线索类型="证词",
            **{"所属地点/所属人物": "李四"},
            是否关键线索=False
        )
    ]

    case_data = CaseData(
        case_info=case_info,
        suspects=suspects,
        clues=clues,
        truth="真凶是王五，她因为被死者抛弃，在咖啡里下了氰化物毒死了死者。"
    )

    session = GameSession(
        session_id="test_session_123",
        case_data=case_data,
        dialogue_history=[
            {"role": "user", "content": "你那天晚上在书房做了什么？"},
            {"role": "assistant", "content": "我就是送了份文件，很快就走了。"}
        ],
        collected_clues=["1", "2"],
        current_round=5,
        start_time=1697385600.0,  # 2023-10-15 20:00:00
        remaining_time=1800,
        accuse_attempts=0,
        status=GameStatus.PLAYING
    )

    return session


@pytest.mark.asyncio
async def test_process_accusation_correct(mock_game_session):
    """测试正确指认的情况"""
    with patch('backend.core.game.case_closing.llm') as mock_llm, \
         patch('backend.core.game.case_closing.save_session') as mock_save:

        # 模拟LLM返回
        mock_llm.chat.return_value = '''
        {
            "is_correct": true,
            "feedback": "恭喜你！指认正确！你成功找出了真凶。",
            "truth": "真凶是王五...",
            "comments": "你的推理非常准确，关键线索都找到了。"
        }
        '''

        # 模拟当前时间
        with patch('time.time', return_value=1697387400.0):  # 20:30，用时30分钟
            result = await process_accusation(mock_game_session, "2", "她有氰化物，而且没有不在场证明")

        # 验证结果
        assert result["is_correct"] == True
        assert "恭喜你" in result["report"]
        assert "王五" in result["truth"]
        assert result["stats"]["total_time"] == 1800
        assert result["stats"]["clue_collection_rate"] == pytest.approx(66.67)
        assert result["stats"]["accuracy"] == 100
        assert mock_game_session.accuse_attempts == 1
        assert mock_game_session.status == GameStatus.FINISHED
        mock_save.assert_called_once()


@pytest.mark.asyncio
async def test_process_accusation_incorrect_first_attempt(mock_game_session):
    """测试第一次指认错误的情况"""
    with patch('backend.core.game.case_closing.llm') as mock_llm, \
         patch('backend.core.game.case_closing.save_session') as mock_save:

        mock_llm.chat.return_value = '''
        {
            "is_correct": false,
            "feedback": "很遗憾，你的指认不正确。",
            "truth": "真凶是王五...",
            "comments": "你忽略了李四的不在场证明。"
        }
        '''

        with patch('time.time', return_value=1697386500.0):  # 20:15，用时15分钟
            result = await process_accusation(mock_game_session, "1", "他和死者有矛盾")

        assert result["is_correct"] == False
        assert "很遗憾" in result["report"]
        assert result["stats"]["accuracy"] == 100  # 第一次尝试，不管对错都是100%？
        assert mock_game_session.accuse_attempts == 1
        assert mock_game_session.status == GameStatus.PLAYING  # 还有一次机会，游戏继续
        mock_save.assert_called_once()


@pytest.mark.asyncio
async def test_process_accusation_incorrect_second_attempt(mock_game_session):
    """测试第二次指认错误的情况"""
    mock_game_session.accuse_attempts = 1  # 已经尝试过一次

    with patch('backend.core.game.case_closing.llm') as mock_llm, \
         patch('backend.core.game.case_closing.save_session') as mock_save:

        mock_llm.chat.return_value = '''
        {
            "is_correct": false,
            "feedback": "很遗憾，你的指认还是不正确。",
            "truth": "真凶是王五...",
            "comments": "两次机会都用完了，游戏结束。"
        }
        '''

        with patch('time.time', return_value=1697387400.0):
            result = await process_accusation(mock_game_session, "3", "他有经济纠纷")

        assert result["is_correct"] == False
        assert result["stats"]["accuracy"] == 50  # 第二次尝试，准确率50%
        assert mock_game_session.accuse_attempts == 2
        assert mock_game_session.status == GameStatus.FINISHED  # 机会用完，游戏结束
        mock_save.assert_called_once()


@pytest.mark.asyncio
async def test_process_accusation_llm_error(mock_game_session):
    """测试LLM调用失败时使用默认报告"""
    with patch('backend.core.game.case_closing.llm') as mock_llm, \
         patch('backend.core.game.case_closing.save_session') as mock_save:

        # 模拟LLM调用失败
        mock_llm.chat.side_effect = Exception("LLM service unavailable")

        with patch('time.time', return_value=1697387400.0):
            result = await process_accusation(mock_game_session, "2", "她是凶手")

        assert result["is_correct"] == True
        assert "恭喜你" in result["report"]
        assert "感谢你参与" in result["report"]
        assert result["truth"] == mock_game_session.case_data.truth
        mock_save.assert_called_once()


def test_calculate_game_stats(mock_game_session):
    """测试游戏统计数据计算"""
    # 测试第一次指认后的统计
    mock_game_session.accuse_attempts = 1
    with patch('time.time', return_value=1697387400.0):  # 20:30，用时30分钟
        stats = _calculate_game_stats(mock_game_session)

    assert stats["total_time"] == 1800
    assert stats["total_rounds"] == 5
    assert stats["clue_collection_rate"] == pytest.approx(66.67)  # 收集了2/3的线索
    assert stats["accuracy"] == 100
    assert stats["accuse_attempts"] == 1
    assert stats["max_attempts"] == 2

    # 测试第二次指认后的统计
    mock_game_session.accuse_attempts = 2
    stats = _calculate_game_stats(mock_game_session)
    assert stats["accuracy"] == 50
    assert stats["accuse_attempts"] == 2


def test_generate_dialogue_summary():
    """测试对话历史摘要生成"""
    # 空对话
    assert _generate_dialogue_summary([]) == "无对话历史"

    # 少量对话
    dialogue_history = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好，有什么可以帮你的？"}
    ]
    summary = _generate_dialogue_summary(dialogue_history)
    assert "1. 用户: 你好" in summary
    assert "2. 系统: 你好，有什么可以帮你的？" in summary

    # 长对话，应该只保留最近10轮
    dialogue_history = []
    for i in range(15):
        dialogue_history.append({"role": "user", "content": f"问题{i}"})
        dialogue_history.append({"role": "assistant", "content": f"回答{i}"})

    summary = _generate_dialogue_summary(dialogue_history)
    assert len(summary.split("\n")) == 10  # 只保留最近10轮
    assert "问题10" in summary  # 第10轮的内容应该在摘要中
    assert "问题0" not in summary  # 最早的内容不应该在摘要中


def test_generate_dialogue_summary_long_content():
    """测试长内容的截断处理"""
    dialogue_history = [
        {"role": "user", "content": "这是一个非常长的问题，长度超过了50个字符，应该被截断显示。" * 3}
    ]
    summary = _generate_dialogue_summary(dialogue_history)
    assert "..." in summary  # 应该有省略号
    assert len(summary) < 100  # 摘要应该比较短
