from typing import Literal
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # --- Environment selector ---
    environment: Literal["qa", "prod"] = "qa"

    # --- Maximo QA ---
    maximo_qa_base_url: str = ""
    maximo_qa_api_key: str = ""

    # --- Maximo Prod ---
    maximo_prod_base_url: str = ""
    maximo_prod_api_key: str = ""

    # --- AMFG ---
    amfg_base_url: str = ""
    amfg_api_key: str = ""

    # --- Behaviour ---
    dry_run: bool = True

    # Path to the SQLite state file. In k8s this should be on a PVC mount.
    state_db_path: str = "/data/state.db"

    log_level: str = "INFO"

    # Resolved at runtime — do not set these directly in .env
    maximo_base_url: str = ""
    maximo_api_key: str = ""

    @model_validator(mode="after")
    def resolve_maximo_credentials(self) -> "Settings":
        """Pick QA or PROD Maximo credentials based on ENVIRONMENT."""
        if self.environment == "qa":
            self.maximo_base_url = self.maximo_qa_base_url
            self.maximo_api_key = self.maximo_qa_api_key
        else:
            self.maximo_base_url = self.maximo_prod_base_url
            self.maximo_api_key = self.maximo_prod_api_key
        return self


settings = Settings()

