"""Local settings. Never expose the configuration object in API responses."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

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

    @property
    def data_root(self) -> Path:
        root = self.obs_data_root.expanduser()
        return root if root.is_absolute() else PROJECT_ROOT / root


@lru_cache
def get_settings() -> Settings:
    return Settings()
