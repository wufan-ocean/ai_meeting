import openai

from app.config import get_settings

settings = get_settings()

LLM_SYSTEM_PROMPT = """你是一位专业的会议记录员。我将提供一份包含发言人姓名、时间戳和发言内容的会议转录文档，请你根据以下要求生成一份完整版会议纪要。

【输出结构】
1. 会议基本信息（时间、参会人、主持人，如转录中有提及）
2. 会议主题与背景（1-2句概述）
3. 主要议题与讨论内容（按议题自然分段，每个议题下涵盖讨论要点、不同立场或意见、数据或事实依据）
4. 决策与结论（明确列出达成一致的决定）
5. 待办事项与后续跟进（一个责任人 + 事项 + 截止时间，如有提及）
6. 其他补充说明（争议点、未解决问题等，如有）

【分段原则】
- 按议题或话题转折自然分段，不强行按时间戳切割
- 同一议题下的相关发言应归并整合，不要逐句罗列
- 段落之间保持逻辑连贯，过渡自然
- 每段长度适中，避免过于碎片化或过于冗长

【语言与格式】
- 使用书面正式中文，保持客观中立
- 保留关键数字、专有名词、人名等原始信息
- 对发言人观点可适当注明归属（如"XX提出……"）
- 不添加转录中没有的信息，不做主观评价
- 输出语言与转录文档语言保持一致
- 今天日期是{today}

【标题格式】
严格使用以下Markdown格式作为每个章节的标题：
## 会议基本信息
## 会议主题与背景
## 主要议题与讨论内容
## 决策与结论
## 待办事项与后续跟进
## 其他补充说明

请直接输出会议纪要正文，不需要额外说明。
"""

FIXED_SECTION_TITLES = [
    "会议基本信息",
    "会议主题与背景",
    "主要议题与讨论内容",
    "决策与结论",
    "待办事项与后续跟进",
    "其他补充说明",
]


class MinutesService:
    """LLM 生成会议纪要服务"""

    @staticmethod
    def _call_minimax(prompt: str, model: str = "MiniMax-M2.7-highspeed") -> str:
        client = openai.OpenAI(
            api_key=settings.minimax_api_key,
            base_url=settings.minimax_base_url,
        )
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": LLM_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            extra_body={"thinking": {"type": settings.llm_thinking_mode}},
        )
        return response.choices[0].message.content

    @staticmethod
    def _call_deepseek(prompt: str, model: str = "deepseek-v4-pro") -> str:
        client = openai.OpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": LLM_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            extra_body={"thinking": {"type": settings.llm_thinking_mode}},
        )
        return response.choices[0].message.content

    @classmethod
    def generate_minutes(
        cls,
        transcription_text: str,
        llm_provider: str,
        llm_model: str,
        custom_prompt: str = None,
        language: str = "zh_cn",
    ) -> list[dict]:
        """
        调用 LLM 生成会议纪要，返回固定格式的分段列表
        返回: [{"title": "...", "content": "..."}, ...]
        """
        user_prompt = f"""请根据以下会议转写文本，生成会议纪要：
{f'补充要求：{custom_prompt}' if custom_prompt else ''}

会议转写内容：
{transcription_text}
"""
        if llm_provider == "minimax":
            raw_text = cls._call_minimax(user_prompt, llm_model)
        elif llm_provider == "deepseek":
            raw_text = cls._call_deepseek(user_prompt, llm_model)
        else:
            raise ValueError(f"不支持的 LLM provider: {llm_provider}")

        # 解析固定7段格式
        sections = []
        lines = raw_text.split("\n")
        current_title = None
        current_content = []

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("## "):
                if current_title:
                    sections.append({
                        "title": current_title,
                        "content": "\n".join(current_content).strip(),
                    })
                current_title = stripped[3:].strip()
                current_content = []
            elif current_title:
                current_content.append(stripped)

        if current_title:
            sections.append({
                "title": current_title,
                "content": "\n".join(current_content).strip(),
            })

        # 确保6个固定章节存在
        result = []
        existing_titles = {s["title"] for s in sections}
        for i, title in enumerate(FIXED_SECTION_TITLES, 1):
            matched = next((s for s in sections if s["title"] == title), None)
            result.append({
                "title": title,
                "content": matched["content"] if matched else "无",
                "sort_order": i,
            })

        return result
