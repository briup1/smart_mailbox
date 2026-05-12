# Design: smart-mailbox-mvp

## 架构

```
┌─────────────────┐     HTTP/JSON     ┌──────────────────────────────┐
│   Thunderbird    │◄────────────────▶│   Agent HTTP Service         │
│   MailExtension  │  localhost:8900   │   (Python 3.12 / FastAPI)    │
│   (JS)           │                   │                              │
└─────────────────┘                   │   DeepAgents Agent           │
                                      │   model: openai:gpt-5.4      │
                                      │                              │
                                      │   Skills/                    │
                                      │   ├─ shipping-parser/        │
                                      │   ├─ ad-filter/              │
                                      │   └─ general-handler/        │
                                      └──────────────────────────────┘
```

## 组件设计

### 1. Agent HTTP 服务（agent/）

**技术栈**：Python 3.12 / FastAPI / uvicorn / uv

**入口**：`agent/main.py`

**API 端点**：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/classify` | POST | 接收邮件内容，执行分类+Skill处理，返回动作列表 |
| `/api/health` | GET | 健康检查 |

**模块职责**：

| 模块 | 职责 |
|------|------|
| `main.py` | FastAPI 应用定义、路由注册、生命周期管理 |
| `config.py` | 环境变量读取（OPENAI_API_KEY、端口、超时等），Pydantic Settings |
| `models.py` | 请求/响应 Pydantic 模型（ClassifyRequest, ClassifyResponse, SkillResult, Action） |
| `agent_service.py` | DeepAgents Agent 创建与调用封装 |
| `prompt_builder.py` | System Prompt 构建（分类规则+Skill Level 1 元数据注入） |
| `skill_loader.py` | Skills 目录扫描，读取 SKILL.md frontmatter 元数据 |

**Agent 调用流程**：

```python
# agent_service.py 核心逻辑
from deepagents import create_deep_agent

agent = create_deep_agent(
    model="openai:gpt-5.4",
    system_prompt=build_system_prompt(skills_metadata),
    skills=["skills/"],
)

result = agent.invoke({
    "messages": [{"role": "user", "content": format_email_content(request)}]
})
```

**关键设计决策**：

- Agent 实例在应用启动时创建（`lifespan` 事件），避免每封邮件重新初始化
- System Prompt 在启动时构建，包含所有 Skill 的 Level 1 元数据
- DeepAgents Agent 自主通过 `read_file` 加载 Level 2/3，无需手动编排
- 单次 Agent 调用完成分类 + Skill 处理（单次调用模式）

### 2. Skills（skills/）

**目录结构**：

```
skills/
├── shipping-parser/
│   ├── SKILL.md               # Frontmatter + 完整处理指令
│   ├── examples.md            # 海运邮件示例（Level 3 资源）
│   └── extract.py             # 结构化数据提取脚本（Level 3 资源）
├── ad-filter/
│   └── SKILL.md               # Frontmatter + 基础指令
└── general-handler/
    └── SKILL.md               # Frontmatter + 基础指令
```

**SKILL.md 格式**（DeepAgents 规范）：

```yaml
---
name: shipping-parser
description: 解析海运相关邮件，提取结构化信息。涉及海运、航运、订舱、提单、集装箱、港口时触发。
---
# 处理指令正文...
```

**shipping-parser 提取字段**：

type, vessel, voyage, etd, eta, pol, pod, containers, carrier, booking_no

### 3. Thunderbird 插件（thunderbird-plugin/）

**技术栈**：JavaScript (MailExtension WebExtension API)

**manifest.json 关键配置**：

```json
{
  "manifest_version": 3,
  "applications": {
    "gecko": {
      "id": "smart-mailbox@example.com",
      "strict_min_version": "115.0"
    }
  },
  "permissions": ["messagesRead", "accountsRead", "storage"],
  "background": {"scripts": ["background.js"]}
}
```

**background.js 核心流程**：

```
onNewMailReceived → getFull(message.id) → POST /api/classify → 执行 actions
```

**动作执行**：

| Action | 实现 |
|--------|------|
| `add_tag` | `browser.messages.update(id, { tags: [...existing, value] })` |
| `move_to_folder` | `browser.messages.move([id], findFolderId(value))` |
| `mark_read` | `browser.messages.update(id, { read: true })` |

**配置管理**：使用 `browser.storage.local` 存储 agent_url、auto_move、folders 配置。

**Popup 面板**：
- 显示 Agent 服务连接状态（调用 /api/health）
- 显示最近 10 封处理结果（存储在 browser.storage.local）

## 数据模型

### 请求（ClassifyRequest）

```python
class ClassifyRequest(BaseModel):
    message_id: str
    from_: str = Field(alias="from")
    subject: str
    body: str
    received_at: str  # ISO 8601
```

### 响应（ClassifyResponse）

```python
class ClassifyResponse(BaseModel):
    message_id: str
    status: Literal["success", "error"]
    category: Optional[Literal["shipping", "advertisement", "other"]]
    confidence: float
    skill_result: Optional[SkillResult]
    actions: list[Action]
    error: Optional[str]
```

### 动作（Action）

```python
class Action(BaseModel):
    type: Literal["add_tag", "move_to_folder", "mark_read"]
    value: str | bool
```

## 错误处理策略

| 场景 | 行为 |
|------|------|
| OpenAI API 超时（>10s） | 返回 `status: "error"`，actions 为空，插件保留原位置 |
| 分类置信度 < 0.7 | actions 仅含 `add_tag`，不含 `move_to_folder` |
| Agent 服务未启动 | 插件 catch 错误，跳过处理，不干扰正常邮件收发 |
| Skill 加载失败 | Agent 自行处理（DeepAgents 内部容错），返回基础分类结果 |

## 项目基础设施

- **包管理**：uv（pyproject.toml 定义依赖）
- **Python 版本**：3.12（.python-version）
- **环境变量**：.env.example（OPENAI_API_KEY 必填，PORT 默认 8900）
- **启动命令**：`uv run uvicorn agent.main:app --port 8900`
