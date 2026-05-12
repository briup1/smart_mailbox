from agent.skill_loader import SkillMetadata

CATEGORY_PROMPT = """你是一个邮件分类助手。请根据邮件的发件人、主题和正文，将邮件分为以下类别之一：

1. shipping - 海运相关邮件
   关键词：订舱、提单、集装箱、船期、ETD、ETA、POL、POD、运价、航运、船公司、港口
   典型场景：订舱确认、到货通知、提单确认、运价报价

2. advertisement - 广告推广邮件
   关键词：促销、折扣、限时优惠、免费试用、营销、推广、订阅、退订
   典型场景：营销邮件、产品推广、订阅通知

3. other - 其他邮件
   不属于以上两类的所有邮件

"""

SKILL_SECTION_TEMPLATE = """
## 可用 Skills

以下是可用的 Skill 列表。当邮件匹配某个 Skill 的描述时，请通过 read_file 工具加载对应 SKILL.md 获取详细处理指令。

{skill_entries}
"""

OUTPUT_FORMAT = """
## 输出格式

请严格按照以下 JSON 格式返回结果（不要包含 markdown 代码块标记）：

{
  "category": "shipping|advertisement|other",
  "confidence": 0.0-1.0,
  "matched_skill": "skill-name 或 null",
  "skill_data": null 或 { ... 提取的结构化数据 ... }
}

当 category 为 shipping 且 matched_skill 为 "shipping-parser" 时，必须加载 SKILL.md 获取提取指令，并在 skill_data 中返回提取结果。
当 category 为 advertisement 时，skill_data 可为 null。
当 category 为 other 时，skill_data 可为 null。
"""


def build_skill_entries(skills: list[SkillMetadata]) -> str:
    entries = []
    for skill in skills:
        skill_md_path = skill.skill_dir / "SKILL.md"
        entries.append(
            f"- **{skill.name}**: {skill.description}\n"
            f"  指令文件路径: {skill_md_path}"
        )
    return "\n".join(entries)


def build_system_prompt(skills: list[SkillMetadata]) -> str:
    skill_entries = build_skill_entries(skills)
    skill_section = SKILL_SECTION_TEMPLATE.format(skill_entries=skill_entries)

    return CATEGORY_PROMPT + skill_section + OUTPUT_FORMAT


def format_email_content(
    message_id: str,
    from_: str,
    subject: str,
    body: str,
    received_at: str,
) -> str:
    return f"""请分类以下邮件：

发件人: {from_}
主题: {subject}
收件时间: {received_at}
邮件ID: {message_id}

正文内容:
{body}
"""
