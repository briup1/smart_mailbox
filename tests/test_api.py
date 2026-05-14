import pytest
from unittest.mock import patch, AsyncMock, PropertyMock
from httpx import AsyncClient, ASGITransport

from agent.main import app
from agent.models import ClassifyResponse, Action


@pytest.fixture(autouse=True)
def mock_agent_service():
    with patch("agent.main.agent_service") as mock:
        mock.skills_count = 3
        mock.uptime_seconds = 3600
        mock.check_api_status.return_value = "connected"

        async def mock_classify(request):
            subject = request.subject.lower()
            body = request.body.lower()
            combined = f"{subject} {body}"

            if "booking" in combined or "vessel" in combined:
                return ClassifyResponse(
                    message_id=request.message_id,
                    status="success",
                    category="shipping",
                    confidence=0.95,
                    actions=[
                        Action(type="add_tag", value="海运"),
                        Action(type="move_to_folder", value="海运邮件"),
                    ],
                )
            elif "优惠" in combined or "促销" in combined or "discount" in combined:
                return ClassifyResponse(
                    message_id=request.message_id,
                    status="success",
                    category="advertisement",
                    confidence=0.92,
                    actions=[
                        Action(type="add_tag", value="广告"),
                        Action(type="mark_read", value=True),
                        Action(type="move_to_folder", value="广告邮件"),
                    ],
                )
            else:
                return ClassifyResponse(
                    message_id=request.message_id,
                    status="success",
                    category="other",
                    confidence=0.65,
                    actions=[Action(type="add_tag", value="其他")],
                )

        mock.classify_email = mock_classify
        yield


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestHealthEndpoint:
    async def test_health_check(self, client):
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["version"] == "0.1.0"
        assert data["skills_loaded"] == 3
        assert data["api_status"] == "connected"

    async def test_health_response_fields(self, client):
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert "llm_model" in data
        assert "uptime_seconds" in data
        assert "queue_depth" in data
        assert isinstance(data["llm_model"], str)
        assert isinstance(data["uptime_seconds"], int)
        assert isinstance(data["queue_depth"], int)


class TestClassifyEndpoint:
    async def test_classify_shipping(self, client):
        resp = await client.post(
            "/api/classify",
            json={
                "message_id": "test-ship-001",
                "from": "booking@cosco.com",
                "subject": "Booking Confirmation - BK20260511001",
                "body": (
                    "We are pleased to confirm your booking.\n"
                    "Vessel: COSCO SHIPPING STAR\n"
                    "Voyage: 023E\n"
                ),
                "received_at": "2026-05-11T08:00:00Z",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "shipping"
        assert data["confidence"] >= 0.9
        assert data["message_id"] == "test-ship-001"

    async def test_classify_advertisement(self, client):
        resp = await client.post(
            "/api/classify",
            json={
                "message_id": "test-ad-001",
                "from": "newsletter@alibaba.com",
                "subject": "限时优惠！采购季特惠来袭",
                "body": "亲爱的客户，我们的限时促销活动已经开始！享受高达50%的折扣。",
                "received_at": "2026-05-11T07:00:00Z",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "advertisement"
        assert data["message_id"] == "test-ad-001"

    async def test_classify_other(self, client):
        resp = await client.post(
            "/api/classify",
            json={
                "message_id": "test-other-001",
                "from": "hr@company.com",
                "subject": "明日团建活动通知",
                "body": "各位同事，明日下午3点我们将在公司楼下集合，进行季度团建活动。",
                "received_at": "2026-05-11T06:00:00Z",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "other"
        assert data["message_id"] == "test-other-001"

    async def test_classify_missing_field(self, client):
        resp = await client.post(
            "/api/classify",
            json={
                "from": "test@test.com",
                "subject": "Test",
                "body": "Test body",
                "received_at": "2026-05-11T00:00:00Z",
            },
        )
        assert resp.status_code == 422

    async def test_classify_empty_body(self, client):
        resp = await client.post(
            "/api/classify",
            json={
                "message_id": "test-empty-001",
                "from": "test@test.com",
                "subject": "Test",
                "body": "",
                "received_at": "2026-05-11T00:00:00Z",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"

    async def test_classify_missing_from(self, client):
        resp = await client.post(
            "/api/classify",
            json={
                "message_id": "test-no-from-001",
                "subject": "Test",
                "body": "Test body",
                "received_at": "2026-05-11T00:00:00Z",
            },
        )
        assert resp.status_code == 422
