"""
Praeco Application Configuration
Reads from environment variables / .env file
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Core API Keys (all optional — demo mode if blank)
    ANTHROPIC_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    CIRCLE_API_KEY: str = ""
    SERPER_API_KEY: str = ""

    # Blockchain
    ARC_RPC_URL: str = "https://arc-testnet-rpc.thecanteenapp.com"
    ARC_NETWORK: str = "testnet"
    AGENT_WALLET_ID: str = ""
    AGENT_WALLET_ADDRESS: str = ""

    # Database — must use async driver prefix
    DATABASE_URL: str = "sqlite+aiosqlite:///./praeco.db"

    # Redis (optional — falls back to in-memory cache if blank)
    REDIS_URL: Optional[str] = None

    # Application defaults
    DEFAULT_QUERY_BUDGET: float = 0.01
    DEFAULT_CITATION_FEE: float = 0.001
    LLM_MODEL: str = "claude-sonnet-4-6"
    FRONTEND_URL: str = "http://localhost:3000"
    ENVIRONMENT: str = "development"

    # Logging
    LOG_LEVEL: str = "INFO"

    # Circle API base URL
    CIRCLE_BASE_URL: str = "https://api.circle.com/v1"

    model_config = {"env_file": ".env", "case_sensitive": True, "extra": "ignore"}

    def model_post_init(self, __context):
        """Auto-fix DATABASE_URL to use async driver."""
        # Convert sqlite:// -> sqlite+aiosqlite://
        if (
            self.DATABASE_URL.startswith("sqlite://")
            and "+aiosqlite" not in self.DATABASE_URL
        ):
            object.__setattr__(
                self,
                "DATABASE_URL",
                self.DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://", 1),
            )
        # Convert postgresql:// -> postgresql+asyncpg://
        if (
            self.DATABASE_URL.startswith("postgresql://")
            and "+asyncpg" not in self.DATABASE_URL
        ):
            object.__setattr__(
                self,
                "DATABASE_URL",
                self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1),
            )


settings = Settings()
