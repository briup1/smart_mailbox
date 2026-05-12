# Tasks: smart-mailbox-mvp

## Phase 1: 项目基础设施

### Task 1.1: 初始化 Python 项目

- [x] 创建 `pyproject.toml`（uv 格式），声明依赖：fastapi, uvicorn, deepagents, python-dotenv, pydantic-settings
- [x] 创建 `.python-version`（3.12）
- [ ] 创建 `.env.example`（OPENAI_API_KEY, PORT=8900, TIMEOUT=10）
- [ ] 创建 `.gitignore`（__pycache__, .env, .venv, node_modules）
- [x] 运行 `uv sync` 验证依赖安装
- [ ] 创建 `agent/__init__.py`

> **环境说明**：uv 虚拟环境已创建（`.venv/`）。后续执行 Python 脚本前需先激活环境：
> ```bash
> source .venv/bin/activate
> ```

**验证**：`source .venv/bin/activate && python -c "import fastapi; import deepagents; print('ok')"` 成功

### Task 1.2: 初始化 Git 仓库

- [ ] `git init`
- [ ] 首次 commit：现有文档 + 基础设施文件

---

## Phase 2: Agent 服务核心

### Task 2.1: 配置管理（agent/config.py）

- [ ] 使用 pydantic-settings 定义 Settings 类
- [ ] 读取环境变量：OPENAI_API_KEY, PORT, TIMEOUT, MODEL_NAME
- [ ] 提供 .env 文件支持

**验证**：`source .venv/bin/activate && python -c "from agent.config import settings; print(settings)"` 成功

### Task 2.2: 数据模型（agent/models.py）

- [ ] ClassifyRequest（message_id, from, subject, body, received_at）
- [ ] ClassifyResponse（message_id, status, category, confidence, skill_result, actions, error）
- [ ] SkillResult（skill, data）
- [ ] Action（type, value）
- [ ] HealthResponse（status, version, skills_loaded, api_status）

**验证**：Pydantic 模型序列化/反序列化测试通过

### Task 2.3: Skill 加载器（agent/skill_loader.py）

- [ ] 扫描 `skills/` 目录下所有子目录
- [ ] 解析每个 SKILL.md 的 YAML frontmatter（name + description）
- [ ] 返回 SkillMetadata 列表
- [ ] 处理 SKILL.md 不存在或格式错误的容错

**验证**：传入 skills/ 目录路径，返回 3 个 Skill 的元数据

### Task 2.4: System Prompt 构建（agent/prompt_builder.py）

- [ ] 定义分类 System Prompt（三类规则 + few-shot 示例）
- [ ] 将 Skill Level 1 元数据注入 System Prompt
- [ ] 指示 Agent 返回 JSON 格式（category, confidence, matched_skill）
- [ ] 指示 Agent 在匹配到 Skill 时通过 read_file 加载 Level 2 指令

**验证**：prompt 包含所有 3 个 Skill 的 description，结构完整

### Task 2.5: Agent 服务核心（agent/agent_service.py）

- [ ] 封装 `create_deep_agent` 调用
- [ ] 实现 `classify_email(request: ClassifyRequest) -> ClassifyResponse`
- [ ] 解析 Agent 输出为 ClassifyResponse
- [ ] 实现置信度阈值逻辑（< 0.7 不生成 move_to_folder action）
- [ ] 超时处理（10s）

**验证**：构造模拟邮件请求，Agent 返回正确的分类结果

### Task 2.6: FastAPI 应用（agent/main.py）

- [ ] FastAPI app 定义，lifespan 管理资源初始化/清理
- [ ] POST /api/classify 路由
- [ ] GET /api/health 路由
- [ ] 异常处理中间件
- [ ] CORS 配置（localhost）

**验证**：`source .venv/bin/activate && uvicorn agent.main:app --port 8900` 启动成功，health 检查返回 ok

---

## Phase 3: Skills 实现

### Task 3.1: shipping-parser Skill

- [ ] 创建 `skills/shipping-parser/SKILL.md`
  - YAML frontmatter（name + description）
  - 完整处理指令：子类型识别、字段提取规则、输出 JSON 格式
  - 引用 examples.md 和 extract.py
- [ ] 创建 `skills/shipping-parser/examples.md`
  - 4 种海运邮件子类型的示例（订舱确认、到货通知、提单、运价报价）
- [ ] 创建 `skills/shipping-parser/extract.py`
  - 辅助验证函数（箱号格式校验等）

**验证**：发送海运邮件到 /api/classify，返回包含 skill_result.data 的完整响应

### Task 3.2: ad-filter Skill

- [ ] 创建 `skills/ad-filter/SKILL.md`
  - YAML frontmatter
  - 基础分类指令（MVP 框架占位）

**验证**：广告邮件返回 category: "advertisement"，actions 含 add_tag + mark_read

### Task 3.3: general-handler Skill

- [ ] 创建 `skills/general-handler/SKILL.md`
  - YAML frontmatter
  - 基础分类指令（默认处理）

**验证**：非海运非广告邮件返回 category: "other"，actions 含 add_tag

---

## Phase 4: Thunderbird 插件

### Task 4.1: 插件清单（manifest.json）

- [ ] manifest_version: 3
- [ ] permissions: messagesRead, accountsRead, storage
- [ ] background script 声明
- [ ] popup 页面声明
- [ ] options 页面声明
- [ ] gecko id 和 strict_min_version: 115.0

**验证**：Thunderbird 加载插件不报错

### Task 4.2: 后台脚本（background.js）

- [ ] `browser.messages.onNewMailReceived.addListener` 注册监听
- [ ] 从 messageList 提取 message.id
- [ ] `browser.messages.getFull(id)` 获取完整邮件内容（subject, from, body）
- [ ] POST 到 Agent 服务 /api/classify
- [ ] 解析响应中的 actions 数组
- [ ] 执行 add_tag：`browser.messages.update(id, { tags: [...existing, tag] })`
- [ ] 执行 move_to_folder：查找目标文件夹 → `browser.messages.move([id], folderId)`
- [ ] 执行 mark_read：`browser.messages.update(id, { read: true })`
- [ ] 错误处理：catch 所有异常，console.error 记录，不影响正常邮件收发
- [ ] 处理结果存入 browser.storage.local（供 Popup 显示）

**验证**：收到邮件后自动分类、打标签、移动（需 Agent 服务运行）

### Task 4.3: 配置页面（options.html + options.js）

- [ ] Agent 服务地址配置（默认 http://localhost:8900）
- [ ] 自动移动开关
- [ ] 文件夹映射配置
- [ ] 保存到 browser.storage.local

**验证**：配置保存后 background.js 读取正确

### Task 4.4: Popup 面板（popup/popup.html + popup.js）

- [ ] 显示 Agent 服务连接状态（调用 /api/health）
- [ ] 显示最近处理结果列表（从 browser.storage.local 读取）
- [ ] 基础 CSS 样式

**验证**：打开 Popup 能显示连接状态和处理历史

### Task 4.5: 插件图标

- [ ] 创建 icons/ 目录
- [ ] 提供 48x48 和 96x96 PNG 图标

---

## Phase 5: 集成验证

### Task 5.1: 端到端测试

- [ ] 启动 Agent 服务
- [ ] 加载 Thunderbird 插件
- [ ] 发送测试邮件（海运/广告/其他各一封）
- [ ] 验证分类结果、标签、文件夹移动

**验证**：三封测试邮件全部正确分类，动作正确执行

### Task 5.2: 文档

- [ ] README.md：项目说明、安装步骤、配置说明、启动命令
- [ ] 更新 AGENTS.md 为实现后的状态
