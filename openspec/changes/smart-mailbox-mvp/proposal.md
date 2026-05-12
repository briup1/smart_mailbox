# Proposal: smart-mailbox-mvp

## 概述

构建 Thunderbird 邮箱智能处理插件的 MVP 版本，实现邮件自动分类（海运/广告/其他）+ Skill 触发处理 + 结果写回 Thunderbird 的完整闭环。

## 动机

运维人员每天收到大量邮件，海运邮件、广告推广混杂在一起，重要邮件被淹没。公司不允许引入外部 SaaS，需要一个本地部署的自动化解决方案。

## 范围

### 包含

| 功能 | 说明 |
|------|------|
| Agent HTTP 服务 | Python/FastAPI，接收邮件内容，调用 DeepAgents Agent 分类处理 |
| DeepAgents Agent 集成 | `create_deep_agent` + SKILL.md 渐进式上下文披露 |
| 邮件分类 | 三类：shipping / advertisement / other，含置信度 |
| shipping-parser Skill | 完整实现：提取船名、航次、ETD/ETA、装卸港、箱号等结构化信息 |
| ad-filter Skill | 框架占位：仅分类识别，标记为广告+标记已读 |
| general-handler Skill | 框架占位：仅分类识别，添加标签 |
| Thunderbird 插件 | MailExtension：监听新邮件、调用 Agent 服务、写回分类结果 |
| 插件 Popup 面板 | 基础 UI：显示连接状态和最近处理结果 |
| 项目基础设施 | pyproject.toml、.env.example、README.md |

### 不包含

- 多邮件账户支持
- 邮件处理历史持久化
- 用户自定义分类规则
- Skill 热加载/动态安装
- 分布式部署
- 性能监控和告警

## 成功标准

1. **端到端闭环**：Thunderbird 收到邮件 → 分类 → Skill 处理 → 结果写回，全流程跑通
2. **分类准确率** ≥ 90%（海运/广告/其他三分类）
3. **端到端延迟** < 10 秒（从收到邮件到完成分类+处理）
4. **安全降级**：置信度 < 0.7 时仅打标签不移动；API 超时/失败时跳过处理保留原位置

## 参考

- 需求来源：`docs/开发/PRD-邮箱智能处理插件.md` v1.1
