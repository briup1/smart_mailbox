"""共享测试 fixtures。"""

import pytest
from unittest.mock import MagicMock
from pathlib import Path

from agent.models import ClassifyRequest, ClassifyResponse, SkillResult, Action
from agent.skill_loader import SkillMetadata


TESTS_DIR = Path(__file__).parent
DATA_DIR = TESTS_DIR / "data"
SKILLS_DIR = Path(__file__).parent.parent / "skills"


# ── Request fixtures ──────────────────────────────────────────────────────────

@pytest.fixture
def shipping_request():
    return ClassifyRequest(
        message_id="test-ship-001",
        **{"from": "booking@cosco.com"},
        subject="Booking Confirmation - BK20260511001",
        body=(
            "We are pleased to confirm your booking.\n"
            "Booking No: BK20260511001\n"
            "Vessel: COSCO SHIPPING STAR\n"
            "Voyage: 023E\n"
            "Port of Loading: Shanghai\n"
            "Port of Discharge: Rotterdam\n"
            "ETD: 2026-05-15\n"
            "ETA: 2026-05-28\n"
            "Carrier: COSCO\n"
            "Containers: CSLU1234567 (40HC), CSLU7654321 (20GP)"
        ),
        received_at="2026-05-11T08:00:00Z",
    )


@pytest.fixture
def ad_request():
    return ClassifyRequest(
        message_id="test-ad-001",
        **{"from": "newsletter@alibaba.com"},
        subject="限时优惠！采购季特惠来袭",
        body="亲爱的客户，我们的限时促销活动已经开始！享受高达50%的折扣。退订请点击下方链接。",
        received_at="2026-05-11T07:00:00Z",
    )


@pytest.fixture
def other_request():
    return ClassifyRequest(
        message_id="test-gen-001",
        **{"from": "hr@company.com"},
        subject="明日团建活动通知",
        body="各位同事，明日下午3点我们将在公司楼下集合，进行季度团建活动。请准时出席。",
        received_at="2026-05-11T06:00:00Z",
    )


# ── Response fixtures ─────────────────────────────────────────────────────────

@pytest.fixture
def valid_classify_response():
    """LLM 返回的海运分类 JSON 字符串（原始文本）。"""
    return (
        '{"category": "shipping", "confidence": 0.95, '
        '"matched_skill": "shipping-parser", '
        '"skill_data": {"type": "booking_confirmation", "vessel": "COSCO SHIPPING STAR", '
        '"voyage": "023E", "etd": "2026-05-15", "eta": "2026-05-28", '
        '"pol": "Shanghai", "pod": "Rotterdam", '
        '"containers": ["CSLU1234567", "CSLU7654321"], '
        '"carrier": "COSCO", "booking_no": "BK20260511001"}}'
    )


@pytest.fixture
def valid_ad_response():
    """LLM 返回的广告分类 JSON 字符串。"""
    return '{"category": "advertisement", "confidence": 0.92, "matched_skill": null, "skill_data": null}'


# ── Mock LLM fixtures ─────────────────────────────────────────────────────────

@pytest.fixture
def mock_llm_response(valid_classify_response):
    """mock agent.invoke() 返回的消息结构。"""
    mock_msg = MagicMock()
    mock_msg.content = valid_classify_response
    return {"messages": [mock_msg]}


@pytest.fixture
def mock_ad_llm_response(valid_ad_response):
    mock_msg = MagicMock()
    mock_msg.content = valid_ad_response
    return {"messages": [mock_msg]}


# ── Skill metadata fixtures ───────────────────────────────────────────────────

@pytest.fixture
def sample_skill_metadata():
    return SkillMetadata(
        name="shipping-parser",
        description="解析海运相关邮件，提取船名、航次、ETD/ETA、装卸港、箱号等结构化信息。",
        skill_dir=SKILLS_DIR / "shipping-parser",
    )


@pytest.fixture
def all_skills_metadata(sample_skill_metadata):
    return [
        sample_skill_metadata,
        SkillMetadata(
            name="ad-filter",
            description="识别广告推广邮件，标记为已读并归档。",
            skill_dir=SKILLS_DIR / "ad-filter",
        ),
        SkillMetadata(
            name="general-handler",
            description="处理其他类型邮件，保持收件箱整洁。",
            skill_dir=SKILLS_DIR / "general-handler",
        ),
    ]
