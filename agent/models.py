"""数据模型定义。

Pydantic 模型用于 API 请求/响应序列化和校验。
"""

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ClassifyOutput(BaseModel):
    """Agent 结构化输出，通过 response_format 约束 LLM 输出 schema。"""

    category: Literal["shipping", "advertisement", "other"]
    confidence: float = Field(ge=0.0, le=1.0)
    matched_skill: Optional[str] = None
    skill_data: Optional[dict] = None


class ClassifyRequest(BaseModel):
    """邮件分类请求。"""

    message_id: str = Field(..., description="邮件唯一标识")
    from_: str = Field(..., alias="from", description="发件人地址")
    subject: str = Field(..., description="邮件主题")
    body: str = Field(..., description="邮件正文（纯文本）")
    received_at: str = Field(..., description="收件时间（ISO 8601）")

    model_config = {"populate_by_name": True}


class SkillResult(BaseModel):
    """Skill 处理结果。"""

    skill: str = Field(..., description="匹配的 Skill 名称")
    data: Optional[dict] = Field(None, description="Skill 提取的结构化数据")


class Action(BaseModel):
    """要执行的动作。"""

    type: Literal["add_tag", "move_to_folder", "mark_read"] = Field(
        ..., description="动作类型"
    )
    value: str | bool = Field(..., description="动作值")


class ClassifyResponse(BaseModel):
    """邮件分类响应。"""

    message_id: str
    status: Literal["success", "error"]
    category: Optional[Literal["shipping", "advertisement", "other"]] = None
    confidence: float = 0.0
    skill_result: Optional[SkillResult] = None
    actions: list[Action] = Field(default_factory=list)
    error: Optional[str] = None


class ChatMessage(BaseModel):
    """Agent 对话消息。"""

    role: str
    content: str | None = None
    tool_calls: list[dict] | None = None
    tool_call_id: str | None = None
    name: str | None = None


class ChatRequest(BaseModel):
    """Agent 对话请求。"""

    message: str
    thread_id: str | None = None


class ChatResponse(BaseModel):
    """Agent 对话响应。"""

    thread_id: str
    messages: list[ChatMessage]


class HealthResponse(BaseModel):
    """健康检查响应。"""

    status: str = "ok"
    version: str = "0.1.0"
    skills_loaded: int = 0
    api_status: str = "unknown"
    llm_model: str = ""
    uptime_seconds: int = 0
    queue_depth: int = 0
