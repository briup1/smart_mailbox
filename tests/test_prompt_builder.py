import pytest
from pathlib import Path
from agent.prompt_builder import build_system_prompt, build_skill_entries, format_email_content
from agent.skill_loader import SkillMetadata

SKILLS_DIR = Path(__file__).parent.parent / "skills"

SAMPLE_SKILL = SkillMetadata(
    name="shipping-parser",
    description="解析海运相关邮件",
    skill_dir=SKILLS_DIR / "shipping-parser",
)

AD_SKILL = SkillMetadata(
    name="ad-filter",
    description="识别广告推广邮件",
    skill_dir=SKILLS_DIR / "ad-filter",
)


class TestBuildSkillEntries:
    def test_empty_skills_returns_empty_string(self):
        assert build_skill_entries([]) == ""

    def test_single_skill_contains_name(self):
        result = build_skill_entries([SAMPLE_SKILL])
        assert "shipping-parser" in result
        assert "解析海运相关邮件" in result

    def test_single_skill_contains_skill_md_path(self):
        assert "SKILL.md" in build_skill_entries([SAMPLE_SKILL])

    def test_multiple_skills_all_present(self):
        result = build_skill_entries([SAMPLE_SKILL, AD_SKILL])
        assert "shipping-parser" in result
        assert "ad-filter" in result

    def test_multiple_skills_separated_by_newline(self):
        assert "\n" in build_skill_entries([SAMPLE_SKILL, AD_SKILL])


class TestBuildSystemPrompt:
    def test_contains_shipping_category(self):
        assert "shipping" in build_system_prompt([SAMPLE_SKILL])

    def test_contains_advertisement_category(self):
        assert "advertisement" in build_system_prompt([SAMPLE_SKILL])

    def test_contains_other_category(self):
        assert "other" in build_system_prompt([SAMPLE_SKILL])

    def test_contains_skill_section(self):
        assert "shipping-parser" in build_system_prompt([SAMPLE_SKILL])

    def test_mentions_read_file_tool(self):
        prompt = build_system_prompt([SAMPLE_SKILL])
        assert "read_file" in prompt

    def test_mentions_extraction_when_shipping(self):
        prompt = build_system_prompt([SAMPLE_SKILL])
        assert "SKILL.md" in prompt

    def test_empty_skills_still_has_base_prompt(self):
        prompt = build_system_prompt([])
        assert "shipping" in prompt
        assert "advertisement" in prompt

    def test_returns_nonempty_string(self):
        prompt = build_system_prompt([SAMPLE_SKILL])
        assert isinstance(prompt, str)
        assert len(prompt) > 100


class TestFormatEmailContent:
    def test_contains_all_fields(self):
        result = format_email_content(
            message_id="msg-001",
            from_="test@example.com",
            subject="Test Subject",
            body="Test body content",
            received_at="2026-05-11T08:00:00Z",
        )
        assert "msg-001" in result
        assert "test@example.com" in result
        assert "Test Subject" in result
        assert "Test body content" in result
        assert "2026-05-11T08:00:00Z" in result

    def test_returns_string(self):
        result = format_email_content(
            message_id="x", from_="a@b.com", subject="s", body="b", received_at="t"
        )
        assert isinstance(result, str)

    def test_chinese_content(self):
        result = format_email_content(
            message_id="cn-001",
            from_="sender@example.com",
            subject="中文主题",
            body="中文正文内容",
            received_at="2026-05-11T08:00:00Z",
        )
        assert "中文主题" in result
        assert "中文正文内容" in result

    def test_special_characters(self):
        result = format_email_content(
            message_id="sp-001",
            from_="test+tag@sub.example.com",
            subject="Subject: with colon",
            body="Body with\nnewlines",
            received_at="2026-05-11T08:00:00Z",
        )
        assert "with colon" in result
        assert "newlines" in result
