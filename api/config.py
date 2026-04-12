"""
NexusMind - Configuration Management
Auto-discovers settings, manages profiles, and handles LLM provider configuration.
"""

import os
import json
import yaml
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

# Default paths
CONFIG_DIR = Path.home() / ".nexusmind"
DATA_DIR = CONFIG_DIR / "data"
SESSIONS_DIR = DATA_DIR / "sessions"
MEMORY_DIR = DATA_DIR / "memory"
SKILLS_DIR = DATA_DIR / "skills"
WORKSPACE_DIR = DATA_DIR / "workspace"

DEFAULT_CONFIG = {
    "version": "1.0.0",
    "server": {
        "host": "127.0.0.1",
        "port": 8420,
        "debug": False
    },
    "llm": {
        "default_provider": "openai",
        "default_model": "gpt-4",
        "temperature": 0.7,
        "max_tokens": 4096,
        "providers": {
            "openai": {
                "api_key": "",
                "base_url": "https://api.openai.com/v1",
                "models": ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo"]
            },
            "anthropic": {
                "api_key": "",
                "base_url": "https://api.anthropic.com",
                "models": ["claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"]
            },
            "ollama": {
                "api_key": "",
                "base_url": "http://localhost:11434",
                "models": ["llama3", "mistral", "codellama"]
            }
        }
    },
    "agents": {
        "max_concurrent": 3,
        "timeout": 300,
        "auto_save": True,
        "memory_enabled": True
    },
    "security": {
        "password": "",
        "cors_origins": ["*"],
        "max_upload_size": 20971520  # 20MB
    },
    "ui": {
        "theme": "dark",
        "language": "en",
        "show_thinking": True,
        "show_tool_calls": True
    }
}


class Config:
    """Main configuration manager for NexusMind."""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = Path(config_path) if config_path else CONFIG_DIR / "config.yaml"
        self._config: Dict[str, Any] = {}
        self._profiles: Dict[str, Dict[str, Any]] = {}
        self._active_profile: str = "default"
        self.load()

    def load(self) -> None:
        """Load configuration from file, creating defaults if needed."""
        # Ensure directories exist
        for d in [CONFIG_DIR, DATA_DIR, SESSIONS_DIR, MEMORY_DIR, SKILLS_DIR, WORKSPACE_DIR]:
            d.mkdir(parents=True, exist_ok=True)

        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = DEFAULT_CONFIG.copy()
            self.save()

        # Load profiles
        profiles_dir = CONFIG_DIR / "profiles"
        if profiles_dir.exists():
            for p in profiles_dir.glob("*.yaml"):
                name = p.stem
                with open(p, 'r') as f:
                    self._profiles[name] = yaml.safe_load(f) or {}

    def save(self) -> None:
        """Save current configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            yaml.dump(self._config, f, default_flow_style=False, sort_keys=False)

    def get(self, key: str, default: Any = None) -> Any:
        """Get a config value by dot-notation key."""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """Set a config value by dot-notation key."""
        keys = key.split('.')
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self.save()

    @property
    def server_host(self) -> str:
        return self.get("server.host", "127.0.0.1")

    @property
    def server_port(self) -> int:
        return self.get("server.port", 8420)

    @property
    def default_provider(self) -> str:
        return self.get("llm.default_provider", "openai")

    @property
    def default_model(self) -> str:
        return self.get("llm.default_model", "gpt-4")

    @property
    def providers(self) -> Dict[str, Any]:
        return self.get("llm.providers", {})

    def get_provider_config(self, provider: Optional[str] = None) -> Dict[str, Any]:
        """Get configuration for a specific LLM provider."""
        name = provider or self.default_provider
        return self.providers.get(name, {})

    def get_api_key(self, provider: Optional[str] = None) -> str:
        """Get API key for a provider, checking environment variables."""
        name = provider or self.default_provider
        env_map = {
            "openai": "OPENAI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "google": "GOOGLE_API_KEY",
            "deepseek": "DEEPSEEK_API_KEY"
        }
        config_key = self.get_provider_config(name).get("api_key", "")
        env_key = os.environ.get(env_map.get(name, f"{name.upper()}_API_KEY"), "")
        return env_key or config_key

    def get_available_models(self, provider: Optional[str] = None) -> List[str]:
        """Get available models for a provider."""
        config = self.get_provider_config(provider)
        return config.get("models", [])

    @property
    def theme(self) -> str:
        return self.get("ui.theme", "dark")

    @property
    def language(self) -> str:
        return self.get("ui.language", "en")

    def to_dict(self) -> Dict[str, Any]:
        """Export config as dictionary (with sensitive data masked)."""
        export = json.loads(json.dumps(self._config))
        # Mask API keys
        providers = export.get("llm", {}).get("providers", {})
        for name, config in providers.items():
            if config.get("api_key"):
                key = config["api_key"]
                config["api_key"] = key[:8] + "..." + key[-4:] if len(key) > 12 else "***"
        return export


# Global config instance
config = Config()
