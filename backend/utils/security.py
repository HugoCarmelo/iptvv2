"""
Socle cryptographique de l'application.

Trois responsabilités :
  1. PIN     → bcrypt (hash + verify)         — stocké dans users.pin_hash
  2. Secrets → Fernet/AES-256 (encrypt/decrypt) — credentials Xtream chiffrés
  3. Session → JWT HS256 (encode + decode)     — token d'auth, TTL configurable

Règles de sécurité (archi §6) :
  - Le PIN n'est JAMAIS stocké/loggé en clair.
  - Les credentials Xtream sont chiffrés au repos (username_enc/password_enc).
  - Le JWT est signé avec SECRET_KEY ; toute altération → rejet.

Import : `from utils.security import hash_pin, verify_pin, encrypt, decrypt,
          create_token, decode_token`
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken

from config import settings


# =============================================================================
# 1. PIN — bcrypt
# =============================================================================
def hash_pin(pin: str) -> str:
    """
    Hash un PIN avec bcrypt (salt aléatoire intégré au hash).
    Retourne une string stockable telle quelle dans users.pin_hash.
    """
    pin_bytes = pin.encode("utf-8")
    salt = bcrypt.gensalt()  # cost=12 par défaut, OK pour RPi 4
    return bcrypt.hashpw(pin_bytes, salt).decode("utf-8")


def verify_pin(pin: str, pin_hash: str) -> bool:
    """
    Vérifie un PIN candidat contre le hash bcrypt stocké.
    Comparaison à temps constant (gérée par bcrypt) → anti-timing.
    Ne lève jamais : retourne False si le hash est corrompu.
    """
    try:
        return bcrypt.checkpw(pin.encode("utf-8"), pin_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# =============================================================================
# 2. SECRETS — Fernet (AES-256)
# =============================================================================
def _fernet() -> Fernet:
    """
    Instancie Fernet depuis ENCRYPTION_KEY (validée au boot par config.py).
    Clé = chaîne urlsafe base64 32 bytes (Fernet.generate_key()).
    """
    return Fernet(settings.ENCRYPTION_KEY.encode("utf-8"))


def encrypt(plaintext: str) -> str:
    """
    Chiffre une valeur sensible (username/password Xtream).
    Retourne un token Fernet (string) stockable en base.
    """
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt(token: str) -> str:
    """
    Déchiffre une valeur chiffrée par encrypt().
    Lève ValueError si le token est invalide/corrompu (clé changée, etc.).
    """
    try:
        return _fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError(
            "Déchiffrement impossible : token corrompu ou ENCRYPTION_KEY modifiée."
        ) from exc


# =============================================================================
# 3. SESSION — JWT HS256
# =============================================================================
def create_token(user_id: int, jti: str) -> tuple[str, datetime]:
    """
    Crée un JWT de session signé HS256.

    Args:
        user_id : identifiant de l'utilisateur (claim `sub`).
        jti     : identifiant unique du token (UUID v4) — relié à sessions.token
                  pour permettre la révocation (logout) côté base.

    Returns:
        (token, expires_at) — expires_at en UTC, à persister dans `sessions`.
    """
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=settings.SESSION_TTL_HOURS)
    payload = {
        "sub": str(user_id),   # subject = user id
        "jti": jti,            # JWT ID = handle de révocation
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    return token, expires_at


def decode_token(token: str) -> dict:
    """
    Décode et valide un JWT de session.
    Vérifie signature + expiration (exp).

    Returns:
        Le payload (dict) avec `sub`, `jti`, `iat`, `exp`.

    Raises:
        ValueError si le token est expiré, altéré ou invalide.
        → Le router traduira en 401 (SESSION_EXPIRED / PIN_INVALID).
    """
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.ExpiredSignatureError as exc:
        raise ValueError("Session expirée.") from exc
    except jwt.InvalidTokenError as exc:
        raise ValueError("Token invalide.") from exc
