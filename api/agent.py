"""
NexusMind - Agent Runtime
Multi-agent orchestration with tool execution, streaming, and task management.
"""

import json
import time
import queue
import threading
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List, Callable

from .config import config, WORKSPACE_DIR
from .sessions import Session, Message
from .memory import MemoryStore
from .skills import SkillManager


class ToolResult:
    """Result from a tool execution."""

    def __init__(self, tool_name: str, success: bool, output: str, duration_ms: float = 0):
        self.tool_name = tool_name
        self.success = success
        self.output = output
        self.duration_ms = duration_ms
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool": self.tool_name,
            "success": self.success,
            "output": self.output,
            "duration_ms": self.duration_ms,
            "timestamp": self.timestamp
        }


class AgentTask:
    """A task that can be executed by an agent."""

    def __init__(self, prompt: str, task_type: str = "chat", parent_id: Optional[str] = None):
        self.id = str(uuid.uuid4())[:8]
        self.prompt = prompt
        self.type = task_type  # "chat", "code", "research", "review"
        self.parent_id = parent_id
        self.status = "pending"  # "pending", "running", "completed", "failed", "cancelled"
        self.result: Optional[str] = None
        self.tool_results: List[ToolResult] = []
        self.created_at = datetime.now().isoformat()
        self.started_at: Optional[str] = None
        self.completed_at: Optional[str] = None
        self.error: Optional[str] = None
        self.sub_tasks: List["AgentTask"] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "prompt": self.prompt,
            "type": self.type,
            "parent_id": self.parent_id,
            "status": self.status,
            "result": self.result,
            "tool_results": [tr.to_dict() for tr in self.tool_results],
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "error": self.error,
            "sub_tasks": [st.to_dict() for st in self.sub_tasks]
        }


class Agent:
    """AI Agent with tool access, memory, and skill capabilities."""

    def __init__(self, agent_id: str = "main", provider: Optional[str] = None, model: Optional[str] = None):
        self.id = agent_id
        self.provider = provider or config.default_provider
        self.model = model or config.default_model
        self.memory = MemoryStore()
        self.skills = SkillManager()
        self.tasks: Dict[str, AgentTask] = {}
        self._event_queue: queue.Queue = queue.Queue()
        self._running = False
        self._cancel_flag = False

    def emit_event(self, event_type: str, data: Any = None) -> None:
        """Emit an event to the streaming queue."""
        self._event_queue.put({
            "type": event_type,
            "data": data,
            "timestamp": datetime.now().isoformat()
        })

    def get_event(self, timeout: float = 0.1) -> Optional[Dict[str, Any]]:
        """Get next event from the queue."""
        try:
            return self._event_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> ToolResult:
        """Execute a built-in tool."""
        start = time.time()

        tools = {
            "read_file": self._tool_read_file,
            "write_file": self._tool_write_file,
            "list_files": self._tool_list_files,
            "search_files": self._tool_search_files,
            "run_command": self._tool_run_command,
            "web_search": self._tool_web_search,
            "memory_recall": self._tool_memory_recall,
            "memory_remember": self._tool_memory_remember,
            "skill_list": self._tool_skill_list,
            "skill_use": self._tool_skill_use,
            "task_create": self._tool_task_create,
            "task_status": self._tool_task_status,
        }

        tool_fn = tools.get(tool_name)
        if not tool_fn:
            return ToolResult(tool_name, False, f"Unknown tool: {tool_name}")

        try:
            output = tool_fn(params)
            duration = (time.time() - start) * 1000
            result = ToolResult(tool_name, True, output, duration)
            self.emit_event("tool_result", result.to_dict())
            return result
        except Exception as e:
            duration = (time.time() - start) * 1000
            result = ToolResult(tool_name, False, str(e), duration)
            self.emit_event("tool_error", result.to_dict())
            return result

    # === Built-in Tools ===

    def _tool_read_file(self, params: Dict[str, Any]) -> str:
        """Read a file from the workspace."""
        path = Path(params.get("path", ""))
        if not path.is_absolute():
            path = WORKSPACE_DIR / path
        if not path.exists():
            return f"Error: File not found: {path}"
        if path.stat().st_size > 1024 * 1024:  # 1MB limit
            return f"Error: File too large (>1MB): {path}"
        return path.read_text(encoding='utf-8', errors='replace')

    def _tool_write_file(self, params: Dict[str, Any]) -> str:
        """Write content to a file in the workspace."""
        path = Path(params.get("path", ""))
        content = params.get("content", "")
        if not path.is_absolute():
            path = WORKSPACE_DIR / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return f"Successfully wrote {len(content)} bytes to {path}"

    def _tool_list_files(self, params: Dict[str, Any]) -> str:
        """List files in a directory."""
        path = Path(params.get("path", WORKSPACE_DIR))
        if not path.is_absolute():
            path = WORKSPACE_DIR / path
        if not path.exists():
            return f"Error: Directory not found: {path}"

        pattern = params.get("pattern", "*")
        files = []
        for p in sorted(path.glob(pattern)):
            if p.is_file():
                size = p.stat().st_size
                files.append(f"  {p.name} ({size} bytes)")
            elif p.is_dir():
                files.append(f"  {p.name}/")

        return f"Files in {path}:\n" + "\n".join(files) if files else "No files found."

    def _tool_search_files(self, params: Dict[str, Any]) -> str:
        """Search for content in files."""
        query = params.get("query", "")
        path = Path(params.get("path", WORKSPACE_DIR))
        if not path.is_absolute():
            path = WORKSPACE_DIR / path

        results = []
        for p in path.rglob("*"):
            if p.is_file() and p.suffix in ['.py', '.js', '.ts', '.md', '.txt', '.json', '.yaml', '.yml', '.html', '.css']:
                try:
                    content = p.read_text(encoding='utf-8', errors='replace')
                    for i, line in enumerate(content.split('\n'), 1):
                        if query.lower() in line.lower():
                            results.append(f"{p.relative_to(path)}:{i}: {line.strip()}")
                            if len(results) >= 50:
                                return f"Found {len(results)}+ matches (truncated):\n" + "\n".join(results)
                except Exception:
                    continue

        return f"Found {len(results)} matches:\n" + "\n".join(results) if results else "No matches found."

    def _tool_run_command(self, params: Dict[str, Any]) -> str:
        """Execute a shell command (with safety restrictions)."""
        import subprocess

        command = params.get("command", "")
        timeout = params.get("timeout", 30)

        # Safety check
        dangerous = ["rm -rf /", "mkfs", "dd if=", ":(){ :|:& };:"]
        for d in dangerous:
            if d in command:
                return f"Error: Dangerous command blocked: {d}"

        try:
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True, timeout=timeout,
                cwd=str(WORKSPACE_DIR)
            )
            output = result.stdout
            if result.stderr:
                output += f"\n[stderr]: {result.stderr}"
            output += f"\n[exit code]: {result.returncode}"
            return output.strip()
        except subprocess.TimeoutExpired:
            return f"Error: Command timed out after {timeout}s"
        except Exception as e:
            return f"Error: {str(e)}"

    def _tool_web_search(self, params: Dict[str, Any]) -> str:
        """Simulate web search (placeholder for real implementation)."""
        query = params.get("query", "")
        return f"[Web Search] Query: '{query}' - Results would appear here with a real search API integration."

    def _tool_memory_recall(self, params: Dict[str, Any]) -> str:
        """Recall from persistent memory."""
        key = params.get("key", "")
        category = params.get("category", "general")
        value = self.memory.recall(key, category)
        if value:
            return f"Memory [{category}/{key}]: {value}"
        return f"No memory found for [{category}/{key}]"

    def _tool_memory_remember(self, params: Dict[str, Any]) -> str:
        """Store to persistent memory."""
        key = params.get("key", "")
        value = params.get("value", "")
        category = params.get("category", "general")
        self.memory.remember(key, value, category)
        return f"Remembered [{category}/{key}]: {value}"

    def _tool_skill_list(self, params: Dict[str, Any]) -> str:
        """List available skills."""
        query = params.get("query", "")
        skills = self.skills.list_skills(query)
        if not skills:
            return "No skills found."
        output = []
        for s in skills:
            output.append(f"  [{s['type']}] {s['name']}: {s['description']} (used {s['usage_count']}x)")
        return f"Available skills ({len(skills)}):\n" + "\n".join(output)

    def _tool_skill_use(self, params: Dict[str, Any]) -> str:
        """Use a skill."""
        skill_id = params.get("skill_id", "")
        content = self.skills.get_skill_content(skill_id)
        if content:
            skill = self.skills._skills_cache.get(skill_id)
            if skill:
                skill.use()
            return content
        return f"Skill not found: {skill_id}"

    def _tool_task_create(self, params: Dict[str, Any]) -> str:
        """Create a sub-task."""
        prompt = params.get("prompt", "")
        task_type = params.get("type", "chat")
        task = AgentTask(prompt, task_type, parent_id=self.id)
        self.tasks[task.id] = task
        return f"Created task {task.id}: {prompt[:50]}"

    def _tool_task_status(self, params: Dict[str, Any]) -> str:
        """Get status of a task."""
        task_id = params.get("task_id", "")
        task = self.tasks.get(task_id)
        if task:
            return f"Task {task.id}: {task.status} - {task.prompt[:50]}"
        return f"Task not found: {task_id}"

    def chat(self, message: str, session: Session) -> str:
        """Process a chat message and generate a response."""
        # Add user message to session
        session.add_message("user", message)

        # Emit typing event
        self.emit_event("typing", {"agent_id": self.id})

        # Build context with memory
        memory_context = self.memory.get_context_for_prompt()

        # Generate response (simulated - in production, this would call the LLM API)
        response = self._generate_response(message, session, memory_context)

        # Add assistant message
        session.add_message("assistant", response)

        # Auto-learn check
        learn_hint = self.skills.auto_learn_from_session(session.get_messages())
        if learn_hint:
            self.emit_event("skill_hint", learn_hint)

        # Save session
        session.save()

        return response

    def _generate_response(self, message: str, session: Session, memory_context: str) -> str:
        """Generate AI response. Uses real LLM API when configured, falls back to demo mode."""
        api_key = config.get_api_key(self.provider)

        if api_key:
            return self._call_llm_api(message, session, memory_context, api_key)
        else:
            return self._demo_response(message, session)

    def _call_llm_api(self, message: str, session: Session, memory_context: str, api_key: str) -> str:
        """Call the actual LLM API."""
        try:
            if self.provider == "openai":
                return self._call_openai(message, session, memory_context, api_key)
            elif self.provider == "anthropic":
                return self._call_anthropic(message, session, memory_context, api_key)
            elif self.provider == "ollama":
                return self._call_ollama(message, session, memory_context)
            else:
                return self._demo_response(message, session)
        except Exception as e:
            return f"⚠️ API Error: {str(e)}\n\nFalling back to demo mode. Configure your API key in settings."

    def _call_openai(self, message: str, session: Session, memory_context: str, api_key: str) -> str:
        """Call OpenAI API."""
        try:
            import urllib.request
            import urllib.error

            provider_config = config.get_provider_config("openai")
            base_url = provider_config.get("base_url", "https://api.openai.com/v1")

            messages = []
            if session.system_prompt:
                messages.append({"role": "system", "content": session.system_prompt})
            if memory_context:
                messages.append({"role": "system", "content": f"Context:\n{memory_context}"})

            # Add recent history
            for msg in session.get_messages(limit=10):
                messages.append({"role": msg["role"], "content": msg["content"]})

            payload = json.dumps({
                "model": self.model,
                "messages": messages,
                "temperature": config.get("llm.temperature", 0.7),
                "max_tokens": config.get("llm.max_tokens", 4096),
                "stream": False
            }).encode('utf-8')

            req = urllib.request.Request(
                f"{base_url}/chat/completions",
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}"
                }
            )

            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                return data["choices"][0]["message"]["content"]

        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")

    def _call_anthropic(self, message: str, session: Session, memory_context: str, api_key: str) -> str:
        """Call Anthropic API."""
        try:
            import urllib.request

            provider_config = config.get_provider_config("anthropic")
            base_url = provider_config.get("base_url", "https://api.anthropic.com")

            system_prompt = session.system_prompt or ""
            if memory_context:
                system_prompt += f"\n\nContext:\n{memory_context}"

            messages = []
            for msg in session.get_messages(limit=10):
                messages.append({"role": msg["role"], "content": msg["content"]})

            payload = json.dumps({
                "model": self.model,
                "max_tokens": config.get("llm.max_tokens", 4096),
                "system": system_prompt,
                "messages": messages
            }).encode('utf-8')

            req = urllib.request.Request(
                f"{base_url}/v1/messages",
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01"
                }
            )

            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                return data["content"][0]["text"]

        except Exception as e:
            raise Exception(f"Anthropic API error: {str(e)}")

    def _call_ollama(self, message: str, session: Session, memory_context: str) -> str:
        """Call Ollama local API."""
        try:
            import urllib.request

            provider_config = config.get_provider_config("ollama")
            base_url = provider_config.get("base_url", "http://localhost:11434")

            messages = []
            if session.system_prompt:
                messages.append({"role": "system", "content": session.system_prompt})
            if memory_context:
                messages.append({"role": "system", "content": f"Context:\n{memory_context}"})

            for msg in session.get_messages(limit=10):
                messages.append({"role": msg["role"], "content": msg["content"]})

            payload = json.dumps({
                "model": self.model,
                "messages": messages,
                "stream": False
            }).encode('utf-8')

            req = urllib.request.Request(
                f"{base_url}/api/chat",
                data=payload,
                headers={"Content-Type": "application/json"}
            )

            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                return data.get("message", {}).get("content", "No response from Ollama.")

        except Exception as e:
            raise Exception(f"Ollama API error: {str(e)}")

    def _demo_response(self, message: str, session: Session) -> str:
        """Generate a demo response when no API key is configured."""
        msg_lower = message.lower()

        # Tool invocation detection
        if msg_lower.startswith("/"):
            parts = message.split(maxsplit=2)
            cmd = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""

            if cmd == "/help":
                return """## 🧠 NexusMind Commands

| Command | Description |
|---------|-------------|
| `/help` | Show this help message |
| `/clear` | Clear conversation history |
| `/model <name>` | Switch AI model |
| `/memory` | Show persistent memory |
| `/remember <key> <value>` | Save to memory |
| `/forget <key>` | Delete from memory |
| `/skills` | List available skills |
| `/learn <name> <desc>` | Create a new skill |
| `/tools` | List available tools |
| `/workspace` | Show workspace files |
| `/config` | Show current configuration |
| `/export` | Export session as markdown |
| `/agent <prompt>` | Spawn a sub-agent |

**Tip**: Configure an API key in Settings to enable real AI responses!"""

            elif cmd == "/clear":
                session.messages.clear()
                session.save()
                return "✅ Conversation cleared."

            elif cmd == "/memory":
                memories = self.memory.get_all_memories()
                if not memories:
                    return "📝 No memories stored yet. Use `/remember <key> <value>` to save memories."
                output = "## 🧠 Persistent Memory\n"
                for cat, items in memories.items():
                    output += f"\n### {cat.title()}\n"
                    for key, entry in items.items():
                        output += f"- **{key}**: {entry.get('value', '')}\n"
                return output

            elif cmd == "/remember" and len(parts) > 2:
                key = parts[1]
                value = parts[2]
                self.memory.remember(key, value)
                return f"✅ Remembered: `{key}` = `{value}`"

            elif cmd == "/forget" and arg:
                if self.memory.forget(arg):
                    return f"✅ Forgot: `{arg}`"
                return f"❌ Not found: `{arg}`"

            elif cmd == "/skills":
                skills = self.skills.list_skills()
                if not skills:
                    return "📚 No skills available yet."
                output = "## 📚 Available Skills\n"
                for s in skills:
                    badge = "🟢" if s["type"] == "builtin" else "🔵"
                    output += f"\n{badge} **{s['name']}** — {s['description']}\n"
                    if s['tags']:
                        output += f"   Tags: {', '.join(f'`{t}`' for t in s['tags'])}\n"
                return output

            elif cmd == "/learn" and len(parts) > 2:
                name = parts[1]
                desc = parts[2]
                skill = self.skills.learn_skill(name, desc, f"Custom skill: {desc}")
                return f"✅ Learned new skill: **{name}**\n\n{desc}"

            elif cmd == "/tools":
                return """## 🔧 Available Tools

| Tool | Description |
|------|-------------|
| `read_file` | Read file contents |
| `write_file` | Write to a file |
| `list_files` | List directory contents |
| `search_files` | Search for content in files |
| `run_command` | Execute shell commands |
| `web_search` | Search the web |
| `memory_recall` | Recall from memory |
| `memory_remember` | Store to memory |
| `skill_list` | List available skills |
| `skill_use` | Use a specific skill |
| `task_create` | Create a sub-task |
| `task_status` | Check task status |"""

            elif cmd == "/workspace":
                result = self.execute_tool("list_files", {"path": str(WORKSPACE_DIR)})
                return f"## 📁 Workspace\n\n```\n{result}\n```"

            elif cmd == "/config":
                cfg = config.to_dict()
                return f"## ⚙️ Configuration\n\n```json\n{json.dumps(cfg, indent=2, ensure_ascii=False)}\n```"

            elif cmd == "/export":
                lines = [f"# {session.title}\n"]
                for msg in session.messages:
                    role = msg.role.upper()
                    lines.append(f"## {role}\n\n{msg.content}\n")
                export_path = WORKSPACE_DIR / f"export_{session.id}.md"
                export_path.write_text("\n".join(lines), encoding='utf-8')
                return f"✅ Session exported to `export_{session.id}.md`"

            elif cmd == "/agent":
                if arg:
                    task = AgentTask(arg, "chat", parent_id=self.id)
                    self.tasks[task.id] = task
                    return f"🤖 Sub-agent `{task.id}` spawned with prompt: {arg}\n\nUse `/task_status {task.id}` to check progress."
                return "Usage: `/agent <prompt>` — Spawn a sub-agent for parallel task execution."

            else:
                return f"❓ Unknown command: `{cmd}`. Type `/help` for available commands."

        # Smart demo responses
        greetings = ["hello", "hi", "hey", "greetings", "good morning", "good afternoon"]
        if any(g in msg_lower for g in greetings):
            return """👋 Hello! I'm **NexusMind**, your AI agent orchestration platform.

Here's what I can do:
- 🧠 **Persistent Memory** — I remember things across sessions
- 🤖 **Multi-Agent** — Spawn sub-agents for parallel tasks
- 📚 **Self-Learning Skills** — I learn and improve over time
- 🔧 **Tool Execution** — Read/write files, run commands, search
- 💬 **Streaming Chat** — Real-time responses with SSE

Type `/help` to see all commands, or just ask me anything!

> 💡 **Tip**: Configure your API key in Settings to unlock full AI capabilities."""

        if "memory" in msg_lower or "remember" in msg_lower:
            return """🧠 **NexusMind Memory System**

I have persistent memory that survives across sessions! Here's how to use it:

- `/remember <key> <value>` — Store something
- `/memory` — View all memories
- `/forget <key>` — Delete a memory

I also maintain:
- **User Profile** — Your preferences and context
- **Agent Notes** — Auto-generated insights from our conversations
- **Skill Memory** — Learned patterns and best practices

Try it: `/remember favorite_language Python`"""

        if "skill" in msg_lower or "learn" in msg_lower:
            skills = self.skills.list_skills()
            output = "📚 **NexusMind Skill System**\n\nI can learn and reuse skills! Current skills:\n\n"
            for s in skills:
                badge = "🟢" if s["type"] == "builtin" else "🔵"
                output += f"{badge} **{s['name']}** — {s['description']}\n\n"
            output += "\nCreate new skills with: `/learn <name> <description>`"
            return output

        if "agent" in msg_lower or "multi" in msg_lower:
            return """🤖 **Multi-Agent System**

NexusMind supports multi-agent orchestration! You can:

- `/agent <prompt>` — Spawn a sub-agent for parallel work
- Sub-agents inherit your context and can use all tools
- Tasks are tracked and can be monitored

This is inspired by the coordination patterns from advanced agent frameworks, enabling true parallel AI collaboration."""

        if "tool" in msg_lower or "what can you do" in msg_lower:
            return """🔧 **Available Tools**

I have access to 12 built-in tools:

| Category | Tools |
|----------|-------|
| 📁 Files | `read_file`, `write_file`, `list_files`, `search_files` |
| 💻 System | `run_command` |
| 🌐 Web | `web_search` |
| 🧠 Memory | `memory_recall`, `memory_remember` |
| 📚 Skills | `skill_list`, `skill_use` |
| 📋 Tasks | `task_create`, `task_status` |

I can also use any learned skills! Type `/skills` to see what's available."""

        # Default demo response
        return f"""Thanks for your message! I'm running in **demo mode** (no API key configured).

Your message: *"{message}"*

To unlock full AI capabilities:
1. Click **⚙️ Settings** in the top-right corner
2. Configure your LLM provider (OpenAI, Anthropic, or Ollama)
3. Enter your API key
4. Start chatting with real AI responses!

Meanwhile, try these commands:
- `/help` — See all available commands
- `/skills` — Browse my skill library
- `/memory` — View persistent memory
- `/workspace` — Explore the file workspace"""

    def stream_chat(self, message: str, session: Session) -> None:
        """Process a chat message with streaming events."""
        def _run():
            try:
                self.emit_event("start", {"session_id": session.id})
                response = self.chat(message, session)
                self.emit_event("message", {
                    "role": "assistant",
                    "content": response,
                    "session_id": session.id
                })
                self.emit_event("done", {"session_id": session.id})
            except Exception as e:
                self.emit_event("error", {"message": str(e)})

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def cancel(self) -> None:
        """Cancel the current operation."""
        self._cancel_flag = True
        self.emit_event("cancelled", {})
