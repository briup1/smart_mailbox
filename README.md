# Smart Mailbox

Thunderbird 邮箱智能处理插件，通过本地 Agent 服务自动分类和处理邮件（海运/广告/其他）。

## 架构

```
Thunderbird MailExtension (JS)  ←→  Agent HTTP Service (Python/FastAPI)
  localhost:8900                       DeepAgents + OpenAI API
```

## 快速开始

### 1. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入 OpenAI API Key
```

### 2. 安装依赖

```bash
uv sync
```

### 3. 启动 Agent 服务

```bash
uv run uvicorn agent.main:app --port 8900
```

验证服务是否正常：

```bash
curl http://localhost:8900/api/health
```

应返回：`{"status":"ok","version":"0.1.0","skills_loaded":3,"api_status":"ready"}`

### 4. 安装 Thunderbird 插件

1. 打开 Thunderbird
2. 菜单 → 附加组件和主题 → 齿轮图标 → 调试附加组件
3. 点击"加载临时附加组件"
4. 选择 `thunderbird-plugin/manifest.json`

## API

### POST /api/classify

```bash
curl -X POST http://localhost:8900/api/classify \
  -H "Content-Type: application/json" \
  -d '{
    "message_id": "test-001",
    "from": "booking@cosco.com",
    "subject": "Booking Confirmation - COSCO SHIPPING",
    "body": "Booking No: BK20260511001\nVessel: COSCO SHIPPING STAR\nVoyage: 023E",
    "received_at": "2026-05-11T10:30:00Z"
  }'
```

### GET /api/health

```bash
curl http://localhost:8900/api/health
```

## 项目结构

```
agent/                    # Python Agent 服务（FastAPI）
  main.py                 # FastAPI 应用入口
  config.py               # 配置管理
  models.py               # Pydantic 数据模型
  agent_service.py        # DeepAgents Agent 核心
  skill_loader.py         # Skill 加载器
  prompt_builder.py       # System Prompt 构建
skills/                   # DeepAgents Skills
  shipping-parser/        # 海运邮件解析（完整实现）
  ad-filter/              # 广告识别（框架占位）
  general-handler/        # 其他邮件（框架占位）
thunderbird-plugin/       # Thunderbird MailExtension
  manifest.json
  background.js
  options.html / options.js
  popup/ popup.html / popup.js
  icons/
docs/                     # PRD 和需求文档
```

## 配置说明

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| OPENAI_API_KEY | （必填） | OpenAI API Key |
| PORT | 8900 | Agent 服务端口 |
| TIMEOUT | 10 | API 超时（秒） |
| MODEL_NAME | openai:gpt-4o-mini | LLM 模型（DeepAgents 格式） |
| CONFIDENCE_THRESHOLD | 0.7 | 置信度阈值（低于此值不移动邮件） |

## 技术栈

| 组件 | 技术 |
|------|------|
| Agent 服务 | Python 3.12, FastAPI, uvicorn |
| Agent 框架 | deepagents（LangChain 生态） |
| LLM | OpenAI API（通过 DeepAgents 接入） |
| 插件 | Thunderbird MailExtension API |
| 包管理 | uv |