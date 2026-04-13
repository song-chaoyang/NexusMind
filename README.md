<div align="center">

# 🧠 NexusMind

**AI Agent Orchestration Platform**

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-AnyOS-yellow.svg)]()
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero_Frameworks-purple.svg)]()

*A self-hosted AI platform combining a beautiful Web UI, powerful CLI, persistent memory, multi-agent collaboration, and self-learning skills — all with zero frameworks and zero build steps.*

[English](README.md) · [中文](README_CN.md) · [Getting Started](#-quick-start) · [Documentation](#-features)

<img src="docs/images/banner.png" alt="NexusMind Web UI - Welcome Screen" width="100%">

---

</div>

## ✨ Why NexusMind?

Most AI tools reset between sessions — they don't remember you, your projects, or your preferences. **NexusMind** changes that by combining the best ideas from leading AI agent platforms:

| Feature | Claude Code | Codex CLI | Hermes | **NexusMind** |
|---------|:-----------:|:---------:|:------:|:-------------:|
| Beautiful Web UI | ❌ | ❌ | ✅ | **✅** |
| Powerful CLI/REPL | ✅ | ✅ | ❌ | **✅** |
| Persistent Memory | Partial | Partial | ✅ | **✅** |
| Multi-Agent System | ✅ | ❌ | ❌ | **✅** |
| Self-Learning Skills | ❌ | ❌ | ✅ | **✅** |
| Zero Frameworks | ❌ | ❌ | ✅ | **✅** |
| Multi-Provider LLM | ❌ | ✅ | ✅ | **✅** |
| Self-Hosted | ❌ | ✅ | ✅ | **✅** |
| Open Source | ❌ | ✅ | ✅ | **✅** |

## 🏗️ Architecture

<img src="docs/images/architecture.png" alt="NexusMind Architecture" width="100%">

NexusMind follows a **zero-framework philosophy** — the entire frontend is 3 vanilla JS files + 1 CSS file, and the backend uses Python's standard library HTTP server with only `pyyaml` as a dependency.

```
NexusMind/
├── server.py              # Main HTTP server (Python stdlib)
├── cli/                   # Interactive CLI/REPL
│   ├── __init__.py        # REPL with tab completion
│   └── __main__.py        # Entry point
├── api/                   # Backend API
│   ├── config.py          # Configuration management
│   ├── sessions.py        # Session persistence
│   ├── memory.py          # Persistent memory system
│   ├── skills.py          # Self-learning skill engine
│   ├── agent.py           # AI agent with 12+ tools
│   ├── streaming.py       # SSE streaming engine
│   ├── routes.py          # All API route handlers
│   └── helpers.py         # Security & utilities
├── static/                # Frontend (Zero-build!)
│   ├── index.html         # Single-page application
│   ├── style.css          # Dark/light theme CSS
│   └── app.js             # Vanilla JS application
├── Dockerfile             # Container image
├── docker-compose.yml     # One-click deployment
└── start.sh               # Quick start script
```

## 🚀 Quick Start

### Option 1: Direct Run (Recommended)

```bash
# Clone the repository
git clone https://github.com/song-chaoyang/NexusMind.git
cd NexusMind

# Install dependencies (only pyyaml needed!)
pip install pyyaml

# Start the server
python server.py
```

Open **http://localhost:8420** in your browser. That's it! 🎉

### Option 2: Quick Start Script

```bash
chmod +x start.sh
./start.sh
```

### Option 3: Docker

```bash
# Using Docker Compose (recommended)
docker compose up -d

# Or using Docker directly
docker build -t nexusmind .
docker run -p 8420:8420 -v nexusmind-data:/root/.nexusmind nexusmind
```

### Option 4: CLI Only

```bash
# Interactive REPL
python -m cli

# One-shot prompt
python -m cli prompt "Explain quantum computing"

# With specific model
python -m cli --model gpt-4 --provider openai

# Resume last session
python -m cli --resume latest
```

## 🎯 Features

### 🌐 Beautiful Web UI

<img src="docs/images/demo.png" alt="NexusMind Web UI - Chat with Commands" width="100%">

<img src="docs/images/skills_panel.png" alt="NexusMind Web UI - Skills Panel" width="100%">

- **Three-panel layout** — Sessions sidebar, chat area, tools panel
- **Dark/Light themes** — Toggle with one click
- **Real-time streaming** — SSE-powered token-by-token responses
- **Markdown rendering** — Tables, code blocks, blockquotes, and more
- **Slash commands** — `/help`, `/memory`, `/skills`, `/tools`, etc.
- **Fully responsive** — Works on desktop, tablet, and mobile
- **Session management** — Create, search, pin, archive, and delete

### 💻 Powerful CLI/REPL

<img src="docs/images/cli_demo.png" alt="NexusMind CLI - Interactive REPL" width="100%">

- **Interactive REPL** with tab completion and command history
- **18+ slash commands** for full control
- **Session persistence** — Resume conversations across restarts
- **One-shot mode** — `python -m cli prompt "your question"`
- **Model switching** — Change models on the fly

### 🧠 Persistent Memory

NexusMind remembers everything across sessions:

- **User Profile** — Your preferences and context
- **Categorized Memories** — Organize by topic (general, project, preferences...)
- **Agent Notes** — Auto-generated insights from conversations
- **Memory Search** — Find any stored information instantly
- **Full Control** — `/remember`, `/forget`, `/memory` commands

### 🤖 Multi-Agent System

Spawn specialized sub-agents for parallel task execution:

```
You: /agent "Review the authentication module for security issues"
🧠 Sub-agent abc123 spawned with prompt: Review the authentication module...

You: /agent "Write unit tests for the API endpoints"
🧠 Sub-agent def456 spawned with prompt: Write unit tests...
```

### 📚 Self-Learning Skills

NexusMind learns and improves over time:

- **Built-in skills** — Code Review, Git Workflow, Documentation Writer
- **Custom skills** — Create your own with `/learn`
- **Skill discovery** — Search and browse available skills
- **Usage tracking** — Skills improve based on usage patterns
- **Rating system** — Rate skills to help NexusMind learn

### 🔧 12+ Built-in Tools

| Category | Tools |
|----------|-------|
| 📁 **Files** | `read_file`, `write_file`, `list_files`, `search_files` |
| 💻 **System** | `run_command` |
| 🌐 **Web** | `web_search` |
| 🧠 **Memory** | `memory_recall`, `memory_remember` |
| 📚 **Skills** | `skill_list`, `skill_use` |
| 📋 **Tasks** | `task_create`, `task_status` |

### 🌍 Multi-Provider LLM Support

Connect to any LLM provider:

| Provider | Models | Notes |
|----------|--------|-------|
| **OpenAI** | GPT-4, GPT-4 Turbo, GPT-3.5 Turbo | Set `OPENAI_API_KEY` |
| **Anthropic** | Claude 3 Opus, Sonnet, Haiku | Set `ANTHROPIC_API_KEY` |
| **Ollama** | Llama 3, Mistral, CodeLlama | Local, no API key needed |
| **Custom** | Any OpenAI-compatible API | Set custom base URL |

## ⌨️ CLI Commands

```
🧠 You > /help
  📋 Available Commands:

    /help          Show available commands
    /quit          Exit NexusMind
    /clear         Clear conversation history
    /model         Show or switch AI model
    /provider      Show or switch LLM provider
    /memory        Show persistent memory
    /remember      Save to memory
    /forget        Delete from memory
    /skills        List available skills
    /learn         Create a new skill
    /tools         List available tools
    /sessions      List all sessions
    /session       Switch to a session
    /new           Create a new session
    /export        Export session as markdown
    /config        Show current configuration
    /status        Show system status
    /agent         Spawn a sub-agent
    /compact       Compact conversation history
    /undo          Remove last exchange
```

## ⚙️ Configuration

NexusMind auto-generates a config file at `~/.nexusmind/config.yaml` on first run:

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
      api_key: ""        # Set via env: OPENAI_API_KEY
      base_url: "https://api.openai.com/v1"
    anthropic:
      api_key: ""        # Set via env: ANTHROPIC_API_KEY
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

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | — |
| `ANTHROPIC_API_KEY` | Anthropic API key | — |
| `NEXUSMIND_HOST` | Server bind host | `127.0.0.1` |
| `NEXUSMIND_PORT` | Server port | `8420` |
| `NEXUSMIND_SECRET` | Auth token secret | auto-generated |

## 🔒 Security

- ✅ **Optional password authentication** with signed cookies
- ✅ **Credential masking** — API keys auto-hidden in responses
- ✅ **CSP security headers** on all responses
- ✅ **Default localhost binding** — not exposed by default
- ✅ **File access sandboxing** — workspace-bound file operations
- ✅ **Dangerous command blocking** — shell injection prevention
- ✅ **No tracking, no telemetry** — your data stays yours

## 🛣️ Roadmap

- [ ] **v1.1** — Plugin system with marketplace
- [ ] **v1.2** — Voice input/output support
- [ ] **v1.3** — Collaborative multi-user sessions
- [ ] **v1.4** — MCP (Model Context Protocol) integration
- [ ] **v1.5** — LSP client for code intelligence
- [ ] **v2.0** — Distributed agent mesh networking

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

NexusMind draws inspiration from:
- [Hermes WebUI](https://github.com/nesquena/hermes-webui) — Zero-framework Web UI philosophy
- [Claw Code](https://github.com/ultraworkers/claw-code) — CLI agent architecture and tool system

---

<div align="center">

**Built with ❤️ by the NexusMind Team**

⭐ If you like this project, please give it a star!

</div>
