import pytest
from pathlib import Path
from agent.skill_loader import parse_frontmatter, load_skills, SkillMetadata

SKILLS_DIR = Path(__file__).parent.parent / "skills"


class TestParseFrontmatter:
    def test_valid_frontmatter(self):
        content = "---\nname: test-skill\ndescription: A test skill\n---\n\nBody here"
        result = parse_frontmatter(content)
        assert result["name"] == "test-skill"
        assert result["description"] == "A test skill"

    def test_missing_frontmatter_delimiter(self):
        result = parse_frontmatter("No frontmatter here\nJust body text")
        assert result == {}

    def test_unclosed_frontmatter(self):
        result = parse_frontmatter("---\nname: test\n")
        assert result == {}

    def test_frontmatter_with_quotes(self):
        content = "---\nname: \"quoted-skill\"\ndescription: 'single quoted'\n---\n"
        result = parse_frontmatter(content)
        assert result["name"] == "quoted-skill"
        assert result["description"] == "single quoted"

    def test_frontmatter_with_colon_in_value(self):
        content = "---\nname: skill\ndescription: A skill: with colon\n---\n"
        result = parse_frontmatter(content)
        assert result["name"] == "skill"
        assert "A skill" in result["description"]

    def test_empty_content(self):
        assert parse_frontmatter("") == {}


class TestLoadSkills:
    def test_load_from_real_skills_dir(self):
        skills = load_skills(SKILLS_DIR)
        assert len(skills) >= 1
        assert "shipping-parser" in [s.name for s in skills]

    def test_all_skills_have_required_fields(self):
        for skill in load_skills(SKILLS_DIR):
            assert skill.name
            assert skill.description
            assert skill.skill_dir.is_dir()

    def test_nonexistent_dir_returns_empty(self):
        assert load_skills("/nonexistent/path/xyz") == []

    def test_returns_skill_metadata_instances(self):
        for skill in load_skills(SKILLS_DIR):
            assert isinstance(skill, SkillMetadata)

    def test_load_skills_with_temp_dir(self, tmp_path):
        skill_dir = tmp_path / "my-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text(
            "---\nname: my-skill\ndescription: A test skill\n---\n\nBody",
            encoding="utf-8",
        )
        skills = load_skills(tmp_path)
        assert len(skills) == 1
        assert skills[0].name == "my-skill"
        assert skills[0].description == "A test skill"

    def test_skips_dir_without_skill_md(self, tmp_path):
        (tmp_path / "no-skill").mkdir()
        assert load_skills(tmp_path) == []

    def test_skips_invalid_frontmatter(self, tmp_path):
        skill_dir = tmp_path / "bad-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text("---\nonly_key: value\n---\n", encoding="utf-8")
        assert load_skills(tmp_path) == []

    def test_ignores_files_in_root(self, tmp_path):
        (tmp_path / "README.md").write_text("# readme", encoding="utf-8")
        assert load_skills(tmp_path) == []
