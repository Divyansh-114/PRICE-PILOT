from pathlib import Path
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env", extra="ignore", env_prefix="PILOT_", hide_input_in_errors=True,
    )

    environment: str = "local"
    database_url: str = Field(default=f"sqlite:///{(ROOT / 'runtime' / 'price-pilot-local.sqlite3').as_posix()}", repr=False)
    serverless: bool = False
    guest_only: bool = False
    assets_dir: Path = ROOT / "original_ml"
    origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
    secure_cookies: bool = False
    cross_site_cookies: bool = False
    session_hours: int = 72
    fair_percent: float = 7.0
    high_percent: float = 18.0
    dataset_updated: str | None = None
    price_adapter: str = ""
    price_model_sha256: str = ""
    explanation_adapter: str = ""
    forecast_adapter: str = ""
    damage_adapter: str = ""
    interval_adapter: str = ""
    recommendation_adapter: str = ""
    market_adapter: str = ""
    llm_adapter: str = ""
    llm_url: str = ""
    llm_key: str = Field(default="", repr=False)
    llm_model: str = ""
    mlflow_tracking_uri: str = ""
    rate_limit_enabled: bool = True

    def validate_runtime(self) -> None:
        if not (0 < self.fair_percent < self.high_percent) or self.session_hours < 1:
            raise ValueError("Invalid deal thresholds or session duration")
        if self.cross_site_cookies and not self.secure_cookies:
            raise ValueError("Cross-site cookies require HTTPS")
        if self.environment == "production":
            if not self.secure_cookies or not self.origins:
                raise ValueError("Production requires secure cookies and explicit origins")
            if not self.guest_only and not self.database_url.startswith(("postgresql://", "postgresql+psycopg://")):
                raise ValueError("Production accounts require PostgreSQL")
            if any(not origin.startswith("https://") or "*" in origin for origin in self.origins):
                raise ValueError("Production origins must be explicit HTTPS origins")


@lru_cache
def settings() -> Settings:
    return Settings()
