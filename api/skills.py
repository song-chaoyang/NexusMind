"""
NexusMind - Skill System
Self-improving skills that agents learn and reuse across sessions.
"""

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List

from .config import SKILLS_DIR


class Skill:
    """Represents a learned skill that can be reused."""

    def __init__(self, name: str, description: str, content: str,
                 skill_type: str = "learned", tags: Optional[List[str]] = None):
        self.id = name.lower().replace(" ", "-").replace("_", "-")
        self.name = name
        self.description = description
        self.content = content
        self.type = skill_type  # "learned", "builtin", "custom"
        self.tags = tags or []
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
        self.usage_count = 0
        self.rating = 0.0
        self.files: List[str] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "content": self.content,
            "type": self.type,
            "tags": self.tags,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "usage_count": self.usage_count,
            "rating": self.rating,
            "files": self.files
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Skill":
        skill = cls(
            name=data.get("name", "Unnamed"),
            description=data.get("description", ""),
            content=data.get("content", ""),
            skill_type=data.get("type", "learned"),
            tags=data.get("tags", [])
        )
        skill.id = data.get("id", skill.id)
        skill.created_at = data.get("created_at", skill.created_at)
        skill.updated_at = data.get("updated_at", skill.updated_at)
        skill.usage_count = data.get("usage_count", 0)
        skill.rating = data.get("rating", 0.0)
        skill.files = data.get("files", [])
        return skill

    def save(self) -> None:
        """Save skill to disk."""
        skill_dir = SKILLS_DIR / self.id
        skill_dir.mkdir(parents=True, exist_ok=True)
        with open(skill_dir / "SKILL.json", 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        with open(skill_dir / "SKILL.md", 'w', encoding='utf-8') as f:
            f.write(f"# {self.name}\n\n")
            f.write(f"**Description**: {self.description}\n\n")
            f.write(f"**Tags**: {', '.join(self.tags)}\n\n")
            f.write(f"**Type**: {self.type}\n\n")
            f.write("---\n\n")
            f.write(self.content)

    @classmethod
    def load(cls, skill_id: str) -> Optional["Skill"]:
        """Load skill from disk."""
        skill_dir = SKILLS_DIR / skill_id
        json_path = skill_dir / "SKILL.json"
        if not json_path.exists():
            return None
        with open(json_path, 'r', encoding='utf-8') as f:
            return cls.from_dict(json.load(f))

    def use(self) -> None:
        """Record a usage of this skill."""
        self.usage_count += 1
        self.updated_at = datetime.now().isoformat()
        self.save()


class SkillManager:
    """Manages all skills - discovery, learning, and execution."""

    def __init__(self):
        self._skills_cache: Dict[str, Skill] = {}
        self._refresh_cache()

    def _refresh_cache(self) -> None:
        """Refresh the skills cache from disk."""
        SKILLS_DIR.mkdir(parents=True, exist_ok=True)
        self._skills_cache = {}
        for skill_dir in SKILLS_DIR.iterdir():
            if skill_dir.is_dir():
                skill = Skill.load(skill_dir.name)
                if skill:
                    self._skills_cache[skill.id] = skill

    def list_skills(self, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all skills, optionally filtered by query."""
        self._refresh_cache()
        skills = list(self._skills_cache.values())

        if query:
            query_lower = query.lower()
            skills = [
                s for s in skills
                if query_lower in s.name.lower()
                or query_lower in s.description.lower()
                or any(query_lower in t.lower() for t in s.tags)
            ]

        return [s.to_dict() for s in sorted(skills, key=lambda x: x.usage_count, reverse=True)]

    def get_skill(self, skill_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific skill."""
        skill = self._skills_cache.get(skill_id) or Skill.load(skill_id)
        if skill:
            return skill.to_dict()
        return None

    def learn_skill(self, name: str, description: str, content: str,
                    tags: Optional[List[str]] = None) -> Dict[str, Any]:
        """Create a new learned skill."""
        skill = Skill(name=name, description=description, content=content, tags=tags)
        skill.save()
        self._skills_cache[skill.id] = skill
        return skill.to_dict()

    def delete_skill(self, skill_id: str) -> bool:
        """Delete a skill."""
        skill_dir = SKILLS_DIR / skill_id
        if skill_dir.exists():
            import shutil
            shutil.rmtree(skill_dir)
            self._skills_cache.pop(skill_id, None)
            return True
        return False

    def rate_skill(self, skill_id: str, rating: float) -> bool:
        """Rate a skill (0.0 - 5.0)."""
        skill = self._skills_cache.get(skill_id) or Skill.load(skill_id)
        if skill:
            skill.rating = max(0.0, min(5.0, rating))
            skill.save()
            return True
        return False

    def get_skill_content(self, skill_id: str) -> Optional[str]:
        """Get the markdown content of a skill."""
        skill_dir = SKILLS_DIR / skill_id
        md_path = skill_dir / "SKILL.md"
        if md_path.exists():
            with open(md_path, 'r', encoding='utf-8') as f:
                return f.read()
        return None

    def auto_learn_from_session(self, session_messages: List[Dict]) -> Optional[Dict[str, Any]]:
        """Analyze session messages and potentially create a new skill."""
        # Simple heuristic: if the user asks to "remember this" or "save as skill"
        for msg in reversed(session_messages):
            if msg.get("role") == "user":
                content = msg.get("content", "").lower()
                if any(trigger in content for trigger in ["save as skill", "learn this", "remember this pattern"]):
                    # Extract the context from previous messages
                    return {
                        "suggested": True,
                        "message": "Detected a skill learning opportunity. Use /learn <name> <description> to save this pattern."
                    }
        return None


# Built-in skills that ship with NexusMind
BUILTIN_SKILLS = [
    {
        "name": "Code Review",
        "description": "Perform thorough code review with best practices, security checks, and performance suggestions.",
        "content": """# Code Review Skill

## Checklist
1. **Correctness**: Does the code do what it's supposed to?
2. **Security**: Are there any vulnerabilities (injection, XSS, etc.)?
3. **Performance**: Are there obvious performance bottlenecks?
4. **Readability**: Is the code clear and well-documented?
5. **Testing**: Are there adequate tests?
6. **Error Handling**: Are edge cases properly handled?

## Process
1. Read and understand the code context
2. Check against the checklist above
3. Provide specific, actionable feedback
4. Suggest improvements with code examples""",
        "tags": ["code", "review", "quality"],
        "type": "builtin"
    },
    {
        "name": "Git Workflow",
        "description": "Manage git operations including commits, branches, PRs, and conflict resolution.",
        "content": """# Git Workflow Skill

## Best Practices
- Write clear, conventional commit messages
- Keep branches focused and short-lived
- Use feature branches for all changes
- Rebase vs merge based on team preferences

## Commit Message Format
```
type(scope): description

[optional body]
```

Types: feat, fix, docs, style, refactor, test, chore""",
        "tags": ["git", "workflow", "version-control"],
        "type": "builtin"
    },
    {
        "name": "Documentation Writer",
        "description": "Generate comprehensive documentation including README, API docs, and guides.",
        "content": """# Documentation Writer Skill

## Documentation Types
1. **README.md**: Project overview, installation, usage
2. **API Docs**: Endpoint descriptions, parameters, examples
3. **Guides**: Step-by-step tutorials
4. **CHANGELOG**: Version history and changes

## Principles
- Start with a clear overview
- Include code examples
- Keep language simple and direct
- Use consistent formatting""",
        "tags": ["documentation", "writing", "technical"],
        "type": "builtin"
    }
]


def install_builtin_skills() -> None:
    """Install built-in skills on first run."""
    manager = SkillManager()
    for skill_data in BUILTIN_SKILLS:
        skill_id = skill_data["name"].lower().replace(" ", "-")
        if not manager.get_skill(skill_id):
            manager.learn_skill(
                name=skill_data["name"],
                description=skill_data["description"],
                content=skill_data["content"],
                tags=skill_data["tags"]
            )
