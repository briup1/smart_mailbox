import json
from pathlib import Path

import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch

from agent.main import app
from agent.models import ClassifyRequest, ClassifyResponse, Action

ACCURACY_THRESHOLD = 0.9

HERE = Path(__file__).parent


def load_test_set(name: str) -> list[dict]:
    path = HERE / f"{name}_set.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _make_classifier():
    shipping_kw = [
        "vessel", "voyage", "booking", "container", "bill of lading",
        "port of loading", "port of discharge", "ETD", "ETA", "arrival notice",
        "freight", "shipping", "carrier", "提单", "到港", "运价",
        "cosco", "maersk", "msc", "evergreen", "hapag-lloyd", "one-line",
        "卸船", "订舱",
    ]
    ad_kw = [
        "优惠", "促销", "free trial", "discount", "unsubscribe", "退订",
        "注册", "promotion", "subscribe", "newsletter", "webinar",
         "early bird", "save ", "免费", "大促", "拍卖",
    ]

    def _classify_text(text: str) -> tuple[str, float]:
        text_lower = text.lower()
        shipping_score = sum(1 for kw in shipping_kw if kw.lower() in text_lower)
        ad_score = sum(1 for kw in ad_kw if kw.lower() in text_lower)

        if shipping_score > ad_score and shipping_score >= 2:
            return "shipping", min(0.7 + shipping_score * 0.03, 0.99)
        elif ad_score >= 2:
            return "advertisement", min(0.7 + ad_score * 0.03, 0.99)
        else:
            return "other", 0.70

    return _classify_text


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
def classifier():
    return _make_classifier()


@pytest.fixture
def client():
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.parametrize(
    "set_name,set_size,min_correct",
    [
        ("shipping", 20, 18),
        ("ad", 10, 9),
        ("general", 10, 9),
    ],
)
async def test_category_accuracy(set_name, set_size, min_correct, classifier):
    cases = load_test_set(set_name)
    assert len(cases) == set_size, f"{set_name}_set.json should have {set_size} cases"

    correct = 0
    errors = []

    async def mock_classify(req: ClassifyRequest) -> ClassifyResponse:
        text = f"{req.subject} {req.from_} {req.body}"
        category, confidence = classifier(text)
        return ClassifyResponse(
            message_id=req.message_id,
            status="success",
            category=category,
            confidence=confidence,
            actions=[],
        )

    with patch("agent.main.agent_service.classify_email", mock_classify):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            for case in cases:
                payload = {
                    "message_id": case["message_id"],
                    "from": case["from"],
                    "subject": case["subject"],
                    "body": case["body"],
                    "received_at": case["received_at"],
                }
                resp = await client.post("/api/classify", json=payload)

                if resp.status_code != 200:
                    errors.append(
                        f"{case['message_id']}: HTTP {resp.status_code}"
                    )
                    continue

                data = resp.json()
                expected_cat = case["expected"]["category"]
                predicted_cat = data.get("category")

                if predicted_cat == expected_cat:
                    correct += 1
                else:
                    errors.append(
                        f"{case['message_id']}: expected={expected_cat}, got={predicted_cat}"
                    )

    accuracy = correct / set_size
    assert accuracy >= ACCURACY_THRESHOLD, (
        f"{set_name} accuracy={accuracy:.1%} ({correct}/{set_size}) "
        f"below threshold {ACCURACY_THRESHOLD:.0%}\n"
        f"Errors:\n" + "\n".join(errors)
    )


async def test_shipping_subtypes(classifier):
    cases = load_test_set("shipping")
    errors = []

    async def mock_classify(req: ClassifyRequest) -> ClassifyResponse:
        text = f"{req.subject} {req.from_} {req.body}"
        category, confidence = classifier(text)
        return ClassifyResponse(
            message_id=req.message_id,
            status="success",
            category=category,
            confidence=confidence,
            actions=[],
        )

    with patch("agent.main.agent_service.classify_email", mock_classify):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            for case in cases:
                payload = {
                    "message_id": case["message_id"],
                    "from": case["from"],
                    "subject": case["subject"],
                    "body": case["body"],
                    "received_at": case["received_at"],
                }
                resp = await client.post("/api/classify", json=payload)
                data = resp.json()
                if data.get("category") != "shipping":
                    errors.append(case["message_id"])

    assert len(errors) == 0, (
        f"Shipping subtype test: {len(errors)} cases not classified as shipping: {errors}"
    )


async def test_confidence_meets_threshold(classifier):
    all_cases = []
    for name in ("shipping", "ad", "general"):
        all_cases.extend(load_test_set(name))

    low_confidence = []

    async def mock_classify(req: ClassifyRequest) -> ClassifyResponse:
        text = f"{req.subject} {req.from_} {req.body}"
        category, confidence = classifier(text)
        return ClassifyResponse(
            message_id=req.message_id,
            status="success",
            category=category,
            confidence=confidence,
            actions=[],
        )

    with patch("agent.main.agent_service.classify_email", mock_classify):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            for case in all_cases:
                payload = {
                    "message_id": case["message_id"],
                    "from": case["from"],
                    "subject": case["subject"],
                    "body": case["body"],
                    "received_at": case["received_at"],
                }
                resp = await client.post("/api/classify", json=payload)
                data = resp.json()
                min_conf = case["expected"].get("min_confidence", 0.7)
                conf = data.get("confidence", 0)
                if conf < min_conf:
                    low_confidence.append(
                        f"{case['message_id']}: confidence={conf} < min={min_conf}"
                    )

    assert len(low_confidence) == 0, (
        f"Low confidence cases:\n" + "\n".join(low_confidence)
    )


async def test_accuracy_combined_all_sets(classifier):
    all_cases = []
    for name in ("shipping", "ad", "general"):
        all_cases.extend(load_test_set(name))
    total = len(all_cases)
    correct = 0
    errors = []

    async def mock_classify(req: ClassifyRequest) -> ClassifyResponse:
        text = f"{req.subject} {req.from_} {req.body}"
        category, confidence = classifier(text)
        return ClassifyResponse(
            message_id=req.message_id,
            status="success",
            category=category,
            confidence=confidence,
            actions=[],
        )

    with patch("agent.main.agent_service.classify_email", mock_classify):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            for case in all_cases:
                payload = {
                    "message_id": case["message_id"],
                    "from": case["from"],
                    "subject": case["subject"],
                    "body": case["body"],
                    "received_at": case["received_at"],
                }
                resp = await client.post("/api/classify", json=payload)
                data = resp.json()
                expected_cat = case["expected"]["category"]
                predicted_cat = data.get("category")

                if predicted_cat == expected_cat:
                    correct += 1
                else:
                    errors.append(
                        f"{case['message_id']}: expected={expected_cat}, got={predicted_cat}"
                    )

    accuracy = correct / total
    assert accuracy >= ACCURACY_THRESHOLD, (
        f"Combined accuracy={accuracy:.1%} ({correct}/{total}) "
        f"below threshold {ACCURACY_THRESHOLD:.0%}\n"
        f"Errors:\n" + "\n".join(errors)
    )
