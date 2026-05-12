import logging
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class SkillMetadata:
    name: str
    description: str
    skill_dir: Path


def parse_frontmatter(content: str) -> dict[str, str]:
    """从 SKILL.md 内容解析 YAML frontmatter。"""
    if not content.startswith("---"):
        return {}
    end = content.find("---", 3)
    if end == -1:
        return {}
    frontmatter_text = content[3:end].strip()
    result = {}
    for line in frontmatter_text.splitlines():
        line = line.strip()
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        result[key.strip()] = value.strip().strip('"').strip("'")
    return result


def load_skills(skills_dir: str | Path) -> list[SkillMetadata]:
    """扫描 skills/ 目录，解析每个子目录的 SKILL.md frontmatter。"""
    skills_path = Path(skills_dir)
    if not skills_path.is_dir():
        logger.warning("Skills directory not found: %s", skills_path)
        return []

    skills: list[SkillMetadata] = []
    for child in sorted(skills_path.iterdir()):
        if not child.is_dir():
            continue
        skill_md = child / "SKILL.md"
        if not skill_md.is_file():
            logger.warning("SKILL.md not found in %s", child)
            continue
        try:
            content = skill_md.read_text(encoding="utf-8")
            meta = parse_frontmatter(content)
            if "name" not in meta or "description" not in meta:
                logger.warning("Invalid frontmatter in %s", skill_md)
                continue
            skills.append(
                SkillMetadata(
                    name=meta["name"],
                    description=meta["description"],
                    skill_dir=child,
                )
            )
        except Exception:
            logger.exception("Failed to load skill from %s", skill_md)

    return skills
