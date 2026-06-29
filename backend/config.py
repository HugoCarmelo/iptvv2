"""
Configuration centralisée de l'application.
Charge et valide les variables d'environnement via pydantic-settings.

Règle clé (archi §sécurité) :
  - SECRET_KEY et ENCRYPTION_KEY sont OBLIGATOIRES.
  - Démarrage refusé (ValueError) si elles manquent → pas de fallback dangereux.

Tous les autres paramètres ont des defaults adaptés au RPi 4.
Import unique : `from config import settings`
"""
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # ignore les variables non déclarées (ex: vars Docker)
    )

    # --- Sécurité (OBLIGATOIRES, pas de default) ----------------------------
    SECRET_KEY: str = Field(
        ...,
        min_length=32,
        description="Clé de signature des JWT de session (HS256).",
    )
    ENCRYPTION_KEY: str = Field(
        ...,
        description="Clé Fernet (AES-256) pour chiffrer les credentials Xtream.",
    )

    # --- Base de données ----------------------------------------------------
    DATABASE_PATH: str = Field(
        default="/app/data/iptv.db",
        description="Chemin du fichier SQLite (volume persistant en Docker).",
    )

    # --- Sessions -----------------------------------------------------------
    SESSION_TTL_HOURS: int = Field(
        default=24,
        ge=1,
        le=720,
        description="Durée de vie d'une session (heures). Défaut 24h.",
    )

    # --- Proxy / Streaming --------------------------------------------------
    MAX_CONCURRENT_STREAMS: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Streams simultanés max (contrainte RPi 4). 0 interdit.",
    )
    UPSTREAM_TIMEOUT_SECONDS: int = Field(
        default=20,
        ge=5,
        le=120,
        description="Timeout des requêtes vers les sources Xtream upstream.",
    )

    # --- FFmpeg (remux VOD MKV/AVI → fMP4, STORY-04-04) ---------------------
    FFMPEG_PATH: str = Field(
        default="/usr/bin/ffmpeg",
        description="Chemin du binaire ffmpeg dans le conteneur.",
    )

    # --- Pagination (contrainte perf RPi) -----------------------------------
    PAGE_SIZE: int = Field(
        default=50,
        ge=10,
        le=100,
        description="Items max par page (archi : pagination stricte 50).",
    )

    # --- Logging ------------------------------------------------------------
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Niveau de log : DEBUG, INFO, WARNING, ERROR.",
    )

    # --- Validators ---------------------------------------------------------
    @field_validator("SECRET_KEY")
    @classmethod
    def _check_secret_key(cls, v: str) -> str:
        if not v or v.strip() in {"", "changeme", "your-secret-key"}:
            raise ValueError(
                "SECRET_KEY manquante ou invalide. "
                "Générez-la : python3 -c \"import secrets; print(secrets.token_urlsafe(48))\""
            )
        return v

    @field_validator("ENCRYPTION_KEY")
    @classmethod
    def _check_encryption_key(cls, v: str) -> str:
        # Une clé Fernet valide = 32 bytes url-safe base64 → 44 chars.
        if not v or len(v) < 44:
            raise ValueError(
                "ENCRYPTION_KEY manquante ou invalide (clé Fernet attendue). "
                "Générez-la : python3 -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        return v

    @field_validator("LOG_LEVEL")
    @classmethod
    def _normalize_log_level(cls, v: str) -> str:
        v = v.upper().strip()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v not in allowed:
            raise ValueError(f"LOG_LEVEL invalide : {v}. Valeurs : {allowed}")
        return v

    # --- Helpers dérivés ----------------------------------------------------
    @property
    def database_dir(self) -> Path:
        """Dossier parent de la base — utile pour le créer au boot si absent."""
        return Path(self.DATABASE_PATH).parent


@lru_cache
def get_settings() -> Settings:
    """
    Singleton de configuration (mis en cache).
    Lève ValidationError (→ ValueError) au premier appel si une var
    obligatoire manque → l'app refuse de démarrer.
    """
    return Settings()


# Instance partagée importable directement : `from config import settings`
settings = get_settings()
