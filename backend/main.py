"""
Point d'entrée de l'application IPTV Web Player (backend).
- Crée l'app FastAPI
- Configure CORS (réseau local / VPN)
- Enregistre les exception handlers globaux
- Monte les routers (inclus au fur et à mesure des epics)
- Initialise la base SQLite au démarrage (lifespan)
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from utils.errors import (
    AppError,
    app_error_handler,
    unhandled_error_handler,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Cycle de vie de l'app.
    Au démarrage : initialise la base SQLite (tables si absentes).
    NB : init_db sera fourni par STORY-01-04. Import tardif pour éviter
    un crash tant que le module n'existe pas encore.
    """
    try:
        from db.database import init_db
        init_db()
    except ImportError:
        # STORY-01-04 pas encore implémentée — l'app démarre quand même.
        pass
    yield
    # (pas de teardown particulier : SQLite se ferme par connexion)


app = FastAPI(
    title="IPTV Web Player API",
    version="0.1.0",
    description="Backend FastAPI — agrégateur IPTV Xtream pour Raspberry Pi 4",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# --- CORS -------------------------------------------------------------------
# Accès local / VPN : on autorise les origines du réseau privé.
# En prod conteneurisée, le frontend passe par nginx (même origine),
# mais ceci couvre l'accès direct en dev et les IP locales variées.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3})(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Exception handlers globaux (archi §9) ----------------------------------
app.add_exception_handler(AppError, app_error_handler)


# RequestValidationError → on le reformate dans notre schéma E008
async def validation_error_handler(request, exc: RequestValidationError):
    from utils.errors import _error_payload
    from utils.logger import get_logger
    get_logger("error").warning("validation_error", extra={"context": {
        "path": request.url.path,
        "errors": exc.errors(),
    }})
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=422,
        content=_error_payload("E008", "Données de requête invalides",
                               {"details": exc.errors()}),
    )

app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(Exception, unhandled_error_handler)


# --- Routers ----------------------------------------------------------------
# Inclus progressivement au fil des epics. Chaque router est préfixé /api.
# Exemple (à activer dans les stories correspondantes) :
#   from routers import auth, sources, proxy, live, movies, series
#   app.include_router(auth.router,    prefix="/api/auth",     tags=["auth"])
#   app.include_router(sources.router, prefix="/api/sources",  tags=["sources"])


# --- Health check (STORY-17-03) ---------------------------------------------
@app.get("/api/health", tags=["system"])
async def health():
    """
    Vérifie que l'app répond. Utilisé par le healthcheck Docker.
    Le nombre de sources sera ajouté quand la couche DB sera dispo.
    """
    sources_count = None
    try:
        from db.database import get_db
        with get_db() as db:
            row = db.execute("SELECT COUNT(*) AS n FROM sources").fetchone()
            sources_count = row["n"] if row else 0
    except Exception:
        # DB pas encore prête (avant STORY-01-03/04) — non bloquant.
        pass

    return {
        "status": "ok",
        "version": app.version,
        "sources_configured": sources_count,
    }
# backend/main.py — extrait lifespan (confirmation du câblage)
from contextlib import asynccontextmanager
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    from db.database import init_db
    init_db()  # crée data/ + exécute 001_initial.sql (idempotent)

    try:
        from utils.logger import get_logger
        get_logger("startup").info("app_started")
    except Exception:
        pass

    yield
    # --- Shutdown --- (rien à fermer : connexions par-requête)
