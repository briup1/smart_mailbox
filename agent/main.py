import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agent.agent_service import AgentService
from agent.config import settings
from agent.models import (
    ClassifyRequest,
    ClassifyResponse,
    HealthResponse,
)

logger = logging.getLogger(__name__)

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
    )


@app.post("/api/classify", response_model=ClassifyResponse)
async def classify_email(request: ClassifyRequest):
    return await agent_service.classify_email(request)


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
