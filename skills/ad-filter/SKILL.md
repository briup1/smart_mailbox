---
name: ad-filter
description: 识别广告和推广邮件，标记为广告并建议归档。当邮件内容涉及促销、营销、订阅推广时触发。
---

# ad-filter

## Instructions

当邮件被分类为 advertisement 时，执行以下操作：

1. 确认邮件为广告/推广性质
2. 在 skill_data 中返回识别依据（如：包含促销关键词、退订链接等）
3. 不执行复杂处理逻辑（MVP 框架占位）

## 输出格式

```json
{
  "ad_type": "promotion|newsletter|marketing",
  "indicators": ["关键词列表"]
}
```
