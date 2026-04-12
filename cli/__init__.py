#!/usr/bin/env python3
"""
NexusMind CLI - Interactive REPL for AI Agent Orchestration
Inspired by Claw Code's powerful CLI with Hermes' memory and skill systems.

Usage:
    python -m cli                    # Start interactive REPL
    python -m cli prompt "hello"     # One-shot prompt
    python -m cli --model sonnet     # Specify model
    python -m cli --resume latest    # Resume last session
"""

import sys
import os
import argparse
import readline
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.config import config
from api.sessions import Session
from api.memory import MemoryStore
from api.skills import SkillManager, install_builtin_skills
from api.agent import Agent


class NexusMindREPL:
    """Interactive REPL for NexusMind CLI."""

    BANNER = r"""
  ╔══════════════════════════════════════════════════╗
  ║                                                  ║
  ║     🧠 NexusMind CLI v1.0.0                      ║
  ║     AI Agent Orchestration Platform              ║
  ║                                                  ║
  ║     Type /help for commands                      ║
  ║     Type /quit to exit                           ║
  ║                                                  ║
  ╚══════════════════════════════════════════════════╝
"""

    COMMANDS = {
        '/help': 'Show available commands',
        '/quit': 'Exit NexusMind',
        '/clear': 'Clear conversation history',
        '/model': 'Show or switch AI model',
        '/provider': 'Show or switch LLM provider',
        '/memory': 'Show persistent memory',
        '/remember': 'Save to memory: /remember <key> <value>',
        '/forget': 'Delete from memory: /forget <key>',
        '/profile': 'Show user profile',
        '/skills': 'List available skills',
        '/learn': 'Create a new skill: /learn <name> <description>',
        '/tools': 'List available tools',
        '/sessions': 'List all sessions',
        '/session': 'Switch to a session: /session <id>',
        '/new': 'Create a new session',
        '/export': 'Export current session as markdown',
        '/config': 'Show current configuration',
        '/status': 'Show system status',
        '/agent': 'Spawn a sub-agent: /agent <prompt>',
        '/compact': 'Compact conversation history',
        '/undo': 'Remove last exchange',
    }

    def __init__(self, model=None, provider=None, session_id=None):
        self.agent = Agent("cli", provider, model)
        self.memory = MemoryStore()
        self.skills = SkillManager()
        self.session = None
        self.running = True

        # Load or create session
        if session_id and session_id != "new":
            self.session = Session.load(session_id)
        if not self.session:
            self.session = Session("CLI Session")

        # Setup readline
        readline.set_completer(self._completer)
        readline.set_completer_delims(' \t\n')
        readline.parse_and_bind('tab: complete')
        readline.set_history_length(1000)

        # Try to load history
        history_file = os.path.expanduser("~/.nexusmind/cli_history")
        try:
            readline.read_history_file(history_file)
        except FileNotFoundError:
            pass
        self.history_file = history_file

    def _completer(self, text, state):
        """Tab completion for commands."""
        options = []
        if text.startswith('/'):
            options = [cmd for cmd in self.COMMANDS if cmd.startswith(text)]
        else:
            options = [cmd for cmd in self.COMMANDS]

        if state < len(options):
            return options[state] + ' '
        return None

    def run(self) -> None:
        """Run the interactive REPL."""
        print(self.BANNER)
        print(f"  Session: {self.session.id}")
        print(f"  Model:   {self.agent.provider}/{self.agent.model}")
        print(f"  Memory:  {'enabled' if config.get('agents.memory_enabled') else 'disabled'}")
        print()

        while self.running:
            try:
                user_input = input("🧠 You > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n\n  👋 Goodbye!")
                break

            if not user_input:
                continue

            # Save to readline history
            readline.add_history(user_input)

            # Handle commands
            if user_input.startswith('/'):
                self._handle_command(user_input)
            else:
                self._handle_chat(user_input)

        # Save history
        try:
            readline.write_history_file(self.history_file)
        except Exception:
            pass

        # Save session
        self.session.save()

    def _handle_command(self, cmd: str) -> None:
        """Handle slash commands."""
        parts = cmd.split(maxsplit=2)
        command = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""
        arg2 = parts[2] if len(parts) > 2 else ""

        if command == '/help':
            print("\n  📋 Available Commands:\n")
            max_len = max(len(k) for k in self.COMMANDS)
            for cmd_name, desc in self.COMMANDS.items():
                print(f"    {cmd_name:<{max_len + 2}} {desc}")
            print()

        elif command == '/quit' or command == '/exit':
            self.running = False
            print("\n  👋 Goodbye!")

        elif command == '/clear':
            self.session.messages.clear()
            self.session.save()
            print("  ✅ Conversation cleared.\n")

        elif command == '/model':
            if arg:
                self.agent.model = arg
                print(f"  ✅ Model switched to: {arg}\n")
            else:
                print(f"  🤖 Current model: {self.agent.model}")
                models = config.get_available_models(self.agent.provider)
                if models:
                    print(f"  📋 Available: {', '.join(models)}")
                print()

        elif command == '/provider':
            if arg:
                self.agent.provider = arg
                print(f"  ✅ Provider switched to: {arg}\n")
            else:
                print(f"  🌐 Current provider: {self.agent.provider}")
                providers = list(config.providers.keys())
                print(f"  📋 Available: {', '.join(providers)}")
                print()

        elif command == '/memory':
            memories = self.memory.get_all_memories()
            if not memories:
                print("  🧠 No memories stored yet.")
                print("  Use /remember <key> <value> to save memories.\n")
            else:
                print("\n  🧠 Persistent Memory:\n")
                for category, items in memories.items():
                    print(f"  ┌─ {category.upper()} ─")
                    for key, entry in items.items():
                        print(f"  │  {key}: {entry.get('value', '')}")
                        print(f"  │  (accessed {entry.get('access_count', 0)} times)")
                print("  └" + "─" * 40 + "\n")

        elif command == '/remember' and arg:
            if not arg2:
                print("  ❌ Usage: /remember <key> <value>\n")
            else:
                self.memory.remember(arg, arg2)
                print(f"  ✅ Remembered: {arg} = {arg2}\n")

        elif command == '/forget' and arg:
            if self.memory.forget(arg):
                print(f"  ✅ Forgot: {arg}\n")
            else:
                print(f"  ❌ Not found: {arg}\n")

        elif command == '/profile':
            profile = self.memory.get_user_profile()
            if profile:
                print("\n  👤 User Profile:\n")
                for key, value in profile.items():
                    if not key.endswith('_at'):
                        print(f"    {key}: {value}")
                print()
            else:
                print("  👤 No profile set. Memories are auto-learned.\n")

        elif command == '/skills':
            skills = self.skills.list_skills()
            if not skills:
                print("  📚 No skills available yet.\n")
            else:
                print(f"\n  📚 Available Skills ({len(skills)}):\n")
                for s in skills:
                    badge = "🟢" if s["type"] == "builtin" else "🔵"
                    print(f"    {badge} {s['name']}: {s['description']}")
                    if s.get('tags'):
                        print(f"       Tags: {', '.join(s['tags'])}")
                print()

        elif command == '/learn' and arg:
            if not arg2:
                print("  ❌ Usage: /learn <name> <description>\n")
            else:
                skill = self.skills.learn_skill(arg, arg2, f"Custom skill: {arg2}")
                print(f"  ✅ Learned new skill: {arg}\n")

        elif command == '/tools':
            tools = [
                ("read_file", "files", "Read file contents"),
                ("write_file", "files", "Write to a file"),
                ("list_files", "files", "List directory contents"),
                ("search_files", "files", "Search for content in files"),
                ("run_command", "system", "Execute shell commands"),
                ("web_search", "web", "Search the web"),
                ("memory_recall", "memory", "Recall from memory"),
                ("memory_remember", "memory", "Store to memory"),
                ("skill_list", "skills", "List available skills"),
                ("skill_use", "skills", "Use a specific skill"),
                ("task_create", "tasks", "Create a sub-task"),
                ("task_status", "tasks", "Check task status"),
            ]
            print("\n  🔧 Available Tools:\n")
            print(f"    {'Tool':<20} {'Category':<10} Description")
            print(f"    {'─' * 20} {'─' * 10} {'─' * 30}")
            for name, cat, desc in tools:
                print(f"    {name:<20} {cat:<10} {desc}")
            print()

        elif command == '/sessions':
            sessions = Session.list_all()
            if not sessions:
                print("  📋 No sessions found.\n")
            else:
                print(f"\n  📋 Sessions ({len(sessions)}):\n")
                for s in sessions[:20]:
                    active = " ← current" if s['id'] == self.session.id else ""
                    print(f"    💬 {s['id']}: {s['title'][:50]} ({s.get('message_count', 0)} msgs){active}")
                print()

        elif command == '/session' and arg:
            new_session = Session.load(arg)
            if new_session:
                self.session = new_session
                print(f"  ✅ Switched to session: {arg}\n")
            else:
                print(f"  ❌ Session not found: {arg}\n")

        elif command == '/new':
            self.session = Session("CLI Session")
            print(f"  ✅ New session created: {self.session.id}\n")

        elif command == '/export':
            lines = [f"# {self.session.title}\n", f"Exported: {datetime.now().isoformat()}\n"]
            for msg in self.session.messages:
                role = msg.role.upper()
                lines.append(f"\n## {role}\n\n{msg.content}\n")
            export_path = f"export_{self.session.id}.md"
            with open(export_path, 'w', encoding='utf-8') as f:
                f.write("\n".join(lines))
            print(f"  ✅ Session exported to: {export_path}\n")

        elif command == '/config':
            cfg = config.to_dict()
            print("\n  ⚙️ Configuration:\n")
            print(f"    Provider:  {cfg.get('llm', {}).get('default_provider', 'N/A')}")
            print(f"    Model:     {cfg.get('llm', {}).get('default_model', 'N/A')}")
            print(f"    Host:      {cfg.get('server', {}).get('host', 'N/A')}")
            print(f"    Port:      {cfg.get('server', {}).get('port', 'N/A')}")
            print(f"    Theme:     {cfg.get('ui', {}).get('theme', 'N/A')}")
            print(f"    Memory:    {'enabled' if cfg.get('agents', {}).get('memory_enabled') else 'disabled'}")
            print(f"    Max Agents: {cfg.get('agents', {}).get('max_concurrent', 'N/A')}")
            print()

        elif command == '/status':
            sessions = Session.list_all()
            skills = self.skills.list_skills()
            memories = self.memory.get_all_memories()
            print("\n  📊 System Status:\n")
            print(f"    Sessions:    {len(sessions)}")
            print(f"    Skills:      {len(skills)}")
            print(f"    Memories:    {sum(len(v) for v in memories.values())} entries")
            print(f"    Messages:    {len(self.session.messages)} (current)")
            print(f"    Provider:    {self.agent.provider}")
            print(f"    Model:       {self.agent.model}")
            print(f"    API Key:     {'configured' if config.get_api_key() else 'not set'}")
            print()

        elif command == '/agent' and arg:
            task = self.agent.execute_tool("task_create", {"prompt": arg, "type": "chat"})
            print(f"  🤖 Sub-agent spawned: {task.output}\n")

        elif command == '/compact':
            if len(self.session.messages) > 4:
                # Keep system prompt, first and last 2 messages
                kept = self.session.messages[:2] + self.session.messages[-2:]
                removed = len(self.session.messages) - len(kept)
                self.session.messages = kept
                self.session.save()
                print(f"  ✅ Compacted: removed {removed} messages, kept {len(kept)}\n")
            else:
                print("  ℹ️ Not enough messages to compact.\n")

        elif command == '/undo':
            if len(self.session.messages) >= 2:
                self.session.messages.pop()
                self.session.messages.pop()
                self.session.save()
                print("  ✅ Undid last exchange.\n")
            else:
                print("  ℹ️ Nothing to undo.\n")

        else:
            print(f"  ❓ Unknown command: {command}")
            print(f"  Type /help for available commands.\n")

    def _handle_chat(self, message: str) -> None:
        """Handle a chat message."""
        try:
            response = self.agent.chat(message, self.session)
            print(f"\n  🧠 NexusMind >")
            print(f"  {response}\n")
        except Exception as e:
            print(f"\n  ❌ Error: {e}\n")


def main():
    parser = argparse.ArgumentParser(
        description="NexusMind CLI - AI Agent Orchestration Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m cli                      Start interactive REPL
  python -m cli prompt "hello"       One-shot prompt
  python -m cli --model gpt-4        Use specific model
  python -m cli --provider ollama    Use Ollama provider
  python -m cli --resume latest      Resume last session
        """
    )
    parser.add_argument('command', nargs='?', help='Command to run (e.g., "prompt")')
    parser.add_argument('args', nargs='*', help='Arguments for the command')
    parser.add_argument('--model', '-m', help='AI model to use')
    parser.add_argument('--provider', '-p', help='LLM provider (openai, anthropic, ollama)')
    parser.add_argument('--resume', '-r', help='Resume a session by ID or "latest"')
    parser.add_argument('--version', '-v', action='store_true', help='Show version')

    args = parser.parse_args()

    if args.version:
        print("NexusMind CLI v1.0.0")
        return

    # Initialize built-in skills
    install_builtin_skills()

    # Determine session to resume
    session_id = None
    if args.resume:
        if args.resume == "latest":
            sessions = Session.list_all()
            if sessions:
                session_id = sessions[0]['id']
            else:
                session_id = "new"
        else:
            session_id = args.resume

    # One-shot mode
    if args.command == "prompt" and args.args:
        message = " ".join(args.args)
        agent = Agent("cli", args.provider, args.model)
        session = Session()
        response = agent.chat(message, session)
        print(response)
        return

    # Interactive REPL
    repl = NexusMindREPL(
        model=args.model,
        provider=args.provider,
        session_id=session_id
    )
    repl.run()


if __name__ == "__main__":
    main()
