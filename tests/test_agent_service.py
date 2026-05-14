import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from agent.agent_service import AgentService, _build_actions, _rule_based_classify
from agent.config import settings
from agent.models import ClassifyOutput, ClassifyRequest
from pydantic import BaseModel
from agent.prompt_builder import build_system_prompt
from agent.skill_loader import load_skills

SHIPPING_OUTPUT = ClassifyOutput(
    category="shipping",
    confidence=0.95,
    matched_skill="shipping-parser",
    skill_data={"vessel": "COSCO STAR", "booking_no": "BK001"},
)
AD_OUTPUT = ClassifyOutput(
    category="advertisement",
    confidence=0.88,
    matched_skill=None,
    skill_data=None,
)
OTHER_OUTPUT = ClassifyOutput(
    category="other",
    confidence=0.72,
    matched_skill=None,
    skill_data=None,
)


def _make_msg(content) -> MagicMock:
    msg = MagicMock()
    if isinstance(content, BaseModel):
        msg.content = content.model_dump_json()
    else:
        msg.content = content
    return msg


def _make_service(mock_agent) -> AgentService:
    skills = load_skills(settings.skills_dir)
    service = AgentService()
    service._skills = skills
    service._system_prompt = build_system_prompt(skills)
    service._agent = mock_agent
    return service


SAMPLE_REQUEST = ClassifyRequest(
    message_id="test-001",
    from_="booking@cosco.com",
    subject="Booking Confirmation - COSCO STAR 023E",
    body="Dear Customer, vessel COSCO STAR voyage 023E...",
    received_at="2026-05-13T10:00:00Z",
)


class TestBuildActions:
    def test_shipping_high_confidence(self):
        actions = _build_actions("shipping", 0.95)
        assert len(actions) == 2
        assert actions[0].type == "add_tag"
        assert actions[0].value == "海运"
        assert actions[1].type == "move_to_folder"
        assert actions[1].value == "海运邮件"

    def test_shipping_low_confidence(self):
        actions = _build_actions("shipping", 0.5)
        assert len(actions) == 1
        assert actions[0].type == "add_tag"
        assert actions[0].value == "海运"

    def test_advertisement_high_confidence(self):
        actions = _build_actions("advertisement", 0.95)
        assert len(actions) == 3
        assert actions[0].type == "add_tag"
        assert actions[0].value == "广告"
        assert actions[1].type == "mark_read"
        assert actions[1].value is True
        assert actions[2].type == "move_to_folder"
        assert actions[2].value == "广告邮件"

    def test_advertisement_low_confidence(self):
        actions = _build_actions("advertisement", 0.5)
        assert len(actions) == 2
        assert actions[0].type == "add_tag"
        assert actions[0].value == "广告"
        assert actions[1].type == "mark_read"
        assert actions[1].value is True

    def test_other(self):
        actions = _build_actions("other", 0.95)
        assert len(actions) == 1
        assert actions[0].type == "add_tag"
        assert actions[0].value == "其他"

    def test_none_category(self):
        actions = _build_actions(None, 0.0)
        assert actions == []


class TestAgentService:
    @pytest.mark.asyncio
    async def test_shipping_with_skill_data(self):
        agent = AsyncMock()
        agent.ainvoke.return_value = {"messages": [_make_msg(SHIPPING_OUTPUT)]}
        service = _make_service(agent)

        resp = await service.classify_email(SAMPLE_REQUEST)

        assert resp.status == "success"
        assert resp.category == "shipping"
        assert resp.confidence == 0.95
        assert resp.skill_result is not None
        assert resp.skill_result.skill == "shipping-parser"
        assert resp.skill_result.data["vessel"] == "COSCO STAR"
        assert resp.skill_result.data["booking_no"] == "BK001"

    @pytest.mark.asyncio
    async def test_shipping_no_skill_data(self):
        output = ClassifyOutput(
            category="shipping", confidence=0.9,
            matched_skill=None, skill_data=None,
        )
        agent = AsyncMock()
        agent.ainvoke.return_value = {"messages": [_make_msg(output)]}
        service = _make_service(agent)

        resp = await service.classify_email(SAMPLE_REQUEST)

        assert resp.status == "success"
        assert resp.category == "shipping"
        assert resp.skill_result is None

    @pytest.mark.asyncio
    async def test_advertisement(self):
        agent = AsyncMock()
        agent.ainvoke.return_value = {"messages": [_make_msg(AD_OUTPUT)]}
        service = _make_service(agent)

        resp = await service.classify_email(SAMPLE_REQUEST)

        assert resp.status == "success"
        assert resp.category == "advertisement"
        assert resp.skill_result is None
        assert any(a.type == "mark_read" for a in resp.actions)

    @pytest.mark.asyncio
    async def test_other(self):
        agent = AsyncMock()
        agent.ainvoke.return_value = {"messages": [_make_msg(OTHER_OUTPUT)]}
        service = _make_service(agent)

        resp = await service.classify_email(SAMPLE_REQUEST)

        assert resp.status == "success"
        assert resp.category == "other"
        assert resp.skill_result is None
        assert len(resp.actions) == 1
        assert resp.actions[0].type == "add_tag"

    @pytest.mark.asyncio
    async def test_not_initialized(self):
        service = AgentService()
        resp = await service.classify_email(SAMPLE_REQUEST)
        assert resp.status == "error"
        assert "not initialized" in resp.error

    @pytest.mark.asyncio
    async def test_timeout_degrades_to_rule_based(self):
        agent = AsyncMock()
        agent.ainvoke.side_effect = asyncio.TimeoutError()
        service = _make_service(agent)

        resp = await service.classify_email(SAMPLE_REQUEST)

        assert resp.status == "success"  # degraded
        assert resp.category is not None  # rule-based fallback kicked in
        assert resp.skill_result is None

    @pytest.mark.asyncio
    async def test_connection_error_degrades(self):
        agent = AsyncMock()
        agent.ainvoke.side_effect = ConnectionError("connection refused")
        service = _make_service(agent)

        resp = await service.classify_email(SAMPLE_REQUEST)

        assert resp.status == "success"  # degraded
        assert resp.category is not None
        assert resp.skill_result is None

    @pytest.mark.asyncio
    async def test_general_error_returns_error(self):
        agent = AsyncMock()
        agent.ainvoke.side_effect = ValueError("unexpected data")
        service = _make_service(agent)

        resp = await service.classify_email(SAMPLE_REQUEST)

        assert resp.status == "error"
        assert "ValueError" in resp.error

    @pytest.mark.asyncio
    async def test_empty_messages_returns_error(self):
        agent = AsyncMock()
        agent.ainvoke.return_value = {"messages": []}
        service = _make_service(agent)

        resp = await service.classify_email(SAMPLE_REQUEST)

        assert resp.status == "error"
        assert "no messages" in resp.error.lower()

    @pytest.mark.asyncio
    async def test_passes_email_content_to_agent(self):
        agent = AsyncMock()
        agent.ainvoke.return_value = {"messages": [_make_msg(SHIPPING_OUTPUT)]}
        service = _make_service(agent)

        await service.classify_email(SAMPLE_REQUEST)

        # Verify agent received the email content
        args, kwargs = agent.ainvoke.call_args
        call_arg = args[0] if args else kwargs.get("args", {})
        messages = call_arg.get("messages", []) if isinstance(call_arg, dict) else []
        content = messages[0]["content"] if messages else ""
        assert "booking@cosco.com" in content
        assert "COSCO STAR" in content
        assert "test-001" in content


class TestRuleBasedClassify:
    def test_shipping_keyword(self):
        cat, conf, _ = _rule_based_classify("Booking Confirmation - COSCO", "a@b.com")
        assert cat == "shipping"

    def test_ad_keyword(self):
        cat, conf, _ = _rule_based_classify("Limited Time Offer - 50% Off", "ads@spam.com")
        assert cat == "advertisement"

    def test_other_no_keyword(self):
        cat, conf, _ = _rule_based_classify("Team lunch tomorrow", "hr@company.com")
        assert cat == "other"

    def test_confidence_is_zero(self):
        _, conf, _ = _rule_based_classify("Booking", "test@test.com")
        assert conf == 0.0

    def test_chinese_shipping_keyword(self):
        cat, _, _ = _rule_based_classify("订舱确认", "test@test.com")
        assert cat == "shipping"

    def test_chinese_ad_keyword(self):
        cat, _, _ = _rule_based_classify("限时优惠促销", "test@test.com")
        assert cat == "advertisement"

    def test_empty_subject_and_from(self):
        cat, _, _ = _rule_based_classify("", "")
        assert cat == "other"
