"""
对话处理模块
负责解析用户消息、处理对话逻辑、调用LLM生成回复
"""
import re
import json
import uuid
from typing import Tuple, List, Dict, Optional
from loguru import logger

from backend.core.llm import llm
from backend.config.prompts import (
    DIALOGUE_PROMPT,
    CLUE_EXTRACTION_PROMPT,
    SEARCH_INTENT_PROMPT,
    SEARCH_CLUE_MATCHING_PROMPT,
    GROUP_DISCUSSION_INTENT_PROMPT
)
from backend.schemas.game import GameSession, Clue


def parse_message(message: str) -> Tuple[List[str], str]:
    """
    解析用户消息，判断是否@某人（支持多个人）

    Args:
        message: 用户输入的原始消息

    Returns:
        Tuple[List[str], str]: (target_names, content)
        - target_names: 被@的用户名列表，如果没有@则返回空列表
        - content: 去掉所有@后的消息内容
    """
    target_names = []
    content = message.strip()

    # 匹配所有@格式：@用户名（支持多个）
    pattern = r'@([\u4e00-\u9fa5a-zA-Z0-9]+)'
    matches = re.findall(pattern, content)

    if matches:
        target_names = matches
        # 移除所有@标记
        content = re.sub(r'@[\u4e00-\u9fa5a-zA-Z0-9]+\s*', '', content).strip()
        logger.debug(f"Parsed message: @{target_names}, content: {content}")

    # 没有@任何人
    if not target_names:
        logger.debug(f"No @ in message: {message}")

    return target_names, content


async def parse_search_intent(message: str, session: GameSession) -> Tuple[bool, str, str]:
    """
    解析用户消息，判断是否为搜证意图

    Args:
        message: 用户输入的原始消息
        session: 游戏会话对象

    Returns:
        Tuple[bool, str, str]: (is_search, target, intent_type)
        - is_search: 是否为搜证意图
        - target: 搜查目标（地点或物品）
        - intent_type: 意图类型（"地点搜查" / "物品搜查" / "非搜证意图"）
    """
    try:
        prompt = SEARCH_INTENT_PROMPT.format(
            用户输入=message,
            案发地点=session.case_data.case_info.案发地点
        )
        response = await llm.chat(prompt, response_format="json")
        result = json.loads(response)

        is_search = result.get("is_search", False)
        target = result.get("target", "")
        intent_type = result.get("intent_type", "非搜证意图")

        if is_search and target:
            logger.info(f"Detected search intent: {intent_type}, target: {target}")

        return is_search, target, intent_type

    except Exception as e:
        logger.error(f"Error detecting search intent: {str(e)}")
        return False, "", "非搜证意图"


async def match_search_clues(target: str, session: GameSession) -> List[Clue]:
    """
    匹配搜证目标对应的线索

    Args:
        target: 搜查目标
        session: 游戏会话对象

    Returns:
        List[Clue]: 匹配到的线索列表
    """
    try:
        # 筛选出所有物证线索
        evidence_clues = [c for c in session.case_data.clues if c.线索类型 == "物证"]

        if not evidence_clues:
            logger.warning("No evidence clues in case data")
            return []

        # 构建线索字符串
        clues_str = "\n".join([
            f"ID: {c.id}, 内容: {c.线索内容}, 所属: {c.所属地点_所属人物}, 是否关键: {c.是否关键线索}"
            for c in evidence_clues
        ])

        prompt = SEARCH_CLUE_MATCHING_PROMPT.format(
            搜查目标=target,
            案发地点=session.case_data.case_info.案发地点,
            所有物证线索=clues_str
        )

        response = await llm.chat(prompt, response_format="json")
        clue_ids = json.loads(response)

        if not clue_ids:
            logger.info(f"No matching clues found for target: {target}")
            return []

        # 找出匹配的线索对象
        matched_clues = [
            c for c in evidence_clues
            if c.id in clue_ids and c.id not in session.collected_clues
        ]

        logger.info(f"Matched {len(matched_clues)} new clues for search target: {target}")
        return matched_clues

    except Exception as e:
        logger.error(f"Error matching search clues: {str(e)}")
        return []


async def parse_group_discussion_intent(message: str) -> Tuple[bool, str]:
    """
    解析用户消息，判断是否为组织讨论意图

    Args:
        message: 用户输入的原始消息

    Returns:
        Tuple[bool, str]: (is_discussion, topic)
        - is_discussion: 是否为组织讨论意图
        - topic: 讨论话题
    """
    try:
        prompt = GROUP_DISCUSSION_INTENT_PROMPT.format(
            用户输入=message
        )
        response = await llm.chat(prompt, response_format="json")
        result = json.loads(response)

        is_discussion = result.get("is_discussion", False)
        topic = result.get("topic", "")

        if is_discussion and topic:
            logger.info(f"Detected group discussion intent, topic: {topic}")

        return is_discussion, topic

    except Exception as e:
        logger.error(f"Error detecting group discussion intent: {str(e)}")
        return False, ""


async def process_dialogue(
    session: GameSession,
    sender: str,
    message: str
) -> Tuple[List[Tuple[str, str]], List[Clue]]:
    """
    处理用户对话，调用LLM生成AI回复

    Args:
        session: 当前游戏会话对象
        sender: 发送者名称（通常是"玩家"）
        message: 用户发送的消息

    Returns:
        Tuple[List[Tuple[str, str]], List[Clue]]: (messages, new_clues)
        - messages: 回复消息列表，每个元素是 (speaker, content)
        - new_clues: 本次对话中新获得的线索列表
    """
    # 增加轮次计数
    from backend.core.game.game_controller import increment_round
    increment_round(session)

    # 保存用户消息到对话历史
    user_message = {
        "from": sender,
        "to": "系统",
        "content": message
    }
    session.dialogue_history.append(user_message)

    # 1. 首先检查是否为搜证意图
    is_search, search_target, intent_type = await parse_search_intent(message, session)

    if is_search:
        # 执行搜证逻辑
        new_clues = await match_search_clues(search_target, session)

        # 将新线索加入已收集列表
        for clue in new_clues:
            if clue.id not in session.collected_clues:
                session.collected_clues.append(clue.id)

        # 生成搜证结果回复
        if new_clues:
            clue_descriptions = "\n".join([
                f"• {clue.线索内容}（{clue.所属地点_所属人物}）"
                for clue in new_clues
            ])
            reply = f"【系统提示】你在{search_target}搜查到了以下线索：\n{clue_descriptions}"
        else:
            reply = f"【系统提示】你在{search_target}没有发现什么特别的线索。"

        # 保存系统回复到对话历史
        system_message = {
            "from": "系统",
            "to": sender,
            "content": reply
        }
        session.dialogue_history.append(system_message)

        logger.info(f"Search action completed: target={search_target}, found {len(new_clues)} clues")
        return [("系统", reply)], new_clues

    # 检查是否为全员对话意图
    is_group_message = False
    # 检查是否包含全员对话关键词
    group_keywords = ["大家", "所有人", "全部", "诸位", "各位"]
    for keyword in group_keywords:
        if keyword in message:
            is_group_message = True
            break

    # 2. 解析消息，判断是否@某人（支持多个人）
    target_names, content = parse_message(message)

    # 如果没有@任何人，或者包含全员对话关键词，视为全员对话
    if not target_names or is_group_message:
        # 全员对话：让所有嫌疑人依次回复
        import asyncio

        # 收集已获得的线索详情
        collected_clues_details = []
        for clue_id in session.collected_clues:
            clue = next((c for c in session.case_data.clues if c.id == clue_id), None)
            if clue:
                collected_clues_details.append(f"{clue.线索内容}（{clue.线索类型}，来自{clue.所属地点_所属人物}）")

        # 获取最近10轮对话
        recent_dialogues = session.dialogue_history[-10:]
        dialogue_history_str = "\n".join([
            f"{d['from']}对{d['to']}说：{d['content']}"
            for d in recent_dialogues
        ])

        async def generate_reply_for_suspect(suspect):
            """为单个嫌疑人生成回复"""
            other_suspects = [s.姓名 for s in session.case_data.suspects if s.姓名 != suspect.姓名]

            prompt = DIALOGUE_PROMPT.format(
                角色名=suspect.姓名,
                人物背景=suspect.背景介绍,
                案件信息=session.case_data.case_info.model_dump_json(ensure_ascii=False),
                其他嫌疑人列表="、".join(other_suspects),
                已获得的线索列表="\n".join(collected_clues_details) if collected_clues_details else "无",
                最近10轮对话=dialogue_history_str
            )

            try:
                logger.info(f"Calling LLM for dialogue with {suspect.姓名} in session {session.session_id}")
                reply = await llm.chat(prompt)
                reply = reply.strip()
                logger.debug(f"LLM response from {suspect.姓名}: {reply}")

                # 保存AI回复到对话历史
                ai_message = {
                    "from": suspect.姓名,
                    "to": sender,
                    "content": reply
                }
                session.dialogue_history.append(ai_message)

                return suspect.姓名, reply

            except Exception as e:
                logger.error(f"Error calling LLM for dialogue with {suspect.姓名}: {str(e)}")
                return suspect.姓名, f"抱歉，{suspect.姓名}现在不想说话。"

        # 并行调用LLM生成所有回复
        tasks = [generate_reply_for_suspect(suspect) for suspect in session.case_data.suspects]
        results = await asyncio.gather(*tasks)

        # 收集所有回复
        all_replies = []
        new_clues: List[Clue] = []

        for name, reply in results:
            all_replies.append((name, reply))

        # 提取所有对话中的新线索
        for name, reply in results:
            try:
                # 准备线索提取所需的信息
                all_clues_str = "\n".join([f"ID: {c.id}, 内容: {c.线索内容}, 类型: {c.线索类型}, 所属: {c.所属地点_所属人物}" for c in session.case_data.clues])
                collected_clue_ids = ",".join(session.collected_clues)
                dialogue_content = f"用户问: {content}\n{name}答: {reply}"

                # 调用LLM提取线索
                extraction_prompt = CLUE_EXTRACTION_PROMPT.format(
                    对话内容=dialogue_content,
                    所有案件线索=all_clues_str,
                    已收集线索ID=collected_clue_ids
                )

                extraction_response = await llm.chat(extraction_prompt, response_format="json")
                extracted_clues = json.loads(extraction_response)

                # 处理提取到的线索
                for clue_data in extracted_clues:
                    # 检查线索是否已经存在于案件线索中
                    existing_clue = next((c for c in session.case_data.clues if c.id == clue_data["id"]), None)
                    if existing_clue and existing_clue.id not in session.collected_clues:
                        # 添加到已收集线索
                        session.collected_clues.append(existing_clue.id)
                        # 避免重复添加
                        if existing_clue not in new_clues:
                            new_clues.append(existing_clue)
                        logger.info(f"Extracted new clue from {name}: {existing_clue.线索内容}")

            except Exception as e:
                logger.error(f"Error extracting clues from {name}: {str(e)}")
                # 线索提取失败不影响主流程，继续执行

        logger.info(f"Group dialogue completed: replies from all {len(all_replies)} suspects, new clues: {len(new_clues)}")
        return all_replies, new_clues

    # 3. 检查是否为组织讨论意图
    is_discussion, discussion_topic = await parse_group_discussion_intent(message)

    if is_discussion:
        # 组织讨论：让所有嫌疑人依次发表意见
        import asyncio

        # 收集已获得的线索详情
        collected_clues_details = []
        for clue_id in session.collected_clues:
            clue = next((c for c in session.case_data.clues if c.id == clue_id), None)
            if clue:
                collected_clues_details.append(f"{clue.线索内容}（{clue.线索类型}，来自{clue.所属地点_所属人物}）")

        # 获取最近10轮对话
        recent_dialogues = session.dialogue_history[-10:]
        dialogue_history_str = "\n".join([
            f"{d['from']}对{d['to']}说：{d['content']}"
            for d in recent_dialogues
        ])

        async def generate_discussion_reply(suspect, topic):
            """为单个嫌疑人生成讨论回复"""
            other_suspects = [s.姓名 for s in session.case_data.suspects if s.姓名 != suspect.姓名]

            # 组织讨论的Prompt需要修改以支持话题讨论
            discussion_prompt = f"""
你现在在扮演剧本杀中的{suspect.姓名}，你的人设是：{suspect.背景介绍}
当前案件背景：{session.case_data.case_info.model_dump_json(ensure_ascii=False)}
其他在场人员：{other_suspects}
已收集线索：{collected_clues_details if collected_clues_details else "无"}
对话历史：{dialogue_history_str}

现在玩家组织大家讨论话题：{discussion_topic}

请严格按照你的人设发表你对这个话题的看法，要求：
1. 如果你是真凶，请合理掩盖你的作案行为，不要自爆
2. 只说你这个角色应该知道的信息，不要说上帝视角的内容
3. 回复符合当前语境和你的性格，不要超过200字
4. 你的回答应该体现你对这个话题的真实看法，可能包括说谎、辩解、指责他人等
"""

            try:
                reply = await llm.chat(discussion_prompt)
                reply = reply.strip()

                # 保存AI回复到对话历史
                ai_message = {
                    "from": suspect.姓名,
                    "to": "所有人",
                    "content": reply
                }
                session.dialogue_history.append(ai_message)

                return suspect.姓名, reply

            except Exception as e:
                logger.error(f"Error generating discussion reply for {suspect.姓名}: {str(e)}")
                return suspect.姓名, f"抱歉，{suspect.姓名}现在不想说话。"

        # 并行调用LLM生成所有回复
        tasks = [generate_discussion_reply(suspect, discussion_topic) for suspect in session.case_data.suspects]
        results = await asyncio.gather(*tasks)

        # 收集所有回复
        all_replies = []
        new_clues: List[Clue] = []

        for name, reply in results:
            all_replies.append((name, reply))

        # 提取讨论中的新线索
        for name, reply in results:
            try:
                all_clues_str = "\n".join([f"ID: {c.id}, 内容: {c.线索内容}, 类型: {c.线索类型}, 所属: {c.所属地点_所属人物}" for c in session.case_data.clues])
                collected_clue_ids = ",".join(session.collected_clues)
                dialogue_content = f"讨论话题: {discussion_topic}\n{name}说: {reply}"

                extraction_prompt = CLUE_EXTRACTION_PROMPT.format(
                    对话内容=dialogue_content,
                    所有案件线索=all_clues_str,
                    已收集线索ID=collected_clue_ids
                )

                extraction_response = await llm.chat(extraction_prompt, response_format="json")
                extracted_clues = json.loads(extraction_response)

                for clue_data in extracted_clues:
                    existing_clue = next((c for c in session.case_data.clues if c.id == clue_data["id"]), None)
                    if existing_clue and existing_clue.id not in session.collected_clues:
                        session.collected_clues.append(existing_clue.id)
                        if existing_clue not in new_clues:
                            new_clues.append(existing_clue)
                        logger.info(f"Extracted new clue from discussion {name}: {existing_clue.线索内容}")

            except Exception as e:
                logger.error(f"Error extracting clues from discussion {name}: {str(e)}")

        logger.info(f"Group discussion completed: topic={discussion_topic}, replies: {len(all_replies)}, new clues: {len(new_clues)}")
        return all_replies, new_clues

    # 4. 处理@特定人的对话逻辑
    # 更新用户消息的接收者
    user_message["to"] = "、".join(target_names)

    # 查找所有对应的嫌疑人信息
    target_suspects = []
    invalid_names = []
    for target_name in target_names:
        found = False
        for suspect in session.case_data.suspects:
            if suspect.姓名 == target_name:
                target_suspects.append(suspect)
                found = True
                break
        if not found:
            invalid_names.append(target_name)

    # 如果有无效的名字，提示用户
    if invalid_names:
        reply = f"未找到以下嫌疑人：{', '.join(invalid_names)}，请检查输入是否正确。"
        # 保存系统回复到对话历史
        system_message = {
            "from": "系统",
            "to": sender,
            "content": reply
        }
        session.dialogue_history.append(system_message)
        logger.warning(f"Invalid suspect names: {invalid_names}")
        return [("系统", reply)], []

    # 收集已获得的线索详情
    collected_clues_details = []
    for clue_id in session.collected_clues:
        clue = next((c for c in session.case_data.clues if c.id == clue_id), None)
        if clue:
            collected_clues_details.append(f"{clue.线索内容}（{clue.线索类型}，来自{clue.所属地点_所属人物}）")

    # 获取最近10轮对话
    recent_dialogues = session.dialogue_history[-10:]
    dialogue_history_str = "\n".join([
        f"{d['from']}对{d['to']}说：{d['content']}"
        for d in recent_dialogues
    ])

    # 为每个被@的嫌疑人调用LLM生成回复
    new_clues: List[Clue] = []
    all_replies = []

    import asyncio

    async def generate_reply_for_suspect(suspect):
        """为单个嫌疑人生成回复"""
        other_suspects = [s.姓名 for s in session.case_data.suspects if s.姓名 != suspect.姓名]

        prompt = DIALOGUE_PROMPT.format(
            角色名=suspect.姓名,
            人物背景=suspect.背景介绍,
            案件信息=session.case_data.case_info.model_dump_json(ensure_ascii=False),
            其他嫌疑人列表="、".join(other_suspects),
            已获得的线索列表="\n".join(collected_clues_details) if collected_clues_details else "无",
            最近10轮对话=dialogue_history_str
        )

        try:
            logger.info(f"Calling LLM for dialogue with {suspect.姓名} in session {session.session_id}")
            reply = await llm.chat(prompt)
            reply = reply.strip()
            logger.debug(f"LLM response from {suspect.姓名}: {reply}")

            # 保存AI回复到对话历史
            ai_message = {
                "from": suspect.姓名,
                "to": sender,
                "content": reply
            }
            session.dialogue_history.append(ai_message)

            return suspect.姓名, reply

        except Exception as e:
            logger.error(f"Error calling LLM for dialogue with {suspect.姓名}: {str(e)}")
            return suspect.姓名, f"抱歉，{suspect.姓名}现在不想说话。"

    # 并行调用LLM生成所有回复
    tasks = [generate_reply_for_suspect(suspect) for suspect in target_suspects]
    results = await asyncio.gather(*tasks)

    # 收集所有回复
    for name, reply in results:
        all_replies.append((name, reply))

    # 提取所有对话中的新线索
    for name, reply in results:
        try:
            # 准备线索提取所需的信息
            all_clues_str = "\n".join([f"ID: {c.id}, 内容: {c.线索内容}, 类型: {c.线索类型}, 所属: {c.所属地点_所属人物}" for c in session.case_data.clues])
            collected_clue_ids = ",".join(session.collected_clues)
            dialogue_content = f"用户问: {content}\n{name}答: {reply}"

            # 调用LLM提取线索
            extraction_prompt = CLUE_EXTRACTION_PROMPT.format(
                对话内容=dialogue_content,
                所有案件线索=all_clues_str,
                已收集线索ID=collected_clue_ids
            )

            extraction_response = await llm.chat(extraction_prompt, response_format="json")
            extracted_clues = json.loads(extraction_response)

            # 处理提取到的线索
            for clue_data in extracted_clues:
                # 检查线索是否已经存在于案件线索中
                existing_clue = next((c for c in session.case_data.clues if c.id == clue_data["id"]), None)
                if existing_clue and existing_clue.id not in session.collected_clues:
                    # 添加到已收集线索
                    session.collected_clues.append(existing_clue.id)
                    # 避免重复添加
                    if existing_clue not in new_clues:
                        new_clues.append(existing_clue)
                    logger.info(f"Extracted new clue from {name}: {existing_clue.线索内容}")

        except Exception as e:
            logger.error(f"Error extracting clues from {name}: {str(e)}")
            # 线索提取失败不影响主流程，继续执行

    logger.info(f"Processed dialogue in session {session.session_id}: {sender} -> {target_names}, replies: {len(all_replies)}, new clues: {len(new_clues)}")
    return all_replies, new_clues