import json
import logging
import os
import re
import warnings
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from agent.config import settings

# 压制 langgraph 内部 allowed_objects 默认值变更的警告
from langchain_core._api.deprecation import LangChainPendingDeprecationWarning

warnings.filterwarnings("ignore", category=LangChainPendingDeprecationWarning)

from agent.agent_service import AgentService
from agent.models import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ClassifyRequest,
    ClassifyResponse,
    HealthResponse,
)

logger = logging.getLogger(__name__)

# 清除系统代理环境变量，避免 httpx 走本地 SOCKS 代理（clash 未运行时会导致连接失败）
for _key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
    os.environ.pop(_key, None)

agent_service = AgentService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logger.info("Starting Smart Mailbox Agent Service...")
    agent_service.initialize()
    logger.info(
        "Agent service ready on port %d with %d skills",
        settings.port,
        agent_service.skills_count,
    )
    yield
    logger.info("Shutting down Smart Mailbox Agent Service...")


app = FastAPI(
    title="Smart Mailbox Agent Service",
    version="0.1.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def sanitize_json_body(request: Request, call_next):
    """预处理请求体，去除 JSON 字符串值中未转义的控制字符。"""
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        body = await request.body()
        if body:
            text = body.decode("utf-8")
            # 仅清理字符串值内的控制字符（保留 \t \n \r）
            def _clean_string(m: re.Match) -> str:
                s = m.group(0)
                cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
                return cleaned
            text = re.sub(r'"[^"\\]*(?:\\.[^"\\]*)*"', _clean_string, text)
            if text != body.decode("utf-8"):
                request._body = text.encode("utf-8")
    response = await call_next(request)
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="ok",
        version="0.1.0",
        skills_loaded=agent_service.skills_count,
        api_status=agent_service.check_api_status(),
        llm_model=settings.model_name,
        uptime_seconds=agent_service.uptime_seconds,
        queue_depth=0,
    )


@app.post("/api/classify", response_model=ClassifyResponse)
async def classify_email(request: ClassifyRequest):
    return await agent_service.classify_email(request)


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """与 Agent 直接对话，返回包含 tool calls 的完整推理轨迹。"""
    try:
        result = await agent_service.chat(request.message, request.thread_id)
        return ChatResponse(**result)
    except RuntimeError as e:
        return JSONResponse(status_code=503, content={"detail": str(e)})


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """与 Agent 流式对话，SSE 实时推送推理过程。"""

    async def event_generator():
        async for event in agent_service.chat_stream(request.message, request.thread_id):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception")
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {exc!s}"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=settings.port)
