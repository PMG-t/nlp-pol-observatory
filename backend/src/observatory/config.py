"""Local settings. Never expose the configuration object in API responses."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import quote

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    obs_env: Literal["development", "test"] = "development"
    obs_data_root: Path = Path("./data")
    openai_api_key: SecretStr | None = None
    hf_token: SecretStr | None = None

    # Pinned dataset commits keep results reproducible; override explicitly to move snapshot.
    obs_core_repo: str = "NLP-POL/instagram-political-communication-it"
    obs_core_revision: str = "b3701dbf008428fd43ee5562b725335e40036409"
    obs_embeddings_repo: str = "NLP-POL/instagram-political-communication-it-embeddings"
    obs_embeddings_revision: str = "2474cadded9f0947803984b2fa5ef110e46f24db"
    obs_duckdb_memory_limit: str = "4GB"

    # Paid AI calls stop at this cumulative spend. 0 (default) disables them.
    obs_embedding_budget_usd: float = 0.0
    obs_embedding_model: str = "text-embedding-3-small"
    obs_embedding_dimensions: int = 1536
    # Official list price checked on 2026-12-25; update together with the model.
    obs_embedding_price_per_million: float = 0.02

    # Classification in the semantic lab has its own cumulative cap. 0 (default) disables it.
    obs_annotation_budget_usd: float = 0.0
    obs_annotation_model: str = "gpt-6-luna"
    # Official list prices per million tokens checked on 2026-12-25.
    obs_annotation_price_input: float = 0.10
    obs_annotation_price_cached_input: float = 0.01
    obs_annotation_price_cache_write: float = 0.125
    obs_annotation_price_output: float = 0.50

    # The AI analyst has its own cumulative cap. 0 (default) disables it.
    obs_analyst_budget_usd: float = 0.0
    obs_analyst_model: str = "gpt-6-luna"
    obs_analyst_price_input: float = 0.10
    obs_analyst_price_cached_input: float = 0.01
    obs_analyst_price_cache_write: float = 0.125
    obs_analyst_price_output: float = 0.50

    # Local registry of saved analyses (Docker Compose service). OBS_DATABASE_URL overrides.
    obs_database_url: SecretStr | None = None
    postgres_db: str = "observatory"
    postgres_user: str = "observatory"
    postgres_password: SecretStr = SecretStr("")
    postgres_port: int = 5433

    @property
    def database_url(self) -> str:
        if self.obs_database_url and self.obs_database_url.get_secret_value():
            return self.obs_database_url.get_secret_value()
        password = quote(self.postgres_password.get_secret_value(), safe="")
        return (
            f"postgresql+psycopg://{quote(self.postgres_user, safe='')}:{password}"
            f"@127.0.0.1:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def data_root(self) -> Path:
        root = self.obs_data_root.expanduser()
        return root if root.is_absolute() else PROJECT_ROOT / root


@lru_cache
def get_settings() -> Settings:
    return Settings()
