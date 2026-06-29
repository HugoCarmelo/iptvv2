"""Configuration centralisée et typée (pydantic-settings).

Charge le `.env`, valide les variables critiques au démarrage.
Lève une erreur explicite si une variable obligatoire est manquante.
"""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 🔐 Sécurité (obligatoires)
    SECRET_KEY: str
    ENCRYPTION_KEY: str
    JWT_TTL_HOURS: int = 24

    # 🌐 CORS
    CORS_ORIGINS: str = "http://localhost:5173"

    # 💾 Base de données
    DATABASE_PATH: str = "./data/iptv.db"

    # 🎬 FFmpeg / transcodage
    FFMPEG_PATH: str = "ffmpeg"
    CPU_WARNING_THRESHOLD: int = 85
    MAX_CONCURRENT_TRANSCODES: int = 1

    # 🗄️ Cache
    CACHE_TTL_SECONDS: int = 1800

    # 📊 Logging
    LOG_LEVEL: str = "INFO"

    # --- Validateurs ---

    @field_validator("SECRET_KEY")
    @classmethod
    def _secret_key_required(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError(
                "SECRET_KEY manquante. Générer avec : openssl rand -hex 32"
            )
        return v

    @field_validator("ENCRYPTION_KEY")
    @classmethod
    def _encryption_key_required(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError(
                "ENCRYPTION_KEY manquante. Générer avec : openssl rand -hex 32"
            )
        # AES-256 attend 32 octets. En hex => 64 caractères.
        if len(v.strip()) != 64:
            raise ValueError(
                "ENCRYPTION_KEY invalide : 64 caractères hex attendus "
                "(32 octets pour AES-256). Générer avec : openssl rand -hex 32"
            )
        return v

    # --- Helpers dérivés ---

    @property
    def cors_origins_list(self) -> list[str]:
        """CORS_ORIGINS (CSV) → liste nettoyée."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Singleton settings (mémoïsé). Lève ValidationError si var critique absente."""
    return Settings()
