"""
NexusMind - Memory System
Persistent memory with user profiles, agent notes, and skill learning.
"""

import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List

from .config import MEMORY_DIR


class MemoryStore:
    """Manages persistent memory across sessions."""

    def __init__(self):
        self._memories: Dict[str, Dict[str, Any]] = {}
        self._user_profile: Dict[str, Any] = {}
        self._agent_notes: List[Dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        """Load all memory from disk."""
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)

        # Load user profile
        profile_path = MEMORY_DIR / "user_profile.json"
        if profile_path.exists():
            with open(profile_path, 'r', encoding='utf-8') as f:
                self._user_profile = json.load(f)

        # Load agent notes
        notes_path = MEMORY_DIR / "agent_notes.json"
        if notes_path.exists():
            with open(notes_path, 'r', encoding='utf-8') as f:
                self._agent_notes = json.load(f)

        # Load memories
        for path in MEMORY_DIR.glob("memories_*.json"):
            category = path.stem.replace("memories_", "")
            with open(path, 'r', encoding='utf-8') as f:
                self._memories[category] = json.load(f)

    def save(self) -> None:
        """Save all memory to disk."""
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)

        with open(MEMORY_DIR / "user_profile.json", 'w', encoding='utf-8') as f:
            json.dump(self._user_profile, f, ensure_ascii=False, indent=2)

        with open(MEMORY_DIR / "agent_notes.json", 'w', encoding='utf-8') as f:
            json.dump(self._agent_notes, f, ensure_ascii=False, indent=2)

        for category, memories in self._memories.items():
            with open(MEMORY_DIR / f"memories_{category}.json", 'w', encoding='utf-8') as f:
                json.dump(memories, f, ensure_ascii=False, indent=2)

    def remember(self, key: str, value: Any, category: str = "general") -> None:
        """Store a memory entry."""
        if category not in self._memories:
            self._memories[category] = {}
        self._memories[category][key] = {
            "value": value,
            "timestamp": datetime.now().isoformat(),
            "access_count": self._memories[category].get(key, {}).get("access_count", 0) + 1
        }
        self.save()

    def recall(self, key: str, category: str = "general") -> Optional[Any]:
        """Recall a memory entry."""
        memories = self._memories.get(category, {})
        entry = memories.get(key)
        if entry:
            entry["access_count"] = entry.get("access_count", 0) + 1
            self.save()
            return entry.get("value")
        return None

    def forget(self, key: str, category: str = "general") -> bool:
        """Remove a memory entry."""
        memories = self._memories.get(category, {})
        if key in memories:
            del memories[key]
            self.save()
            return True
        return False

    def search_memories(self, query: str) -> List[Dict[str, Any]]:
        """Search across all memory categories."""
        results = []
        query_lower = query.lower()
        for category, memories in self._memories.items():
            for key, entry in memories.items():
                if query_lower in key.lower() or query_lower in str(entry.get("value", "")).lower():
                    results.append({
                        "category": category,
                        "key": key,
                        "value": entry.get("value"),
                        "timestamp": entry.get("timestamp"),
                        "access_count": entry.get("access_count", 0)
                    })
        results.sort(key=lambda x: x.get("access_count", 0), reverse=True)
        return results

    def get_all_memories(self) -> Dict[str, Any]:
        """Get all memories organized by category."""
        return self._memories

    def update_user_profile(self, data: Dict[str, Any]) -> None:
        """Update user profile information."""
        self._user_profile.update(data)
        self._user_profile["updated_at"] = datetime.now().isoformat()
        self.save()

    def get_user_profile(self) -> Dict[str, Any]:
        """Get user profile."""
        return self._user_profile

    def add_agent_note(self, content: str, tags: Optional[List[str]] = None) -> Dict[str, Any]:
        """Add an agent note (auto-generated insights)."""
        note = {
            "id": str(uuid.uuid4())[:8],
            "content": content,
            "tags": tags or [],
            "timestamp": datetime.now().isoformat()
        }
        self._agent_notes.append(note)
        self.save()
        return note

    def get_agent_notes(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent agent notes."""
        return sorted(self._agent_notes, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]

    def get_context_for_prompt(self) -> str:
        """Build a context string from memory for inclusion in prompts."""
        parts = []

        # User profile
        if self._user_profile:
            parts.append("## User Profile")
            for key, value in self._user_profile.items():
                if key.endswith("_at"):
                    continue
                parts.append(f"- {key}: {value}")

        # Recent memories
        if self._memories:
            parts.append("\n## Memories")
            for category, memories in self._memories.items():
                if memories:
                    parts.append(f"\n### {category.title()}")
                    for key, entry in list(memories.items())[-10:]:
                        parts.append(f"- {key}: {entry.get('value', '')}")

        # Recent notes
        recent_notes = self.get_agent_notes(5)
        if recent_notes:
            parts.append("\n## Agent Notes")
            for note in recent_notes:
                parts.append(f"- {note['content']}")

        return "\n".join(parts) if parts else ""
