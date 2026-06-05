"""Configuration management for meto using Pydantic Settings."""

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings configurable via environment variables and .env file.

    Environment variables must be prefixed with METO_.
    Example: METO_LLM_API_KEY=your_api_key
    """

    model_config = SettingsConfigDict(  # pyright: ignore[reportUnannotatedClassAttribute]
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="METO_",
        case_sensitive=False,
        extra="ignore",
    )

    LLM_API_KEY: str = Field(
        default="",
        description="API key for LiteLLM proxy",
    )

    LLM_BASE_URL: str = Field(
        default="http://localhost:4444",
        description="Base URL for LiteLLM proxy",
    )

    DEFAULT_MODEL: str = Field(
        default="gpt-4.1",
        description="Default model name to use with LiteLLM",
    )

    MODEL_CONTEXT_WINDOWS: dict[str, int] = Field(
        default={
            "gpt-4.1": 128000,
            "gpt-4o": 128000,
            "gpt-4o-mini": 128000,
            "claude-sonnet-4": 200000,
            "glm-4.5-air": 128000,
            "glm-4.5-airx": 128000,
            "glm-4.7": 200000,
            "glm-4.7-flash": 200000,
            "glm-5": 200000,
            "glm-5.1": 200000,
        },
        description="Context window sizes per model.",
    )

    # --- Agent loop tuning ---

    MAIN_AGENT_MAX_TURNS: int = Field(
        default=100,
        description="Maximum iterations for main agent per prompt.",
    )

    SUBAGENT_MAX_TURNS: int = Field(
        default=25,
        description="Maximum iterations for subagents per task.",
    )

    TOOL_TIMEOUT_SECONDS: int = Field(
        default=300,
        description="Timeout (seconds) for shell tool execution.",
    )

    MAX_TOOL_OUTPUT_CHARS: int = Field(
        default=50000,
        description="Maximum characters captured from tool result.",
    )

    # --- Directories ---

    SESSION_DIR: Path = Field(
        default=Path.home() / ".minimeto" / "sessions",
        description="Directory to store session files.",
    )

    # --- Resources (defaults in package) ---

    DEFAULT_RESOURCES_DIR: Path = Field(
        default=Path(__file__).parent / "resources",
        description="Directory for default package agents/skills/rules.",
    )

    # --- Project overrides (in current working directory) ---

    AGENTS_DIR: Path = Field(
        default=Path.cwd() / ".meto" / "agents",
        description="Directory for project-specific agent files.",
    )

    SKILLS_DIR: Path = Field(
        default=Path.cwd() / ".meto" / "skills",
        description="Directory for project-specific skill directories.",
    )

    RULES_DIR: Path = Field(
        default=Path.cwd() / ".meto" / "rules",
        description="Directory for project-specific rule configuration files.",
    )

    # --- Agent Features ---

    AGENT_FEATURES: list[str] = Field(
        default=["agentsmd", "todo_manager", "subagents", "skills", "mcp", "rules", "workflows"],
        description="Enabled agent features: agentsmd, subagents, skills, todo_manager, mcp, rules, workflows",
    )

    INCLUDE_REGISTRY_IN_ALL_TOOLS: bool = Field(
        default=False,
        description="Include registry tools (MCP, runtime) when agent has access to all tools (*).",
    )

    # --- Security ---

    PERMISSIONS_ENABLED: bool = Field(
        default=True,
        description="Enable permission checks for sensitive operations (shell, fetch, file access outside CWD).",
    )

    # --- Dangerous Command Protection (bypasses yolo mode) ---

    DANGEROUS_COMMAND_ENABLED: bool = Field(
        default=True,
        description="Enable LLM-based dangerous command detection. Always active even in yolo mode.",
    )

    DANGEROUS_COMMAND_MODEL: str = Field(
        default="gpt-4o-mini",
        description="Model to use for dangerous command analysis.",
    )

    DANGEROUS_COMMAND_TIMEOUT: int = Field(
        default=10,
        description="Timeout (seconds) for LLM command analysis.",
    )

    DANGEROUS_COMMAND_MAX_LENGTH: int = Field(
        default=10000,
        description="Maximum command length to analyze. Longer commands use fallback behavior.",
    )

    DANGEROUS_COMMAND_ALLOWLIST: list[str] = Field(
        default=[],
        description="List of command patterns to always allow (substring match).",
    )

    DANGEROUS_COMMAND_FALLBACK: str = Field(
        default="block",
        description="Behavior when LLM analysis fails: 'block' (safe) or 'allow' (permissive).",
    )

    # --- Session Compaction ---

    COMPACT_SUMMARY_MODEL: str = Field(
        default="gpt-4o-mini",
        description="Model to use for generating /compact summaries.",
    )

    COMPACT_SUMMARY_MAX_CHARS: int = Field(
        default=15000,
        description="Max characters of history to send for summarization.",
    )

    # --- Command History ---

    HISTORY_FILE: Path = Field(
        default=Path.home() / ".minimeto" / "history",
        description="Path to persistent command history file.",
    )

    HISTORY_MAX_SIZE: int = Field(
        default=10000,
        description="Maximum number of commands to retain in history.",
    )

    HISTORY_EXCLUDE_PATTERNS: list[str] = Field(
        default=[
            # API keys and tokens
            r"(?i)(api[_-]?key|token|secret|password)\s*[=:]\s*\S+",
            r"sk-[a-zA-Z0-9-]{20,}",  # OpenAI-style keys
            r"xox[baprs]-[a-zA-Z0-9-]+",  # Slack tokens
            # Connection strings
            r"(?i)(postgres|mysql|mongodb)://[^\s]+",
            # Base64-encoded secrets (heuristic)
            r"(?i)(secret|token|key)\s*[=:]\s*[A-Za-z0-9+/]{40,}={0,2}",
        ],
        description="Regex patterns to exclude from history (sensitive data).",
    )

    HISTORY_ENABLED: bool = Field(
        default=True,
        description="Enable persistent command history.",
    )

    # --- Logging ---

    LOG_DIR: Path = Field(
        default=Path.home() / ".minimeto" / "logs",
        description="Directory for agent reasoning trace logs.",
    )

    # --- Diff Display ---

    DIFF_ENABLED: bool = Field(
        default=True,
        description="Enable unified diff output when creating or updating files. "
        "Provides visual feedback of changes in the agent's response.",
    )

    DIFF_MAX_LINES: int = Field(
        default=100,
        description="Maximum number of lines to display in a single diff. "
        "Diffs exceeding this limit will be truncated to prevent context overflow.",
    )

    DIFF_CONTEXT_LINES: int = Field(
        default=3,
        description="Number of context lines to show around each change in a unified diff. "
        "Helps understand the location of changes within the file.",
    )

    DIFF_MAX_FILE_SIZE: int = Field(
        default=100_000,
        description="Maximum file size in bytes for which to generate a diff. "
        "For files larger than this, only a summary (size change) is shown to avoid performance issues.",
    )

    # --- Validators ---

    @field_validator("AGENT_FEATURES")
    @classmethod
    def validate_features(cls, v: list[str]) -> list[str]:
        """Validate that all enabled features are supported."""
        allowed = {
            "agentsmd",
            "subagents",
            "skills",
            "todo_manager",
            "mcp",
            "rules",
            "autopilot",
            "workflows",
        }
        invalid = set(v) - allowed
        if invalid:
            raise ValueError(f"Unsupported features: {', '.join(invalid)}")
        return v

    @field_validator("SESSION_DIR", "LOG_DIR", "AGENTS_DIR", "SKILLS_DIR", "RULES_DIR")
    @classmethod
    def ensure_dir_exists(cls, v: Path) -> Path:
        """Ensure the directory exists, expanding user paths."""
        expanded = v.expanduser()
        expanded.mkdir(parents=True, exist_ok=True)
        return expanded

    @field_validator("HISTORY_FILE")
    @classmethod
    def ensure_history_dir(cls, v: Path) -> Path:
        """Ensure the parent directory of the history file exists, expanding user paths."""
        expanded = v.expanduser()
        expanded.parent.mkdir(parents=True, exist_ok=True)
        return expanded


# Global settings instance
settings = Settings()
