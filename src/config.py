"""Configuration, pricing estimates, and safety limits."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "invoices.db"
POLICY_DIR = DATA_DIR / "policies"
LOG_DIR = PROJECT_ROOT / "logs" / "runs"
REPORTS_DIR = PROJECT_ROOT / "reports"
EVAL_TASKS_PATH = PROJECT_ROOT / "eval" / "tasks.json"

# Hard per-run caps
MAX_STEPS = 8
MAX_COST_USD = 0.15

# Auto-approval policy threshold (still requires human confirmation before irreversible action)
HIGH_VALUE_THRESHOLD_USD = 10000.0

# Estimated pricing per 1M tokens (USD) for budget tracking.
# Free local / free-tier providers are priced conservatively at $0.00 or low nominal rates
# so the cost cap can still be tested accurately.
PRICING_PER_1M_TOKENS: dict[str, tuple[float, float]] = {
    "mock": (0.0, 0.0),
    "ollama": (0.0, 0.0),
    "openrouter:free": (0.0, 0.0),
    "groq:free": (0.0, 0.0),
    "gemini:free": (0.0, 0.0),
    # Conservative paid/metered fallback estimates for cap testing
    "paid:default": (0.50, 1.50),
}

# Irreversible tools that must ALWAYS pass the confirmation gate inside code
IRREVERSIBLE_TOOLS = frozenset({"approve_payment", "send_vendor_email"})


@dataclass(frozen=True)
class ProviderConfig:
    provider: str
    model: str
    base_url: str | None = None
    api_key_env: str | None = None


DEFAULT_PROVIDERS: dict[str, ProviderConfig] = {
    "mock": ProviderConfig(provider="mock", model="deterministic-local-v1"),
    "ollama": ProviderConfig(
        provider="ollama",
        model="qwen2.5:7b-instruct",
        base_url="http://localhost:11434/v1",
        api_key_env=None,
    ),
    "openrouter": ProviderConfig(
        provider="openrouter",
        model="prime-intellect/intellect-4:free",
        base_url="https://openrouter.ai/api/v1",
        api_key_env="OPENROUTER_API_KEY",
    ),
    "groq": ProviderConfig(
        provider="groq",
        model="llama-3.3-70b-versatile",
        base_url="https://api.groq.com/openai/v1",
        api_key_env="GROQ_API_KEY",
    ),
    "gemini": ProviderConfig(
        provider="gemini",
        model="gemini-2.5-flash",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        api_key_env="GEMINI_API_KEY",
    ),
}
