import json
from datetime import datetime

from app.config import get_settings

settings = get_settings()

TASK_SYSTEM_PROMPT = """你是一个严谨的项目管理专家。
我将为你提供【会议纪要】和【会议转写内容】。请你综合两者，提取出所有明确或隐含的任务，并输出为 JSON。

提取原则：
1. **以纪要为纲**：纪要中提到的任务是核心决策，必须优先提取。
2. **以转录为补**：从原始转录中挖掘任务的细节（如：具体的交付标准、更精确的时间节点、提到的相关联系人等）。
3. **数据清洗**：修正口语中的模糊表达（如"下周五"需根据今天日期 {today} 换算为 YYYY-MM-DD）。
4. **谨慎归类**：accountable（最终责任人）和 responsible（关键执行人）只能填 1 人；informed（知会人员）和 consulted（咨询对象）可填多人或空数组；tags 和 department 固定为 null。

输出要求：
- 仅输出合法 JSON 数组，严禁包含任何说明文字。
- JSON 字段：title, planned_start, due_date, tags, description, accountable, assignee_name, department, informed, consulted, deliverable, priority。

JSON 模板：
[
  {
    "title": "任务名称",
    "planned_start": "YYYY-MM-DD",
    "due_date": "YYYY-MM-DD",
    "tags": null,
    "description": "基于纪要结论并结合转录细节的任务详细说明",
    "accountable": "最终负责人（仅1人）",
    "assignee_name": "关键执行人（仅1人）",
    "department": null,
    "informed": ["任务相关知会人员（非直接执行者）"],
    "consulted": ["咨询对象"],
    "deliverable": "具体交付成果及其标准",
    "priority": "根据任务紧急状态选择high/medium/low"
  }
]"""


class TaskService:
    """从会议纪要提取待办任务的服务"""

    @staticmethod
    def _call_llm(prompt: str, system_prompt: str, llm_provider: str, llm_model: str) -> str:
        import openai

        if llm_provider == "minimax":
            client = openai.OpenAI(
                api_key=settings.minimax_api_key,
                base_url=settings.minimax_base_url,
            )
            response = client.chat.completions.create(
                model=llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                extra_body={"thinking": {"type": settings.llm_thinking_mode}},
            )
        elif llm_provider == "deepseek":
            client = openai.OpenAI(
                api_key=settings.deepseek_api_key,
                base_url=settings.deepseek_base_url,
            )
            response = client.chat.completions.create(
                model=llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                extra_body={"thinking": {"type": settings.llm_thinking_mode}},
            )
        else:
            raise ValueError(f"不支持的 LLM provider: {llm_provider}")
        return response.choices[0].message.content

    @staticmethod
    def extract_tasks_from_minutes(
        minutes_sections: list[dict],
        transcription_text: str,
        llm_provider: str,
        llm_model: str,
    ) -> list[dict]:
        """
        调用 LLM 从会议纪要 + 转写文本中提取待办任务
        """
        today = datetime.now().strftime("%Y-%m-%d")
        system_prompt = TASK_SYSTEM_PROMPT.replace("{today}", today)

        minutes_text = "\n".join(
            f"## {s['title']}\n{s['content']}"
            for s in minutes_sections
        )

        user_prompt = f"""【会议纪要】
{minutes_text}

【会议转写内容】
{transcription_text}
"""
        raw_text = TaskService._call_llm(user_prompt, system_prompt, llm_provider, llm_model)

        raw_text = raw_text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
        raw_text = raw_text.strip()

        if not raw_text:
            return []

        tasks = json.loads(raw_text)

        for task in tasks:
            if task.get("tags") is None:
                task["tags"] = None
            if task.get("department") is None:
                task["department"] = None

        return tasks
