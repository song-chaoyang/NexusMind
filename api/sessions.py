"""
NexusMind - Session Management
Handles chat sessions, message history, and session persistence.
"""

import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List

from .config import SESSIONS_DIR


class Message:
    """Represents a single message in a conversation."""

    def __init__(self, role: str, content: str, msg_type: str = "text",
                 tool_calls: Optional[List[Dict]] = None,
                 thinking: Optional[str] = None,
                 metadata: Optional[Dict] = None):
        self.id = str(uuid.uuid4())[:8]
        self.role = role  # "user", "assistant", "system", "tool"
        self.content = content
        self.type = msg_type  # "text", "tool_call", "tool_result", "thinking", "error"
        self.tool_calls = tool_calls or []
        self.thinking = thinking
        self.metadata = metadata or {}
        self.timestamp = datetime.now().isoformat()
        self.edited = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role,
            "content": self.content,
            "type": self.type,
            "tool_calls": self.tool_calls,
            "thinking": self.thinking,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
            "edited": self.edited
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        msg = cls(
            role=data.get("role", "user"),
            content=data.get("content", ""),
            msg_type=data.get("type", "text"),
            tool_calls=data.get("tool_calls", []),
            thinking=data.get("thinking"),
            metadata=data.get("metadata", {})
        )
        msg.id = data.get("id", msg.id)
        msg.timestamp = data.get("timestamp", msg.timestamp)
        msg.edited = data.get("edited", False)
        return msg


class Session:
    """Represents a chat session with full message history."""

    def __init__(self, title: str = "New Session", session_id: Optional[str] = None):
        self.id = session_id or str(uuid.uuid4())[:12]
        self.title = title
        self.messages: List[Message] = []
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
        self.metadata: Dict[str, Any] = {
            "provider": "openai",
            "model": "gpt-4",
            "pinned": False,
            "archived": False,
            "project": "",
            "project_color": "#6366f1"
        }
        self.system_prompt = "You are NexusMind, a powerful AI assistant with persistent memory, multi-agent collaboration, and self-improving skills. Help users accomplish their tasks efficiently."

    def add_message(self, role: str, content: str, **kwargs) -> Message:
        """Add a message to the session."""
        msg = Message(role=role, content=content, **kwargs)
        self.messages.append(msg)
        self.updated_at = datetime.now().isoformat()

        # Auto-title from first user message
        if role == "user" and len(self.messages) <= 1:
            self.title = content[:60] + ("..." if len(content) > 60 else "")

        return msg

    def get_messages(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get messages as list of dicts, optionally limited."""
        msgs = [m.to_dict() for m in self.messages]
        if limit:
            msgs = msgs[-limit:]
        return msgs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "messages": [m.to_dict() for m in self.messages],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
            "system_prompt": self.system_prompt
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        session = cls(
            title=data.get("title", "New Session"),
            session_id=data.get("id")
        )
        session.created_at = data.get("created_at", session.created_at)
        session.updated_at = data.get("updated_at", session.updated_at)
        session.metadata = data.get("metadata", session.metadata)
        session.system_prompt = data.get("system_prompt", session.system_prompt)
        session.messages = [Message.from_dict(m) for m in data.get("messages", [])]
        return session

    def save(self) -> None:
        """Save session to disk."""
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        path = SESSIONS_DIR / f"{self.id}.json"
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, session_id: str) -> Optional["Session"]:
        """Load session from disk."""
        path = SESSIONS_DIR / f"{session_id}.json"
        if not path.exists():
            return None
        with open(path, 'r', encoding='utf-8') as f:
            return cls.from_dict(json.load(f))

    @classmethod
    def list_all(cls) -> List[Dict[str, Any]]:
        """List all sessions (summary only, no messages)."""
        sessions = []
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        for path in SESSIONS_DIR.glob("*.json"):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                sessions.append({
                    "id": data.get("id", path.stem),
                    "title": data.get("title", "Untitled"),
                    "created_at": data.get("created_at", ""),
                    "updated_at": data.get("updated_at", ""),
                    "metadata": data.get("metadata", {}),
                    "message_count": len(data.get("messages", []))
                })
            except (json.JSONDecodeError, KeyError):
                continue
        sessions.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return sessions

    @classmethod
    def delete(cls, session_id: str) -> bool:
        """Delete a session."""
        path = SESSIONS_DIR / f"{session_id}.json"
        if path.exists():
            path.unlink()
            return True
        return False

    @classmethod
    def search(cls, query: str) -> List[Dict[str, Any]]:
        """Search sessions by title or message content."""
        results = []
        query_lower = query.lower()
        for path in SESSIONS_DIR.glob("*.json"):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                title = data.get("title", "").lower()
                messages = data.get("messages", [])
                content_match = any(
                    m.get("content", "").lower().find(query_lower) >= 0
                    for m in messages[-20:]  # Search last 20 messages
                )
                if query_lower in title or content_match:
                    results.append({
                        "id": data.get("id", path.stem),
                        "title": data.get("title", "Untitled"),
                        "created_at": data.get("created_at", ""),
                        "updated_at": data.get("updated_at", ""),
                        "metadata": data.get("metadata", {}),
                        "message_count": len(messages)
                    })
            except (json.JSONDecodeError, KeyError):
                continue
        return results
