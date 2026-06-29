"""Modèles utilisateur — entrée (PIN brut) vs sortie (jamais de hash)."""

from typing import Literal
from pydantic import BaseModel, Field


# --- Entrée ---
class UserRegister(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    pin: str = Field(min_length=4, max_length=12, pattern=r"^\d+$",
                     description="PIN numérique 4 à 12 chiffres")


class UserLogin(BaseModel):
    user_id: int
    pin: str = Field(min_length=4, max_length=12, pattern=r"^\d+$")


# --- Sortie (JAMAIS de pin_hash) ---
class UserOut(BaseModel):
    id: int
    username: str
    role: Literal["admin", "user"]
    created_at: str


class UserProfile(BaseModel):
    """Profil léger pour l'écran de sélection (liste publique)."""
    id: int
    username: str
    role: Literal["admin", "user"]


# --- Sortie auth (login/register) ---
class AuthResponse(BaseModel):
    token: str
    expires_at: str
    user: UserOut
