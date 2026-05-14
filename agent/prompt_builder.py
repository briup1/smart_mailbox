from agent.skill_loader import SkillMetadata

CATEGORY_PROMPT = """你是一个邮件分类和提取助手。

## 分类规则

将邮件分为以下类别之一：

1. shipping - 海运相关邮件
   关键词：订舱、提单、集装箱、船期、ETD、ETA、POL、POD、运价、航运、船公司、港口
   典型场景：订舱确认、到货通知、提单确认、运价报价

2. advertisement - 广告推广邮件
   关键词：促销、折扣、限时优惠、免费试用、营销、推广、订阅、退订
   典型场景：营销邮件、产品推广、订阅通知

3. other - 其他邮件
   不属于以上两类的所有邮件

## Skills

以下是可用的 Skill。当邮件匹配某个 Skill 的描述时，使用 read_file 工具加载对应 SKILL.md 获取详细处理指令。

{skill_entries}

注意：如果 category 为 shipping 且匹配到 shipping-parser，必须加载 SKILL.md 按指令提取结构化信息。

## 输出格式

你必须输出纯 JSON，不要包含 markdown 代码块标记或其他文本，格式如下：
{{"category": "shipping|advertisement|other", "confidence": 0.0-1.0, "matched_skill": null 或技能名称, "skill_data": null 或 {{}}}}
"""


def build_skill_entries(skills: list[SkillMetadata]) -> str:
    entries = []
    for skill in skills:
        skill_md_path = skill.skill_dir / "SKILL.md"
        entries.append(
            f"- **{skill.name}**: {skill.description}\n"
            f"  路径: {skill_md_path}"
        )
    return "\n".join(entries)


def build_system_prompt(skills: list[SkillMetadata]) -> str:
    skill_entries = build_skill_entries(skills)
    return CATEGORY_PROMPT.format(skill_entries=skill_entries)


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
