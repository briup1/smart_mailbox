import json
from pathlib import Path

import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch

from agent.main import app
from agent.models import ClassifyResponse, Action

TESTS_DIR = Path(__file__).parent
DATA_DIR = TESTS_DIR / "data"


def _load_samples(name: str) -> list[dict]:
    with open(DATA_DIR / name) as f:
        return json.load(f)


shipping_samples = _load_samples("shipping-samples.json")
ad_samples = _load_samples("ad-samples.json")
general_samples = _load_samples("general-samples.json")


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def _sample_to_json(sample: dict) -> dict:
    return {
        "message_id": sample["id"],
        "from": sample["from"],
        "subject": sample["subject"],
        "body": sample["body"],
        "received_at": sample.get("received_at", "2026-05-11T00:00:00Z"),
    }


@pytest.mark.asyncio
class TestEndToEndShipping:

    @pytest.fixture(autouse=True)
    def mock_for_shipping(self):
        with patch("agent.main.agent_service") as mock:
            async def _classify(req):
                return ClassifyResponse(
                    message_id=req.message_id,
                    status="success",
                    category="shipping",
                    confidence=0.95,
                    actions=[
                        Action(type="add_tag", value="海运"),
                        Action(type="move_to_folder", value="海运邮件"),
                    ],
                )
            mock.classify_email = _classify
            mock.skills_count = 3
            mock.uptime_seconds = 3600
            mock.check_api_status.return_value = "connected"
            yield

    async def test_e2e_shipping_booking_confirmation(self, client):
        sample = shipping_samples[0]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "shipping"
        assert data["confidence"] >= 0.7
        assert data["message_id"] == sample["id"]

        actions = data["actions"]
        assert len(actions) >= 2
        action_types = [a["type"] for a in actions]
        assert "add_tag" in action_types
        assert "move_to_folder" in action_types
        tag_action = next(a for a in actions if a["type"] == "add_tag")
        assert tag_action["value"] == "海运"
        move_action = next(a for a in actions if a["type"] == "move_to_folder")
        assert move_action["value"] == "海运邮件"

    async def test_e2e_shipping_arrival_notice(self, client):
        sample = shipping_samples[1]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "shipping"
        assert data["confidence"] >= 0.7
        actions = data["actions"]
        action_types = [a["type"] for a in actions]
        assert "move_to_folder" in action_types

    async def test_e2e_shipping_bill_of_lading(self, client):
        sample = shipping_samples[2]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "shipping"
        assert data["confidence"] >= 0.7
        actions = data["actions"]
        assert any(a["type"] == "move_to_folder" for a in actions)

    async def test_e2e_shipping_rate_quote(self, client):
        sample = shipping_samples[3]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "shipping"
        assert data["confidence"] >= 0.7
        assert any(a["type"] == "move_to_folder" for a in data["actions"])


@pytest.mark.asyncio
class TestEndToEndShippingLowConfidence:

    @pytest.fixture(autouse=True)
    def mock_for_low_confidence(self):
        with patch("agent.main.agent_service") as mock:
            async def _classify(req):
                return ClassifyResponse(
                    message_id=req.message_id,
                    status="success",
                    category="shipping",
                    confidence=0.55,
                    actions=[
                        Action(type="add_tag", value="海运"),
                    ],
                )
            mock.classify_email = _classify
            mock.skills_count = 3
            mock.uptime_seconds = 3600
            mock.check_api_status.return_value = "connected"
            yield

    async def test_e2e_shipping_low_confidence(self, client):
        sample = shipping_samples[0]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "shipping"
        assert data["confidence"] < 0.7
        action_types = [a["type"] for a in data["actions"]]
        assert "add_tag" in action_types
        assert "move_to_folder" not in action_types


@pytest.mark.asyncio
class TestEndToEndAdvertisement:

    @pytest.fixture(autouse=True)
    def mock_for_ad(self):
        with patch("agent.main.agent_service") as mock:
            async def _classify(req):
                return ClassifyResponse(
                    message_id=req.message_id,
                    status="success",
                    category="advertisement",
                    confidence=0.92,
                    actions=[
                        Action(type="add_tag", value="广告"),
                        Action(type="mark_read", value=True),
                        Action(type="move_to_folder", value="广告邮件"),
                    ],
                )
            mock.classify_email = _classify
            mock.skills_count = 3
            mock.uptime_seconds = 3600
            mock.check_api_status.return_value = "connected"
            yield

    async def test_e2e_advertisement(self, client):
        sample = ad_samples[0]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "advertisement"
        assert data["confidence"] >= 0.7
        actions = data["actions"]
        action_types = [a["type"] for a in actions]
        assert "add_tag" in action_types
        assert "mark_read" in action_types
        assert "move_to_folder" in action_types
        tag_action = next(a for a in actions if a["type"] == "add_tag")
        assert tag_action["value"] == "广告"


@pytest.mark.asyncio
class TestEndToEndAdvertisementLowConfidence:

    @pytest.fixture(autouse=True)
    def mock_for_ad_low(self):
        with patch("agent.main.agent_service") as mock:
            async def _classify(req):
                return ClassifyResponse(
                    message_id=req.message_id,
                    status="success",
                    category="advertisement",
                    confidence=0.60,
                    actions=[
                        Action(type="add_tag", value="广告"),
                        Action(type="mark_read", value=True),
                    ],
                )
            mock.classify_email = _classify
            mock.skills_count = 3
            mock.uptime_seconds = 3600
            mock.check_api_status.return_value = "connected"
            yield

    async def test_e2e_advertisement_low_confidence(self, client):
        sample = ad_samples[0]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "advertisement"
        assert data["confidence"] < 0.7
        action_types = [a["type"] for a in data["actions"]]
        assert "add_tag" in action_types
        assert "mark_read" in action_types
        assert "move_to_folder" not in action_types


@pytest.mark.asyncio
class TestEndToEndOther:

    @pytest.fixture(autouse=True)
    def mock_for_other(self):
        with patch("agent.main.agent_service") as mock:
            async def _classify(req):
                return ClassifyResponse(
                    message_id=req.message_id,
                    status="success",
                    category="other",
                    confidence=0.65,
                    actions=[Action(type="add_tag", value="其他")],
                )
            mock.classify_email = _classify
            mock.skills_count = 3
            mock.uptime_seconds = 3600
            mock.check_api_status.return_value = "connected"
            yield

    async def test_e2e_other(self, client):
        sample = general_samples[0]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["category"] == "other"
        assert data["confidence"] < 0.7
        actions = data["actions"]
        assert len(actions) == 1
        assert actions[0]["type"] == "add_tag"
        assert actions[0]["value"] == "其他"


@pytest.mark.asyncio
class TestEndToEndPipelineFull:

    @pytest.fixture(autouse=True)
    def mock_full_pipeline(self):
        with patch("agent.main.agent_service") as mock:
            async def _classify(req):
                return ClassifyResponse(
                    message_id=req.message_id,
                    status="success",
                    category="shipping",
                    confidence=0.97,
                    skill_result={
                        "skill": "shipping-parser",
                        "data": {
                            "type": "booking_confirmation",
                            "vessel": "COSCO SHIPPING STAR",
                            "voyage": "023E",
                            "booking_no": "BK20260511001",
                            "containers": ["CSLU1234567", "CSLU7654321"],
                        },
                    },
                    actions=[
                        Action(type="add_tag", value="海运"),
                        Action(type="move_to_folder", value="海运邮件"),
                    ],
                )

            mock.classify_email = _classify
            mock.skills_count = 3
            mock.uptime_seconds = 3600
            mock.check_api_status.return_value = "connected"
            yield

    async def test_e2e_pipeline_full(self, client):
        sample = shipping_samples[0]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()

        assert data["status"] == "success"
        assert data["message_id"] == sample["id"]
        assert data["category"] == "shipping"
        assert data["confidence"] == 0.97

        assert "skill_result" in data
        sr = data["skill_result"]
        assert sr["skill"] == "shipping-parser"
        assert sr["data"]["type"] == "booking_confirmation"
        assert sr["data"]["vessel"] == "COSCO SHIPPING STAR"
        assert sr["data"]["booking_no"] == "BK20260511001"
        assert len(sr["data"]["containers"]) == 2

        actions = data["actions"]
        assert len(actions) == 2
        assert actions[0]["type"] == "add_tag"
        assert actions[0]["value"] == "海运"
        assert actions[1]["type"] == "move_to_folder"
        assert actions[1]["value"] == "海运邮件"


@pytest.mark.asyncio
class TestEndToEndInvalidJson:

    @pytest.fixture(autouse=True)
    def mock_invalid_json(self):
        with patch("agent.main.agent_service") as mock:
            async def _classify(req):
                return ClassifyResponse(
                    message_id=req.message_id,
                    status="error",
                    error="parse_error: Unable to extract JSON from LLM response",
                )
            mock.classify_email = _classify
            mock.skills_count = 3
            mock.uptime_seconds = 3600
            mock.check_api_status.return_value = "connected"
            yield

    async def test_e2e_invalid_json_response(self, client):
        sample = shipping_samples[0]
        resp = await client.post("/api/classify", json=_sample_to_json(sample))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "error"
        assert data["error"] is not None
        assert "parse_error" in data["error"]
        assert data["category"] is None
        assert data["actions"] == []
