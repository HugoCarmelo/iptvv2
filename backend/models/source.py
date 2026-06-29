"""
Modèles source Xtream.
⚠️ SÉCURITÉ : les credentials (username/password Xtream) ne sortent JAMAIS.
   - SourceCreate : entrée avec credentials en clair (chiffrés ensuite)
   - SourceOut    : sortie SANS credentials
"""

from pydantic import BaseModel, Field, field_validator


# --- Entrée ---
class SourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    server_url: str = Field(min_length=1, description="URL base Xtream (http://host:port)")
    username: str = Field(min_length=1, description="Username Xtream (sera chiffré)")
    password: str = Field(min_length=1, description="Password Xtream (sera chiffré)")

    @field_validator("server_url")
    @classmethod
    def strip_trailing_slash(cls, v: str) -> str:
        v = v.strip().rstrip("/")
        if not v.startswith(("http://", "https://")):
            raise ValueError("server_url doit commencer par http:// ou https://")
        return v


class SourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    is_active: bool | None = None


# --- Sortie (credentials MASQUÉS) ---
class SourceOut(BaseModel):
    id: int
    name: str
    server_url: str
    is_active: bool
    created_at: str
    # ❌ username_enc / password_enc : JAMAIS exposés


class SourceStatus(BaseModel):
    """Résultat d'un test de connexion source."""
    id: int
    name: str
    reachable: bool
    message: str
