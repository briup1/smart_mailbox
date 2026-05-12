import json
import logging
import re
from typing import Optional

from deepagents import create_deep_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_deepseek import ChatDeepSeek
from langchain_openai import ChatOpenAI

from agent.config import settings
from agent.models import Action, ClassifyRequest, ClassifyResponse, SkillResult
from agent.prompt_builder import build_system_prompt, format_email_content
from agent.skill_loader import SkillMetadata, load_skills

logger = logging.getLogger(__name__)


class _PatchedChatDeepSeek(ChatDeepSeek):

    def _get_request_payload(self, input_, *, stop=None, **kwargs):
        payload = super()._get_request_payload(input_, stop=stop, **kwargs)
        if not isinstance(input_, list):
            input_ = list(input_) if hasattr(input_, "__iter__") else [input_]
        payload_msgs = payload.get("messages", [])
        for i, msg_dict in enumerate(payload_msgs):
            if msg_dict.get("role") != "assistant" or i >= len(input_):
                continue
            rc = getattr(input_[i], "additional_kwargs", {}).get("reasoning_content")
            if rc:
                msg_dict["reasoning_content"] = rc
        return payload


def _make_llm(base_url: str, api_key: str, model: str, timeout: int) -> BaseChatModel:
    if "deepseek" in model.lower():
        return _PatchedChatDeepSeek(
            api_base=base_url,
            api_key=api_key,
            model=model,
            temperature=settings.llm_temperature,
            timeout=timeout,
            reasoning_effort="low",
            extra_body={"thinking": {"type": "enabled"}},
        )

    if "claude" in model.lower():
        anthropic_base_url = base_url.rstrip("/")
        if anthropic_base_url.endswith("/v1"):
            anthropic_base_url = anthropic_base_url[:-3]
        return ChatAnthropic(
            base_url=anthropic_base_url,
            api_key=api_key,
            model=model,
            temperature=settings.llm_temperature,
            timeout=timeout,
        )

    return ChatOpenAI(
        base_url=base_url,
        api_key=api_key,
        model=model,
        temperature=settings.llm_temperature,
        timeout=timeout,
    )


def _extract_json_from_response(text: str) -> dict:
    """从 Agent 响应文本中提取 JSON 对象。

    Agent 可能返回带或不带 markdown 代码块的 JSON。
    """
    text = text.strip()

    # 尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 尝试提取 ```json ... ``` 代码块
    pattern = r"```(?:json)?\s*\n?(.*?)```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 尝试找到第一个 { ... } 对
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    raise ValueError(f"无法从 Agent 响应中提取 JSON: {text[:200]}")


def _build_actions(
    category: Optional[str],
    confidence: float,
) -> list[Action]:
    """根据分类结果和置信度构建动作列表。"""
    actions: list[Action] = []

    tag_map = {
        "shipping": "海运",
        "advertisement": "广告",
        "other": "其他",
    }

    if category and category in tag_map:
        actions.append(Action(type="add_tag", value=tag_map[category]))

    if category == "advertisement":
        actions.append(Action(type="mark_read", value=True))

    if confidence >= settings.confidence_threshold and category:
        folder_map = {
            "shipping": "海运邮件",
            "advertisement": "广告邮件",
        }
        if category in folder_map:
            actions.append(
                Action(type="move_to_folder", value=folder_map[category])
            )

    return actions


class AgentService:
    def __init__(self):
        self._agent = None
        self._skills: list[SkillMetadata] = []
        self._system_prompt: str = ""

    def initialize(self):
        """初始化 Agent（应用启动时调用）。"""
        self._skills = load_skills(settings.skills_dir)
        logger.info("Loaded %d skills", len(self._skills))
        for skill in self._skills:
            logger.info("  - %s: %s", skill.name, skill.description)

        self._system_prompt = build_system_prompt(self._skills)

        llm = _make_llm(
            base_url=settings.base_url,
            api_key=settings.api_key,
            model=settings.model_name,
            timeout=settings.timeout,
        )

        self._agent = create_deep_agent(
            model=llm,
            system_prompt=self._system_prompt,
            skills=[settings.skills_dir],
        )
        logger.info("Agent initialized with model: %s", settings.model_name)

    async def classify_email(self, request: ClassifyRequest) -> ClassifyResponse:
        """对邮件进行分类并返回处理结果。"""
        if self._agent is None:
            return ClassifyResponse(
                message_id=request.message_id,
                status="error",
                error="Agent not initialized",
            )

        email_content = format_email_content(
            message_id=request.message_id,
            from_=request.from_,
            subject=request.subject,
            body=request.body,
            received_at=request.received_at,
        )

        try:
            result = self._agent.invoke(
                {"messages": [{"role": "user", "content": email_content}]},
            )

            # 提取 Agent 最后一条消息
            messages = result.get("messages", [])
            if not messages:
                raise ValueError("Agent returned no messages")

            last_message = messages[-1]
            response_text = last_message.content if hasattr(last_message, "content") else str(last_message)

            parsed = _extract_json_from_response(response_text)

            category = parsed.get("category")
            confidence = float(parsed.get("confidence", 0.0))
            matched_skill = parsed.get("matched_skill")
            skill_data = parsed.get("skill_data")

            skill_result = None
            if matched_skill and skill_data:
                skill_result = SkillResult(skill=matched_skill, data=skill_data)

            actions = _build_actions(category, confidence)

            return ClassifyResponse(
                message_id=request.message_id,
                status="success",
                category=category,
                confidence=confidence,
                skill_result=skill_result,
                actions=actions,
            )

        except Exception as e:
            logger.exception("Failed to classify email %s", request.message_id)
            return ClassifyResponse(
                message_id=request.message_id,
                status="error",
                error=f"Failed to classify email: {e!s}",
            )

    @property
    def skills_count(self) -> int:
        return len(self._skills)

    def check_api_status(self) -> str:
        if self._agent is not None:
            return "ready"
        return "not_initialized"
