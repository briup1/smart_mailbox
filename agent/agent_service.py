import asyncio
import json
import logging
import re
import time
import uuid
from typing import Optional

from deepagents import create_deep_agent, FilesystemPermission
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_deepseek import ChatDeepSeek
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver

from agent.config import settings
from agent.models import Action, ClassifyOutput, ClassifyRequest, ClassifyResponse, SkillResult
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


def _build_actions(category: Optional[str], confidence: float) -> list[Action]:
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
            actions.append(Action(type="move_to_folder", value=folder_map[category]))
    return actions


def _rule_based_classify(subject: str, from_addr: str) -> tuple[str, float, Optional[str]]:
    text = f"{subject} {from_addr}".lower()
    shipping_keywords = [
        "booking", "vessel", "container", "shipment", "shipping",
        "船", "海运", "cosco", "maersk", "msc", "提单", "订舱",
    ]
    ad_keywords = [
        "advertisement", "promotion", "discount", "offer", "sale",
        "优惠", "促销", "广告", "deal", "limited time",
    ]
    for kw in shipping_keywords:
        if kw in text:
            return "shipping", 0.0, f"Rule-based: matched keyword '{kw}'"
    for kw in ad_keywords:
        if kw in text:
            return "advertisement", 0.0, f"Rule-based: matched keyword '{kw}'"
    return "other", 0.0, "Rule-based: no specific keywords matched"


def _serialize_message(msg) -> dict:
    content = msg.content
    if content is None:
        content = ""
    elif isinstance(content, list):
        texts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                texts.append(block.get("text", ""))
        content = "\n".join(texts)

    msg_type = getattr(msg, "type", "")

    if msg_type == "human":
        return {"role": "user", "content": content}
    if msg_type == "tool":
        return {
            "role": "tool",
            "content": content,
            "tool_call_id": getattr(msg, "tool_call_id", ""),
            "name": getattr(msg, "name", ""),
        }

    tool_calls = getattr(msg, "tool_calls", None) or []
    sc = []
    for tc in tool_calls:
        if isinstance(tc, dict):
            sc.append({
                "id": tc.get("id", ""),
                "type": "function",
                "function": {
                    "name": tc.get("name", ""),
                    "arguments": json.dumps(tc.get("args", {}), ensure_ascii=False),
                },
            })
        else:
            sc.append({
                "id": getattr(tc, "id", ""),
                "type": "function",
                "function": {
                    "name": getattr(tc, "name", ""),
                    "arguments": json.dumps(getattr(tc, "args", {}), ensure_ascii=False),
                },
            })
    result: dict = {"role": "assistant", "content": content}
    if sc:
        result["tool_calls"] = sc
    return result


class AgentService:
    def __init__(self):
        self._agent = None
        self._skills: list[SkillMetadata] = []
        self._system_prompt: str = ""
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._start_time: float = time.monotonic()
        self._active_requests: int = 0

    def _get_semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(settings.max_concurrent)
        return self._semaphore

    def initialize(self):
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
            permissions=[
                FilesystemPermission(
                    operations=["read"],
                    paths=[settings.skills_dir],
                ),
            ],
            checkpointer=InMemorySaver(),
        )
        logger.info("Agent initialized with model: %s", settings.model_name)

    async def classify_email(self, request: ClassifyRequest) -> ClassifyResponse:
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

        semaphore = self._get_semaphore()
        start_time = time.monotonic()
        self._active_requests += 1

        try:
            async with semaphore:
                logger.debug("Classifying email %s", request.message_id)
                result = await asyncio.wait_for(
                    self._agent.ainvoke(
                        {"messages": [{"role": "user", "content": email_content}]},
                        config={"configurable": {"thread_id": request.message_id}},
                    ),
                    timeout=settings.timeout,
                )

            messages = result.get("messages", [])
            if not messages:
                raise ValueError("Agent returned no messages")

            last_message = messages[-1]
            # 检查 last_message 的完整结构
            logger.debug("last_message type=%s has_tool_calls=%s content_type=%s",
                type(last_message).__name__,
                getattr(last_message, 'tool_calls', None),
                type(last_message.content).__name__,
            )
            if hasattr(last_message, 'response_metadata'):
                logger.debug("response_metadata keys: %s", list(last_message.response_metadata.keys()))

            # 优先从 tool 响应中的结构化数据提取
            if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
                logger.debug("tool_calls: %s", [(tc.get('name', ''), tc.get('args', {})[:100] if isinstance(tc.get('args', {}), str) else str(tc.get('args', {}))[:100]) for tc in last_message.tool_calls])

            content = last_message.content

            # 处理 content 可能是列表的情况（tool use + text）
            if isinstance(content, list):
                texts = []
                for block in content:
                    if isinstance(block, dict) and block.get('type') == 'text':
                        texts.append(block.get('text', ''))
                content = '\n'.join(texts)
            elif not isinstance(content, str):
                content = str(content)

            # 尝试从 markdown 代码块中提取 JSON（LLM 常返回文本+JSON 代码块）
            if content.lstrip().startswith("```"):
                end = content.find("```", 3)
                if end > 0:
                    content = content[3:end]
            json_match = re.search(r"```(?:json)?\s*\n?(\{[\s\S]*?\n?\})\s*\n?```", content)
            if json_match:
                content = json_match.group(1)

            try:
                parsed = json.loads(content)
                output = ClassifyOutput(**parsed)
            except (json.JSONDecodeError, TypeError):
                match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})", content)
                if match:
                    output = ClassifyOutput(**json.loads(match.group(1)))
                else:
                    logger.warning(
                        "LLM returned unstructured text for %s, degrading to rule-based",
                        request.message_id,
                    )
                    category, confidence, reason = _rule_based_classify(
                        request.subject, request.from_
                    )
                    actions = _build_actions(category, confidence)
                    self._active_requests -= 1
                    return ClassifyResponse(
                        message_id=request.message_id,
                        status="success",
                        category=category,
                        confidence=confidence,
                        actions=actions,
                    )

            skill_result = None
            if output.matched_skill and output.skill_data:
                skill_result = SkillResult(skill=output.matched_skill, data=output.skill_data)

            actions = _build_actions(output.category, output.confidence)

            duration_ms = int((time.monotonic() - start_time) * 1000)
            logger.info(
                "Classified email %s | category=%s confidence=%.2f duration_ms=%d",
                request.message_id, output.category, output.confidence, duration_ms,
            )

            self._active_requests -= 1
            return ClassifyResponse(
                message_id=request.message_id,
                status="success",
                category=output.category,
                confidence=output.confidence,
                skill_result=skill_result,
                actions=actions,
            )

        except asyncio.TimeoutError:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            logger.warning(
                "LLM timeout for %s | duration_ms=%d | degrading to rule-based",
                request.message_id, duration_ms,
            )
            category, confidence, reason = _rule_based_classify(request.subject, request.from_)
            logger.info("Degraded classification for %s | %s", request.message_id, reason)
            actions = _build_actions(category, confidence)
            self._active_requests -= 1
            return ClassifyResponse(
                message_id=request.message_id,
                status="success",
                category=category,
                confidence=confidence,
                actions=actions,
                skill_result=None,
            )

        except (ConnectionError, OSError) as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            logger.warning(
                "LLM unavailable for %s | duration_ms=%d | degrading to rule-based | error=%s",
                request.message_id, duration_ms, e,
            )
            category, confidence, reason = _rule_based_classify(request.subject, request.from_)
            actions = _build_actions(category, confidence)
            self._active_requests -= 1
            return ClassifyResponse(
                message_id=request.message_id,
                status="success",
                category=category,
                confidence=confidence,
                actions=actions,
                skill_result=None,
            )

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            logger.exception("Error classifying email %s | duration_ms=%d", request.message_id, duration_ms)
            self._active_requests -= 1
            return ClassifyResponse(
                message_id=request.message_id,
                status="error",
                error=f"{type(e).__name__}: {e!s}",
            )

    @property
    def skills_count(self) -> int:
        return len(self._skills)

    @property
    def uptime_seconds(self) -> int:
        return int(time.monotonic() - self._start_time)

    @property
    def active_requests(self) -> int:
        return self._active_requests

    def check_api_status(self) -> str:
        if self._agent is None:
            return "not_initialized"
        try:
            _ = self._agent.name if hasattr(self._agent, 'name') else True
            return "connected"
        except Exception:
            return "disconnected"

    async def chat(self, message: str, thread_id: str | None = None) -> dict:
        if self._agent is None:
            raise RuntimeError("Agent not initialized")
        thread_id = thread_id or str(uuid.uuid4())
        result = await self._agent.ainvoke(
            {"messages": [{"role": "user", "content": message}]},
            config={"configurable": {"thread_id": thread_id}},
        )
        messages = result.get("messages", [])
        return {
            "thread_id": thread_id,
            "messages": [_serialize_message(m) for m in messages],
        }

    async def chat_stream(self, message: str, thread_id: str | None = None):
        if self._agent is None:
            yield {"type": "error", "content": "Agent not initialized"}
            return
        thread_id = thread_id or str(uuid.uuid4())
        yield {"type": "metadata", "thread_id": thread_id}
        try:
            async for event in self._agent.astream_events(
                {"messages": [{"role": "user", "content": message}]},
                config={"configurable": {"thread_id": thread_id}},
                version="v2",
            ):
                kind = event["event"]
                name = event.get("name", "")
                if kind == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk:
                        token = chunk if isinstance(chunk, str) else getattr(chunk, "content", "")
                        if token:
                            yield {"type": "token", "content": token}
                elif kind == "on_tool_start":
                    yield {
                        "type": "tool_start",
                        "name": name,
                        "input": event["data"].get("input"),
                    }
                elif kind == "on_tool_end":
                    output = event["data"].get("output", "")
                    if hasattr(output, "content"):
                        output = output.content
                    yield {
                        "type": "tool_end",
                        "name": name,
                        "output": str(output)[:2000] if output else "",
                    }
        except Exception as e:
            yield {"type": "error", "content": f"{type(e).__name__}: {e!s}"}
