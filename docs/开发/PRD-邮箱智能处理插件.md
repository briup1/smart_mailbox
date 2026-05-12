# PRD - 邮箱智能处理插件

> 版本：v1.1
> 日期：2026-05-11
> 状态：设计中

---

## 1. 背景与目标

### 1.1 背景

中小企业运维人员每天收到大量邮件（工单、告警、业务申请），其中包含大量海运相关邮件、广告推广邮件等。邮件没有有效分类，重要邮件常被淹没，手动处理耗时且易出错。

现有痛点：
- 邮件处理超载，重要邮件被淹没
- 手动分类和归档耗费大量时间
- 不同类型邮件需要不同的处理流程，但缺乏自动化手段
- 公司不允许引入外部 SaaS，数据安全是底线

### 1.2 目标

构建一个 Thunderbird 邮箱智能处理插件，通过 Agent 智能体服务实现：

1. **邮件自动分类**：接收邮件后自动识别类别（海运 / 广告推广 / 其他）
2. **Skill 触发处理**：不同类别邮件匹配不同的处理 Skill，执行特定业务逻辑
3. **结果写回 Thunderbird**：分类标签、文件夹移动、结构化信息展示
4. **渐进式能力扩展**：基于 DeepAgents Skill 模式（SKILL.md 渐进式上下文披露），后续可低成本扩展新 Skill

### 1.3 目标用户

| 角色 | 说明 |
|------|------|
| 运维老王 | IT 运维管理员，核心用户，负责配置和维护插件及 Agent 服务 |
| 普通员工 | 间接受益者，海运相关人员收到分类后的邮件更清晰 |

### 1.4 成功指标（MVP）

- 邮件分类准确率 ≥ 90%
- 从收到邮件到完成分类 + Skill 处理的端到端延迟 < 10 秒
- 端到端闭环：Thunderbird 收到邮件 → 分类 → Skill 处理 → 结果写回，全流程跑通

---

## 2. 整体架构

```
┌─────────────────┐     HTTP      ┌──────────────────────────────┐
│   Thunderbird    │──────────────▶│   Agent HTTP Service         │
│   MailExtension  │◀──────────────│   (Python + FastAPI)         │
│   (JS)           │               │                              │
└─────────────────┘               │   DeepAgents + OpenAI API    │
                                  │                              │
                                  │   Skills (Progressive Disc.) │
                                  │   ├─ shipping-parser         │
                                  │   ├─ ad-filter               │
                                  │   └─ general-handler         │
                                  └──────────────────────────────┘
```

### 2.1 组件说明

| 组件 | 技术栈 | 职责 |
|------|--------|------|
| Thunderbird 插件 | JavaScript (MailExtension API) | 监听新邮件、提取内容、调用 Agent 服务、写回分类结果 |
| Agent HTTP 服务 | Python 3.12 / FastAPI / uvicorn | 接收邮件内容、管理 DeepAgents Agent 调用、Skill 渐进加载、返回处理结果 |
| Skills | SKILL.md 目录结构（DeepAgents Skill 规范） | 封装不同邮件类别的处理指令和资源，支持渐进式上下文披露 |
| LLM | DeepAgents + OpenAI API | 邮件分类、Skill 匹配、结构化信息提取（通过 `create_deep_agent` 构建 Agent） |

### 2.2 数据流

```
1. Thunderbird 收到新邮件
       │
       ▼
2. 插件监听 onNewMailReceived 事件，提取邮件内容（发件人、主题、正文、时间）
       │
       ▼
3. 插件 POST 请求到 Agent 服务 /api/classify
       │
       ▼
4. Agent 服务构建 System Prompt（包含所有 Skill 的 Level 1 元数据），通过 DeepAgents `create_deep_agent` 创建 Agent
       │
       ▼
5. 调用 DeepAgents Agent 进行分类 + Skill 匹配（底层调用 OpenAI API）
       │
       ▼
6. 若匹配到 Skill → Agent 通过内置文件系统工具加载 Level 2 指令（SKILL.md body）→ 执行 Skill 逻辑
       │
       ▼
7. Agent 服务返回分类结果 + Skill 处理结果 + 建议动作
       │
       ▼
8. 插件将结果写回 Thunderbird（添加标签、移动文件夹、展示结构化信息）
```

---

## 3. Skill 设计（DeepAgents Skill 模式）

### 3.1 渐进式上下文披露

Skill 采用 DeepAgents Skill 规范（SKILL.md 目录结构），通过三层渐进式加载管理上下文。DeepAgents 的内置文件系统工具（`read_file`、`ls`）天然支持 Skill 的按需加载：

| 层级 | 加载时机 | Token 成本 | 内容 |
|------|---------|-----------|------|
| Level 1: 元数据 | 始终加载（System Prompt） | ~100 tokens/Skill | `name` + `description`（YAML Frontmatter） |
| Level 2: 指令 | Skill 被匹配触发时 | < 5k tokens | SKILL.md 正文（处理流程、输出格式、注意事项） |
| Level 3: 资源/代码 | 按需引用时 | 无上限 | 附属文件（示例、模板、可执行脚本） |

### 3.2 Skill 目录结构

```
skills/
├── shipping-parser/           # 海运邮件解析（MVP 完整实现）
│   ├── SKILL.md               # Skill 入口（Frontmatter + 指令）
│   ├── examples.md            # Level 3: 海运邮件样本示例
│   └── extract.py             # Level 3: 结构化数据提取脚本
├── ad-filter/                 # 广告邮件识别与归档（MVP 框架占位）
│   └── SKILL.md
└── general-handler/           # 其他邮件通用处理（MVP 框架占位）
    └── SKILL.md
```

### 3.3 海运邮件解析 Skill（完整实现）

**SKILL.md Frontmatter**：

```yaml
---
name: shipping-parser
description: 解析海运相关邮件，提取船名、航次、ETD/ETA、装卸港、箱号等结构化信息。当邮件内容涉及海运、航运、订舱、提单、集装箱、港口时触发。
---
```

**处理能力**：

- 识别海运邮件子类型：订舱确认 (booking_confirmation)、到货通知 (arrival_notice)、提单 (bill_of_lading)、运价报价 (rate_quote)
- 提取结构化字段：

| 字段 | 说明 | 格式 |
|------|------|------|
| type | 邮件子类型 | booking_confirmation / arrival_notice / bill_of_lading / rate_quote |
| vessel | 船名 | 自由文本 |
| voyage | 航次 | 自由文本 |
| etd | 预计开航日 | YYYY-MM-DD |
| eta | 预计到港日 | YYYY-MM-DD |
| pol | 装货港 | 自由文本 |
| pod | 卸货港 | 自由文本 |
| containers | 箱号列表 | 4字母+7数字 |
| carrier | 船公司 | 自由文本 |
| booking_no | 订舱号 | 自由文本 |

### 3.4 广告邮件 Skill（框架占位）

```yaml
---
name: ad-filter
description: 识别广告和推广邮件，标记为广告并建议归档。当邮件内容涉及促销、营销、订阅推广时触发。
---
```

MVP 阶段仅实现分类识别，不执行复杂处理逻辑。

### 3.5 其他邮件 Skill（框架占位）

```yaml
---
name: general-handler
description: 处理不属于海运和广告的其他人物邮件，提取关键任务或待办事项。当邮件内容不匹配其他 Skill 时作为默认处理。
---
```

MVP 阶段仅做基本分类，不提取待办。

---

## 4. API 设计

### 4.1 Agent 服务 API

**服务地址**：`http://localhost:8900`

#### POST /api/classify

接收邮件内容，执行分类和 Skill 处理。

**请求体**：

```json
{
  "message_id": "msg-uuid-string",
  "from": "sender@shipping-company.com",
  "subject": "RE: Booking Confirmation - COSCO SHIPPING",
  "body": "Dear Sir/Madam, ...",
  "received_at": "2026-05-11T10:30:00Z"
}
```

**请求字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| message_id | string | 是 | 邮件唯一标识，用于关联请求和响应 |
| from | string | 是 | 发件人地址 |
| subject | string | 是 | 邮件主题 |
| body | string | 是 | 邮件正文（纯文本） |
| received_at | string | 是 | 收件时间（ISO 8601） |

**响应体（成功）**：

```json
{
  "message_id": "msg-uuid-string",
  "status": "success",
  "category": "shipping",
  "confidence": 0.95,
  "skill_result": {
    "skill": "shipping-parser",
    "data": {
      "type": "booking_confirmation",
      "vessel": "COSCO SHIPPING STAR",
      "voyage": "023E",
      "etd": "2026-05-15",
      "eta": "2026-05-28",
      "pol": "Shanghai",
      "pod": "Rotterdam",
      "containers": ["CSLU1234567", "CSLU7654321"],
      "carrier": "COSCO",
      "booking_no": "BK20260511001"
    }
  },
  "actions": [
    {"type": "add_tag", "value": "海运"},
    {"type": "move_to_folder", "value": "海运邮件"}
  ]
}
```

**响应体（分类为广告）**：

```json
{
  "message_id": "msg-uuid-string",
  "status": "success",
  "category": "advertisement",
  "confidence": 0.88,
  "skill_result": null,
  "actions": [
    {"type": "add_tag", "value": "广告"},
    {"type": "mark_read", "value": true}
  ]
}
```

**响应体（分类为其他）**：

```json
{
  "message_id": "msg-uuid-string",
  "status": "success",
  "category": "other",
  "confidence": 0.72,
  "skill_result": null,
  "actions": [
    {"type": "add_tag", "value": "其他"}
  ]
}
```

**响应体（处理失败）**：

```json
{
  "message_id": "msg-uuid-string",
  "status": "error",
  "error": "Failed to classify email: API timeout",
  "category": null,
  "confidence": 0,
  "skill_result": null,
  "actions": []
}
```

#### GET /api/health

健康检查。

**响应体**：

```json
{
  "status": "ok",
  "version": "0.1.0",
  "skills_loaded": 3,
  "claude_api": "connected"
}
```

### 4.2 邮件类别枚举

| 类别 | 值 | 说明 |
|------|----|------|
| 海运邮件 | `shipping` | 涉及航运、订舱、提单、集装箱等 |
| 广告/推广邮件 | `advertisement` | 促销、营销、订阅推广 |
| 其他人物邮件 | `other` | 不属于以上两类的个人或工作邮件 |

### 4.3 动作类型枚举

| 动作 | 值 | 说明 |
|------|----|------|
| 添加标签 | `add_tag` | 在 Thunderbird 中为邮件添加标签 |
| 移动到文件夹 | `move_to_folder` | 将邮件移动到指定文件夹 |
| 标记已读 | `mark_read` | 标记邮件为已读 |

---

## 5. Thunderbird 插件设计

### 5.1 环境要求

- Thunderbird 版本：115+（当前目标 140.x，无需额外兼容处理）
- 插件类型：MailExtension (WebExtension API)

### 5.2 核心功能

| 功能 | API | 说明 |
|------|-----|------|
| 监听新邮件 | `browser.messages.onNewMailReceived` | 邮件到达时触发回调 |
| 读取邮件内容 | `browser.messages.getFull(id)` | 获取邮件头和正文 |
| 添加标签 | `browser.messages.update(id, { tags })` | 设置分类标签 |
| 移动到文件夹 | `browser.messages.move([id], folderId)` | 移动邮件到指定文件夹 |
| 标记已读 | `browser.messages.update(id, { read: true })` | 标记邮件已读 |
| 管理标签 | `browser.messages.tags` | 创建/管理自定义标签 |

### 5.3 插件配置

```json
{
  "agent_url": "http://localhost:8900",
  "auto_move": true,
  "folders": {
    "shipping": "海运邮件",
    "advertisement": "广告邮件",
    "other": null
  }
}
```

### 5.4 插件 UI

- **Popup 面板**：显示 Agent 服务连接状态、最近处理的邮件列表及分类结果
- **通知**：处理完成后在 Thunderbird 通知栏显示简要信息

---

## 6. 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 插件框架 | Thunderbird MailExtension (WebExtension API) | 官方推荐的插件开发方式，兼容 115+ |
| Agent 服务框架 | Python 3.12 / FastAPI / uvicorn | 轻量、async 原生支持、开发效率高 |
| 包管理 | uv | Rust 实现，极速依赖解析和虚拟环境管理 |
| Agent 框架 | DeepAgents（`deepagents` Python 包） | LangChain 生态的 Agent 框架，原生支持 SKILL.md 渐进式上下文披露、内置工具（文件读写、子任务），模型无关 |
| LLM | OpenAI API（通过 DeepAgents 接入） | 用户已有 OpenAI API 访问权限，DeepAgents 通过 `init_chat_model` 支持多种模型 |
| 通信协议 | HTTP / JSON | 简单可靠，localhost 通信 |
| Skill 规范 | DeepAgents Skill（SKILL.md 目录结构） | 渐进式上下文管理，可扩展、可组合 |

---

## 7. Agent 服务实现策略

### 7.1 DeepAgents Agent 创建

使用 DeepAgents 的 `create_deep_agent` 构建 Agent，传入 system_prompt 和 skills 目录：

```python
from deepagents import create_deep_agent

agent = create_deep_agent(
    model="openai:gpt-5.4",
    system_prompt=CLASSIFICATION_PROMPT,
    skills=["/path/to/skills/"],
)

# 调用 Agent 处理邮件
result = agent.invoke({
    "messages": [{"role": "user", "content": email_content}]
})
```

DeepAgents 内置工具（`read_file`、`ls`、`write_todos` 等）支持 Agent 自主加载 Skill 的 Level 2/3 内容，无需手动管理上下文加载。

### 7.2 分类 System Prompt

使用 System Prompt 定义三个邮件类别，包含分类规则和 few-shot 示例：

```
你是一个邮件分类助手。请根据邮件的发件人、主题和正文，将邮件分为以下类别之一：

1. shipping - 海运相关邮件
   关键词：订舱、提单、集装箱、船期、ETD、ETA、POL、POD、运价、航运、船公司、港口
   典型场景：订舱确认、到货通知、提单确认、运价报价

2. advertisement - 广告推广邮件
   关键词：促销、折扣、限时优惠、免费试用、营销、推广、订阅、退订
   典型场景：营销邮件、产品推广、订阅通知

3. other - 其他人物邮件
   不属于以上两类的所有邮件

请返回 JSON 格式：
{"category": "shipping|advertisement|other", "confidence": 0.0-1.0, "matched_skill": "skill-name|null"}
```

### 7.3 Skill 执行

当分类匹配到 Skill 后，DeepAgents Agent 通过内置的 `read_file` 工具自动加载对应 SKILL.md 的 Level 2 指令，然后执行具体业务逻辑。整个过程由 Agent 自主完成，无需外部编排。

---

## 8. 项目目录结构

```
smart_mailbox/
├── agent/                              # Agent HTTP 服务
│   ├── __init__.py
│   ├── main.py                         # FastAPI 应用入口
│   ├── config.py                       # 配置管理（API Key、端口、超时等）
│   ├── models.py                       # 数据模型（Pydantic）
│   ├── agent_service.py                # DeepAgents Agent 核心逻辑（create_deep_agent）
│   ├── skill_loader.py                 # Skill 渐进式加载器
│   └── prompt_builder.py               # System Prompt 构建（分类 + Skill 指令）
│
├── skills/                             # DeepAgents Skills 目录
│   ├── shipping-parser/
│   │   ├── SKILL.md                    # 海运邮件解析 Skill
│   │   ├── examples.md                 # 海运邮件示例样本
│   │   └── extract.py                  # 结构化数据提取脚本
│   ├── ad-filter/
│   │   └── SKILL.md                    # 广告邮件识别 Skill
│   └── general-handler/
│       └── SKILL.md                    # 其他邮件通用处理 Skill
│
├── thunderbird-plugin/                 # Thunderbird MailExtension 插件
│   ├── manifest.json                   # 插件清单
│   ├── background.js                   # 后台脚本：邮件监听与 Agent 通信
│   ├── options.html                    # 配置页面
│   ├── options.js                      # 配置页面逻辑
│   ├── popup/
│   │   ├── popup.html                  # 弹出面板 UI
│   │   └── popup.js                    # 弹出面板逻辑
│   └── icons/                          # 插件图标
│
├── docs/                               # 文档
│   └── 开发/
│       ├── 需求001-邮箱项目插件.md      # 原始需求
│       └── PRD-邮箱智能处理插件.md      # 本文档
│
├── pyproject.toml                      # Python 项目配置（uv 管理）
├── .python-version                     # Python 版本锁定（3.12）
├── .env.example                        # 环境变量示例
└── README.md                           # 项目说明
```

---

## 9. MVP 范围与交付物

### 9.1 MVP 包含（In Scope）

| 功能 | 完成度 | 说明 |
|------|--------|------|
| Thunderbird 插件框架 | 完整 | manifest.json、邮件监听、Agent 通信 |
| 邮件监听与内容提取 | 完整 | 监听新邮件、提取发件人/主题/正文 |
| Agent HTTP 服务 | 完整 | FastAPI 服务、健康检查、分类接口 |
| LLM 邮件分类 | 完整 | 三类分类（海运/广告/其他）+ 置信度 |
| Skill 渐进加载框架 | 完整 | Level 1/2/3 加载机制 |
| 海运邮件解析 Skill | 完整 | 提取船名、航次、ETD/ETA、港口、箱号等 |
| 广告邮件 Skill | 框架占位 | 仅分类识别，无复杂处理 |
| 其他邮件 Skill | 框架占位 | 仅分类识别，无复杂处理 |
| 分类结果写回 Thunderbird | 完整 | 添加标签、移动文件夹、标记已读 |
| 插件 Popup 面板 | 基础 | 显示连接状态和最近处理结果 |

### 9.2 MVP 不包含（Out of Scope）

- 多邮件账户支持（MVP 只支持默认账户）
- 邮件处理历史持久化存储
- 用户自定义分类规则
- Skill 热加载 / 动态安装
- 分布式部署（仅 localhost）
- 性能监控和告警
- 国际化（MVP 仅中文界面）

---

## 10. 约束与风险

### 10.1 约束

| 约束 | 说明 |
|------|------|
| 部署方式 | 纯本地部署，Agent 服务运行在 localhost |
| 数据安全 | 邮件内容发送到 OpenAI API 进行处理，需用户知晓并同意 |
| 网络依赖 | 调用 OpenAI API 需要网络连接，离线时分类功能不可用 |
| API 费用 | 每封邮件消耗 OpenAI API Token，需控制成本 |
| Thunderbird 版本 | 要求 Thunderbird 115+ |

### 10.2 风险与应对

| 风险 | 影响 | 应对措施 |
|------|------|---------|
| 分类准确率不达标 | 误分类导致邮件放错位置 | 设置置信度阈值（< 0.7 不执行移动，仅打标签） |
| OpenAI API 延迟或不可用 | 邮件无法及时处理 | 设置超时（10s），失败时跳过处理，保留原邮件位置 |
| 海运邮件格式多样 | 提取字段不完整 | few-shot 示例覆盖常见格式，缺失字段标记为 null |
| API 费用超预期 | 成本不可控 | 监控调用量，设置日调用上限 |

---

## 11. 后续迭代方向

1. **海运邮件 Skill 增强**：对接业务系统（ERP/CRM），自动生成工单
2. **新增 Skill**：告警邮件处理、权限申请邮件、入职信息邮件等
3. **用户自定义 Skill**：通过 UI 界面创建和管理 Skill
4. **本地 LLM 支持**：DeepAgents 通过 `init_chat_model` 支持 Ollama，可无缝切换为纯本地推理
5. **多邮件账户支持**：支持多个邮箱账户的独立分类规则
6. **处理历史与统计**：邮件处理量、分类分布、响应时效等数据可视化
