"""
Couche d'accès SQLite — connexions, init au boot, dependency FastAPI.

Choix d'archi (contraintes RPi 4) :
  - sqlite3 natif (pas d'ORM, pas de pool lourd) — décision handoff.
  - 1 connexion par requête (ouverte/fermée via dependency) → simple & sûr.
  - PRAGMA foreign_keys ON sur CHAQUE connexion (obligatoire en SQLite).
  - WAL déjà posé par le script ; on garde busy_timeout pour la concurrence.

Import : `from db.database import get_db, init_db`
"""
import sqlite3
from pathlib import Path
from typing import Iterator

from config import settings


# --- Chemin du script SQL initial (même dossier que ce fichier) -------------
_SCHEMA_FILE = Path(__file__).parent / "001_initial.sql"


def _connect() -> sqlite3.Connection:
    """
    Ouvre une connexion SQLite configurée.
    - row_factory = Row : accès colonnes par nom (row["username"]).
    - foreign_keys = ON : intégrité référentielle (PAR connexion en SQLite).
    - busy_timeout : attend si la base est verrouillée (concurrence streaming).
    """
    conn = sqlite3.connect(
        settings.DATABASE_PATH,
        timeout=settings.UPSTREAM_TIMEOUT_SECONDS,  # cohérent avec le reste
        check_same_thread=False,  # FastAPI peut servir depuis plusieurs threads
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")  # 5s avant SQLITE_BUSY
    return conn


def init_db() -> None:
    """
    Initialise la base au démarrage de l'app.
    - Crée le dossier data/ si absent (volume Docker persistant).
    - Exécute 001_initial.sql (idempotent : IF NOT EXISTS partout).
    Appelé depuis le lifespan FastAPI (STORY-01-01 → branché ici).
    """
    # 1. Garantir l'existence du dossier parent (ex: /app/data)
    settings.database_dir.mkdir(parents=True, exist_ok=True)

    # 2. Exécuter le schéma (idempotent → safe à chaque boot)
    if not _SCHEMA_FILE.exists():
        raise FileNotFoundError(
            f"Script de schéma introuvable : {_SCHEMA_FILE}. "
            "Le fichier 001_initial.sql doit être présent dans backend/db/."
        )

    schema_sql = _SCHEMA_FILE.read_text(encoding="utf-8")
    conn = _connect()
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()

    # Log tardif (logger dispo en STORY-01-06)
    try:
        from utils.logger import get_logger
        get_logger("db").info(
            "db_initialized", extra={"context": {"path": settings.DATABASE_PATH}}
        )
    except Exception:
        pass  # le logging ne doit jamais bloquer le boot


def get_db() -> Iterator[sqlite3.Connection]:
    """
    Dependency FastAPI : fournit une connexion par requête, fermée à la fin.

    Usage dans un router :
        @router.get(...)
        def handler(db: sqlite3.Connection = Depends(get_db)):
            row = db.execute("SELECT ...").fetchone()

    Le commit est explicite côté appelant (write) ; en lecture, rien à commit.
    """
    conn = _connect()
    try:
        yield conn
    finally:
        conn.close()
