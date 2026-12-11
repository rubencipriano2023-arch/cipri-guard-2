"""Configuração da aplicação.

Todos os valores podem ser alterados com variáveis de ambiente ou com um
ficheiro `.env` na pasta `backend/` (vê o `.env.example`).
"""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET_KEY = "dev-secret-key-change-me-0123456789abcdef"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="CIPRI_", extra="ignore")

    app_name: str = "CIPRI Guard"
    version: str = "0.2.0"
    environment: Literal["development", "test", "production"] = "development"

    # SQLite chega para desenvolvimento local; em Docker usamos PostgreSQL.
    database_url: str = "sqlite:///./cipri_guard.db"

    # Autenticação (JWT)
    secret_key: str = DEV_SECRET_KEY
    access_token_expire_minutes: int = 60
    jwt_algorithm: str = "HS256"

    # Origens autorizadas a chamar a API a partir do browser (frontend).
    cors_origins: list[str] = ["http://localhost:5173"]

    # Fontes de vulnerabilidades (módulo Produtos).
    # "live" consulta OSV, FIRST EPSS e CISA KEV na internet.
    # "demo" usa dados locais de demonstração (útil sem internet ou em apresentações).
    vuln_source: Literal["live", "demo"] = "live"
    osv_api_url: str = "https://api.osv.dev/v1"
    epss_api_url: str = "https://api.first.org/data/v1/epss"
    kev_feed_url: str = (
        "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    )
    http_timeout_seconds: float = 20.0

    @model_validator(mode="after")
    def _check_production_secret(self) -> "Settings":
        # Nunca arrancar em produção com a chave de desenvolvimento.
        if self.environment == "production" and (
            self.secret_key == DEV_SECRET_KEY or len(self.secret_key) < 32
        ):
            raise ValueError(
                "Em produção, define CIPRI_SECRET_KEY com pelo menos 32 caracteres aleatórios."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
