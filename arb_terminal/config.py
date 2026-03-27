from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """
    Central configuration for the Arb Terminal.
    All values are loaded from the .env file automatically.
    If a required value is missing, the app will crash on startup
    with a clear error message — this is intentional.
    """

    model_config = SettingsConfigDict(
        env_file=".env",          # tells Pydantic where to find our secrets
        env_file_encoding="utf-8",
        case_sensitive=False,     # ANTHROPIC_API_KEY and anthropic_api_key both work
        extra="ignore",           # ignore any extra vars in .env we don't define here
    )

    # ── LLM ───────────────────────────────────────────────────────────────────
    openai_api_key: str = Field(..., description="OpenAI API key")
    # The ... means "required" — app won't start without this

    # ── Platform API keys ─────────────────────────────────────────────────────
    polymarket_api_key: str = Field(default="", description="Polymarket CLOB API key")
    kalshi_api_key: str = Field(default="", description="Kalshi API key")
    # default="" means optional for now — we'll fill these in later

    # ── Databases ─────────────────────────────────────────────────────────────
    redis_url: str = Field(default="redis://localhost:6379")
    database_url: str = Field(default="postgresql+asyncpg://user:pass@localhost/arb_terminal")

    # ── Arb thresholds ────────────────────────────────────────────────────────
    min_spread_threshold: float = Field(default=0.008, description="Minimum net spread (0.8%)")
    min_aroi_threshold: float = Field(default=0.12, description="Minimum annualized ROI (12%)")
    max_position_usd: float = Field(default=500.0, description="Max stake per position in USD")

    # ── Matching engine ───────────────────────────────────────────────────────
    fuzzy_match_threshold: float = Field(default=88.0, description="RapidFuzz minimum score")
    semantic_match_threshold: float = Field(default=0.82, description="Cosine similarity minimum")
    max_expiry_delta_hours: int = Field(default=48, description="Max hours between expiries")

    # ── LLM validation ────────────────────────────────────────────────────────
    llm_model: str = Field(default="openai-3.5-turbo", description="AI model to use")
    llm_confidence_threshold: float = Field(default=0.85, description="Minimum LLM confidence")
    llm_max_retries: int = Field(default=3, description="Max retries on LLM API failure")

    # ── Runtime ───────────────────────────────────────────────────────────────
    max_quote_age_ms: int = Field(default=800, description="Reject quotes older than this")
    log_level: str = Field(default="INFO")
    execution_enabled: bool = Field(default=False, description="Phase 2 only — keep False for now")


# This creates ONE instance that the whole app shares
# Any module can do: from arb_terminal.config import settings
settings = Settings()