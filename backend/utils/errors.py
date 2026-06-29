"""
Codes d'erreur standardisés + exception handlers globaux.
Conforme à l'archi §9 : 1 type d'erreur = 1 code stable (E0xx).
Toutes les réponses d'erreur suivent le même schéma JSON.
"""
from fastapi import Request
from fastapi.responses import JSONResponse


# --- Catalogue des erreurs (archi §9) ---------------------------------------
ERRORS = {
    "SOURCE_UNREACHABLE":   {"code": "E001", "status": 503},
    "INVALID_CREDENTIALS":  {"code": "E002", "status": 401},
    "STREAM_NOT_FOUND":     {"code": "E003", "status": 404},
    "PROXY_UPSTREAM_ERROR": {"code": "E004", "status": 502},
    "PIN_INVALID":          {"code": "E006", "status": 401},
    "SESSION_EXPIRED":      {"code": "E007", "status": 401},
    "VALIDATION_ERROR":     {"code": "E008", "status": 422},
    "NOT_FOUND":            {"code": "E009", "status": 404},
    "INTERNAL_ERROR":       {"code": "E500", "status": 500},
}


class AppError(Exception):
    """
    Exception applicative typée.
    Lève une erreur du catalogue avec un message FR optionnel + contexte.

    Usage :
        raise AppError("SOURCE_UNREACHABLE", "La source ne répond pas")
    """
    def __init__(self, key: str, message: str | None = None, context: dict | None = None):
        self.key = key
        self.entry = ERRORS.get(key, ERRORS["INTERNAL_ERROR"])
        self.message = message or key
        self.context = context or {}
        super().__init__(self.message)

    @property
    def code(self) -> str:
        return self.entry["code"]

    @property
    def status(self) -> int:
        return self.entry["status"]


def _error_payload(code: str, message: str, context: dict | None = None) -> dict:
    """Schéma JSON unique pour toutes les erreurs."""
    payload = {"error": {"code": code, "message": message}}
    if context:
        payload["error"]["context"] = context
    return payload


# --- Handlers (enregistrés dans main.py) ------------------------------------
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """Gère les AppError typées → réponse JSON standardisée."""
    from utils.logger import get_logger  # import tardif (évite cycle au boot)
    logger = get_logger("error")
    log = logger.warning if exc.status < 500 else logger.error
    log("app_error", extra={"context": {
        "code": exc.code, "key": exc.key,
        "path": request.url.path, **exc.context,
    }})
    return JSONResponse(
        status_code=exc.status,
        content=_error_payload(exc.code, exc.message, exc.context or None),
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Filet de sécurité : toute exception non prévue → E500 propre (jamais de stacktrace exposée)."""
    from utils.logger import get_logger
    logger = get_logger("error")
    logger.error("unhandled_exception", extra={"context": {
        "path": request.url.path,
        "type": type(exc).__name__,
        "detail": str(exc),
    }})
    return JSONResponse(
        status_code=500,
        content=_error_payload("E500", "Erreur interne du serveur"),
    )
