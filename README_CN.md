<div align="center">

# 🧠 NexusMind

**AI 智能体编排平台**

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-AnyOS-yellow.svg)]()
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero_Frameworks-purple.svg)]()

*一个自托管的 AI 平台，融合了精美的 Web UI、强大的 CLI、持久化记忆、多智能体协作和自学习技能系统 —— 全部零框架、零构建步骤。*

[English](README.md) · [中文](README_CN.md) · [快速开始](#-快速开始) · [功能特性](#-核心功能)

<img src="docs/images/banner.png" alt="NexusMind Web 界面 - 欢迎页" width="100%">

---

</div>

## ✨ 为什么选择 NexusMind？

大多数 AI 工具在每次会话中都会重置 —— 它们不记得你是谁、你的项目、你的偏好。**NexusMind** 通过融合领先 AI 智能体平台的最佳理念来改变这一点：

| 特性 | Claude Code | Codex CLI | Hermes | **NexusMind** |
|---------|:-----------:|:---------:|:------:|:-------------:|
| 精美 Web UI | ❌ | ❌ | ✅ | **✅** |
| 强大 CLI/REPL | ✅ | ✅ | ❌ | **✅** |
| 持久化记忆 | 部分 | 部分 | ✅ | **✅** |
| 多智能体系统 | ✅ | ❌ | ❌ | **✅** |
| 自学习技能 | ❌ | ❌ | ✅ | **✅** |
| 零框架依赖 | ❌ | ❌ | ✅ | **✅** |
| 多 LLM 供应商 | ❌ | ✅ | ✅ | **✅** |
| 自托管部署 | ❌ | ✅ | ✅ | **✅** |
| 开源 | ❌ | ✅ | ✅ | **✅** |

## 🏗️ 系统架构

<img src="docs/images/architecture.png" alt="NexusMind 架构" width="100%">

NexusMind 遵循**零框架哲学** —— 整个前端只有 3 个原生 JS 文件 + 1 个 CSS 文件，后端使用 Python 标准库 HTTP 服务器，仅依赖 `pyyaml`。

```
NexusMind/
├── server.py              # 主 HTTP 服务器（Python 标准库）
├── cli/                   # 交互式 CLI/REPL
│   ├── __init__.py        # 带 Tab 补全的 REPL
│   └── __main__.py        # 入口文件
├── api/                   # 后端 API
│   ├── config.py          # 配置管理
│   ├── sessions.py        # 会话持久化
│   ├── memory.py          # 持久化记忆系统
│   ├── skills.py          # 自学习技能引擎
│   ├── agent.py           # AI 智能体（12+ 工具）
│   ├── streaming.py       # SSE 流式引擎
│   ├── routes.py          # 所有 API 路由处理器
│   └── helpers.py         # 安全与工具函数
├── static/                # 前端（零构建！）
│   ├── index.html         # 单页应用
│   ├── style.css          # 暗色/亮色主题 CSS
│   └── app.js             # 原生 JS 应用
├── Dockerfile             # 容器镜像
├── docker-compose.yml     # 一键部署
└── start.sh               # 快速启动脚本
```

## 🚀 快速开始

### 方式一：直接运行（推荐）

```bash
# 克隆仓库
git clone https://github.com/song-chaoyang/NexusMind.git
cd NexusMind

# 安装依赖（只需要 pyyaml！）
pip install pyyaml

# 启动服务器
python server.py
```

在浏览器中打开 **http://localhost:8420**。就这么简单！🎉

### 方式二：快速启动脚本

```bash
chmod +x start.sh
./start.sh
```

### 方式三：Docker 部署

```bash
# 使用 Docker Compose（推荐）
docker compose up -d

# 或直接使用 Docker
docker build -t nexusmind .
docker run -p 8420:8420 -v nexusmind-data:/root/.nexusmind nexusmind
```

### 方式四：仅使用 CLI

```bash
# 交互式 REPL
python -m cli

# 单次提问
python -m cli prompt "解释量子计算"

# 指定模型
python -m cli --model gpt-4 --provider openai

# 恢复上次会话
python -m cli --resume latest
```

## 🎯 核心功能

### 🌐 精美 Web UI

<img src="docs/images/demo.png" alt="NexusMind Web 界面 - 聊天与命令" width="100%">

<img src="docs/images/skills_panel.png" alt="NexusMind Web 界面 - 技能面板" width="100%">

- **三栏布局** — 会话侧边栏、聊天区域、工具面板
- **暗色/亮色主题** — 一键切换
- **实时流式响应** — 基于 SSE 的逐 token 输出
- **Markdown 渲染** — 表格、代码块、引用等
- **斜杠命令** — `/help`、`/memory`、`/skills`、`/tools` 等
- **全面响应式** — 支持桌面、平板和手机
- **会话管理** — 创建、搜索、置顶、归档和删除

### 💻 强大的 CLI/REPL

<img src="docs/images/cli_demo.png" alt="NexusMind CLI - 交互式 REPL" width="100%">

- **交互式 REPL**，支持 Tab 补全和命令历史
- **18+ 斜杠命令**，全面控制
- **会话持久化** — 重启后恢复对话
- **单次模式** — `python -m cli prompt "你的问题"`
- **模型切换** — 随时更改模型

### 🧠 持久化记忆

NexusMind 跨会话记忆一切：

- **用户档案** — 你的偏好和上下文
- **分类记忆** — 按主题组织（通用、项目、偏好...）
- **智能体笔记** — 从对话中自动生成的洞察
- **记忆搜索** — 即时查找任何存储的信息
- **完全控制** — `/remember`、`/forget`、`/memory` 命令

### 🤖 多智能体系统

生成专门的子智能体进行并行任务执行：

```
你: /agent "审查认证模块的安全问题"
🧠 子智能体 abc123 已生成，提示：审查认证模块...

你: /agent "为 API 端点编写单元测试"
🧠 子智能体 def456 已生成，提示：编写单元测试...
```

### 📚 自学习技能

NexusMind 随使用不断学习和改进：

- **内置技能** — 代码审查、Git 工作流、文档编写
- **自定义技能** — 使用 `/learn` 创建自己的技能
- **技能发现** — 搜索和浏览可用技能
- **使用追踪** — 技能基于使用模式改进
- **评分系统** — 评分技能帮助 NexusMind 学习

### 🔧 12+ 内置工具

| 类别 | 工具 |
|------|------|
| 📁 **文件** | `read_file`、`write_file`、`list_files`、`search_files` |
| 💻 **系统** | `run_command` |
| 🌐 **网络** | `web_search` |
| 🧠 **记忆** | `memory_recall`、`memory_remember` |
| 📚 **技能** | `skill_list`、`skill_use` |
| 📋 **任务** | `task_create`、`task_status` |

### 🌍 多 LLM 供应商支持

连接任何 LLM 供应商：

| 供应商 | 模型 | 备注 |
|--------|------|------|
| **OpenAI** | GPT-4、GPT-4 Turbo、GPT-3.5 Turbo | 设置 `OPENAI_API_KEY` |
| **Anthropic** | Claude 3 Opus、Sonnet、Haiku | 设置 `ANTHROPIC_API_KEY` |
| **Ollama** | Llama 3、Mistral、CodeLlama | 本地运行，无需 API 密钥 |
| **自定义** | 任何 OpenAI 兼容 API | 设置自定义 base URL |

## ⌨️ CLI 命令

```
🧠 你 > /help
  📋 可用命令：

    /help          显示可用命令
    /quit          退出 NexusMind
    /clear         清除对话历史
    /model         显示或切换 AI 模型
    /provider      显示或切换 LLM 供应商
    /memory        显示持久化记忆
    /remember      保存到记忆
    /forget        从记忆中删除
    /skills        列出可用技能
    /learn         创建新技能
    /tools         列出可用工具
    /sessions      列出所有会话
    /session       切换到指定会话
    /new           创建新会话
    /export        导出会话为 Markdown
    /config        显示当前配置
    /status        显示系统状态
    /agent         生成子智能体
    /compact       压缩对话历史
    /undo          撤销上一轮对话
```

## ⚙️ 配置

NexusMind 首次运行时会在 `~/.nexusmind/config.yaml` 自动生成配置文件：

```yaml
server:
  host: "127.0.0.1"
  port: 8420

llm:
  default_provider: "openai"
  default_model: "gpt-4"
  temperature: 0.7
  max_tokens: 4096
  providers:
    openai:
      api_key: ""        # 通过环境变量设置: OPENAI_API_KEY
      base_url: "https://api.openai.com/v1"
    anthropic:
      api_key: ""        # 通过环境变量设置: ANTHROPIC_API_KEY
      base_url: "https://api.anthropic.com"
    ollama:
      base_url: "http://localhost:11434"

agents:
  max_concurrent: 3
  timeout: 300
  memory_enabled: true

ui:
  theme: "dark"
  language: "en"
```

### 环境变量

| 变量 | 描述 | 默认值 |
|------|------|--------|
| `OPENAI_API_KEY` | OpenAI API 密钥 | — |
| `ANTHROPIC_API_KEY` | Anthropic API 密钥 | — |
| `NEXUSMIND_HOST` | 服务器绑定地址 | `127.0.0.1` |
| `NEXUSMIND_PORT` | 服务器端口 | `8420` |
| `NEXUSMIND_SECRET` | 认证令牌密钥 | 自动生成 |

## 🔒 安全性

- ✅ **可选密码认证**，使用签名 Cookie
- ✅ **凭据脱敏** — API 密钥在响应中自动隐藏
- ✅ **CSP 安全头** — 所有响应附带安全头
- ✅ **默认本地绑定** — 默认不对外暴露
- ✅ **文件访问沙箱** — 工作区边界内的文件操作
- ✅ **危险命令拦截** — 防止 Shell 注入
- ✅ **无追踪、无遥测** — 你的数据完全属于你

## 🛣️ 路线图

- [ ] **v1.1** — 插件系统与市场
- [ ] **v1.2** — 语音输入/输出支持
- [ ] **v1.3** — 多用户协作会话
- [ ] **v1.4** — MCP（模型上下文协议）集成
- [ ] **v1.5** — LSP 客户端代码智能
- [ ] **v2.0** — 分布式智能体网格网络

## 🤝 参与贡献

欢迎贡献！请随时提交 Pull Request。

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing`)
5. 发起 Pull Request

## 📄 许可证

本项目基于 MIT 许可证开源 —— 详见 [LICENSE](LICENSE) 文件。

## 🙏 致谢

NexusMind 从以下项目中汲取灵感：
- [Hermes WebUI](https://github.com/nesquena/hermes-webui) — 零框架 Web UI 哲学
- [Claw Code](https://github.com/ultraworkers/claw-code) — CLI 智能体架构和工具系统

---

<div align="center">

**由 NexusMind 团队用 ❤️ 构建**

⭐ 如果喜欢这个项目，请给它一个 Star！

</div>
