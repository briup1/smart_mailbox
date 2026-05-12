# AGENTS.md — smart_mailbox

## 项目状态

**纯文档阶段**，无应用代码。唯一的需求来源是 `docs/开发/PRD-邮箱智能处理插件.md`。

## 系统概述

Thunderbird 邮箱智能处理插件，通过本地 Agent 服务自动分类和处理邮件（海运/广告/其他）。

## 架构（两组件，HTTP 通信）

```
Thunderbird MailExtension (JS)  ←→  Agent HTTP Service (Python/FastAPI)
  localhost:8900                       DeepAgents + OpenAI API
```

- **Thunderbird 插件**：监听新邮件 → 提取内容 → POST 到 Agent 服务 → 写回分类结果
- **Agent 服务**：接收邮件 → DeepAgents Agent 分类+Skill处理 → 返回动作列表

## 目标目录结构（PRD 定义）

```
agent/                    # Python Agent 服务（FastAPI）
skills/                   # DeepAgents Skills（SKILL.md 渐进式上下文）
  shipping-parser/        # 海运邮件解析（MVP 完整实现）
  ad-filter/              # 广告识别（MVP 框架占位）
  general-handler/        # 其他邮件（MVP 框架占位）
thunderbird-plugin/       # Thunderbird MailExtension (JS)
docs/开发/                # PRD 和需求文档
```

## 技术栈

| 组件 | 技术 |
|------|------|
| Agent 服务 | Python 3.12, FastAPI, uvicorn, uv |
| Agent 框架 | `deepagents`（LangChain 生态，`create_deep_agent`） |
| LLM | OpenAI API（通过 DeepAgents 接入，格式 `openai:gpt-5.4`） |
| 插件 | Thunderbird MailExtension API（目标 115+ / 140.x） |
| Skill 规范 | SKILL.md 三层渐进式上下文披露 |

## 关键技术细节

### DeepAgents
- `create_deep_agent(model="openai:gpt-5.4", system_prompt=..., skills=[...])` 创建 Agent
- 内置工具：`read_file`, `ls`, `write_todos`, `write_file`, `edit_file`, `glob`, `grep`
- Skill 格式：YAML frontmatter（`name` + `description`）+ Markdown 指令体
- 渐进式加载：Level 1 元数据（始终加载）→ Level 2 指令（触发时）→ Level 3 资源（按需）
- 模型格式：`provider:model`（如 `openai:gpt-5.4`, `anthropic:claude-sonnet-4-6`, `ollama:...`）

### Thunderbird MailExtension API
- `browser.messages.onNewMailReceived` — 监听新邮件（回调参数：folder, messageList）
- `browser.messages.getFull(id)` — 获取完整邮件内容
- `browser.messages.update(id, { tags, read })` — 标签和已读状态
- `browser.messages.move([id], folderId)` — 移动到文件夹
- 目标 Thunderbird 115+，无需额外兼容处理

### Agent 服务 API
- `POST /api/classify` — 邮件分类+处理（请求体含 message_id, from, subject, body, received_at）
- `GET /api/health` — 健康检查
- 响应包含 `actions` 数组：`add_tag`, `move_to_folder`, `mark_read`

## MVP 约束

- 仅 localhost 部署，不支持分布式
- 仅支持默认邮件账户
- 无邮件处理历史持久化
- 无用户自定义分类规则
- 中文界面
- 置信度 < 0.7 时不执行移动，仅打标签
- API 超时 120 秒，失败时跳过处理
- 分类准确率目标 ≥ 90%

## 开发环境

- 包管理用 `uv`（Rust 实现），不用 pip/poetry
- 虚拟环境已创建：`.venv/`（Python 3.12）
- **执行 Python 脚本前必须激活虚拟环境**：
  ```bash
  source .venv/bin/activate
  ```
- 添加新依赖：`uv add <package>`（自动更新 pyproject.toml + .venv）
- 同步依赖：`uv sync`
- 运行单条命令可用：`uv run <command>`（自动在 .venv 中执行）
- 项目无 git 仓库（尚未初始化）
- `.claude/skills/gstack/` 是工具链配置，不是项目代码
