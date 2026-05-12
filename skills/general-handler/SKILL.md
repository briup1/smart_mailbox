---
name: general-handler
description: 处理不属于海运和广告的其他邮件，提取关键任务或待办事项。当邮件内容不匹配其他 Skill 时作为默认处理。
---

# general-handler

## Instructions

当邮件被分类为 other 时，执行以下操作：

1. 识别邮件的主要内容类型（工作通知、个人邮件、系统通知等）
2. 在 skill_data 中返回简要摘要
3. 不提取待办事项（MVP 框架占位）

## 输出格式

```json
{
  "mail_type": "work_notification|personal|system|other",
  "summary": "邮件内容摘要"
}
```
