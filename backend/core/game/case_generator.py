"""
案件生成模块
负责调用LLM生成完整的剧本杀案件数据，以及生成案件开场介绍
"""
import json
from typing import Optional
from backend.utils.logger import logger

from backend.core.llm import llm
from backend.config.prompts import CASE_GENERATION_PROMPT
from backend.schemas.game import CaseData


async def generate_case() -> Optional[CaseData]:
    """
    调用LLM生成完整的案件数据

    Returns:
        CaseData: 生成的案件数据，如果生成失败返回None
    """
    logger.info("开始生成案件数据")

    try:
        # 调用LLM生成案件（异步调用）
        case_dict = await llm.generate_json(
            prompt=CASE_GENERATION_PROMPT,
            temperature=0.7
        )

        logger.debug(f"LLM返回结果: {case_dict}")

        # 验证并转换为CaseData对象
        case_data = CaseData.model_validate(case_dict, by_alias=True)

        logger.info(f"案件生成成功，包含{len(case_data.suspects)}个嫌疑人，{len(case_data.clues)}条线索")
        logger.debug(f"案件信息: {case_data.case_info}")

        return case_data

    except Exception as e:
        logger.error(f"生成案件失败: {str(e)}", exc_info=True)
        return None


def generate_case_intro(case_data: CaseData) -> str:
    """
    根据案件数据生成开场介绍文本

    Args:
        case_data: 案件数据对象

    Returns:
        str: 格式化的开场介绍文本
    """
    logger.info("生成案件开场介绍")

    try:
        case_info = case_data.case_info

        # 构建开场介绍
        intro = f"""【案件开场】
欢迎来到本次剧本杀推理游戏！

{case_info.案发地点}发生了一起命案，死者是{case_info.死者信息}。
经法医鉴定，死因为{case_info.死因}，死亡时间大约在{case_info.死亡时间}。

现场有{len(case_data.suspects)}名嫌疑人，他们都与死者有着千丝万缕的联系。
你的任务是：通过与嫌疑人对话、收集线索，找出真正的凶手。

现在，让我们开始探案吧！
"""

        logger.debug(f"开场介绍生成完成: {intro[:100]}...")
        return intro

    except Exception as e:
        logger.error(f"生成案件介绍失败: {str(e)}", exc_info=True)
        return "案件加载失败，请重新开始游戏。"
