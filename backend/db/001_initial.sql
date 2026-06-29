-- =============================================================================
-- IPTV Web Player — Schéma initial SQLite
-- Exécuté UNE fois à l'installation (idempotent : IF NOT EXISTS).
-- SQL manuel (décision handoff) — pas d'ORM, pas de migration auto.
--
-- Conventions :
--   - PRAGMA foreign_keys activé à CHAQUE connexion (cf db/database.py).
--   - Timestamps en TEXT ISO-8601 UTC (CURRENT_TIMESTAMP).
--   - ON DELETE CASCADE : supprimer un user purge toutes ses données liées.
-- =============================================================================

-- --- PRAGMAs (perf RPi 4 + intégrité) ---------------------------------------
PRAGMA journal_mode = WAL;      -- lectures concurrentes pendant écriture (streaming)
PRAGMA foreign_keys = ON;       -- intégrité référentielle

-- =============================================================================
-- USERS — comptes locaux (1er user = admin)
-- =============================================================================
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT    NOT NULL UNIQUE,
    pin_hash    TEXT    NOT NULL,            -- bcrypt (jamais le PIN en clair)
    role        TEXT    NOT NULL DEFAULT 'user'
                        CHECK (role IN ('admin', 'user')),
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================================
-- SOURCES — credentials Xtream par utilisateur (chiffrés AES-256/Fernet)
-- =============================================================================
CREATE TABLE IF NOT EXISTS sources (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    name          TEXT    NOT NULL,          -- libellé affiché (ex: "Provider 1")
    server_url    TEXT    NOT NULL,          -- http://host:port (base API Xtream)
    username_enc  TEXT    NOT NULL,          -- username Xtream chiffré (Fernet)
    password_enc  TEXT    NOT NULL,          -- password Xtream chiffré (Fernet)
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_sources_user      ON sources(user_id);
CREATE INDEX IF NOT EXISTS idx_sources_user_active ON sources(user_id, is_active);

-- =============================================================================
-- METADATA_CACHE — cache des réponses Xtream (catégories, listes, détails)
-- Mutualisé par server_url (archi §cache) → cache_key inclut un hash de source.
-- =============================================================================
CREATE TABLE IF NOT EXISTS metadata_cache (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    cache_key   TEXT    NOT NULL UNIQUE,     -- ex: "live_cats:<srvhash>"
    data        TEXT    NOT NULL,            -- payload JSON sérialisé
    expires_at  TEXT    NOT NULL,            -- ISO-8601 UTC
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_metacache_expires ON metadata_cache(expires_at);

-- =============================================================================
-- SESSIONS — tokens de session (JWT côté client, miroir serveur ici)
-- Permet le logout/invalidation côté serveur (archi §auth).
-- =============================================================================
CREATE TABLE IF NOT EXISTS sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    token       TEXT    NOT NULL UNIQUE,     -- UUID v4 (révocable côté serveur)
    user_id     INTEGER NOT NULL,
    expires_at  TEXT    NOT NULL,            -- ISO-8601 UTC
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_sessions_token   ON sessions(token);
CREATE INDEX IF NOT EXISTS idx_sessions_expires ON sessions(expires_at);

-- =============================================================================
-- FAVORITES — favoris par utilisateur (live / movie / series)
-- =============================================================================
CREATE TABLE IF NOT EXISTS favorites (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    source_id   INTEGER NOT NULL,
    stream_id   TEXT    NOT NULL,            -- id du contenu côté Xtream
    type        TEXT    NOT NULL CHECK (type IN ('live', 'movie', 'series')),
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)   REFERENCES users(id)   ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE,
    UNIQUE (user_id, source_id, stream_id, type)   -- pas de doublon de favori
);
CREATE INDEX IF NOT EXISTS idx_favorites_user ON favorites(user_id);

-- =============================================================================
-- PLAYBACK_POSITIONS — reprise de lecture (films/séries/épisodes)
-- =============================================================================
CREATE TABLE IF NOT EXISTS playback_positions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL,
    source_id        INTEGER NOT NULL,
    stream_id        TEXT    NOT NULL,
    position_seconds INTEGER NOT NULL DEFAULT 0,
    duration_seconds INTEGER NOT NULL DEFAULT 0,
    updated_at       TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)   REFERENCES users(id)   ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE,
    UNIQUE (user_id, source_id, stream_id)         -- 1 position par contenu (UPSERT)
);
CREATE INDEX IF NOT EXISTS idx_playback_user ON playback_positions(user_id);

-- =============================================================================
-- SEARCH_CACHE — cache des recherches globales (Option B : filtre SQLite)
-- =============================================================================
CREATE TABLE IF NOT EXISTS search_cache (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    query        TEXT    NOT NULL,           -- terme recherché (normalisé)
    result_json  TEXT    NOT NULL,           -- résultats sérialisés
    source_id    INTEGER NOT NULL,
    expires_at   TEXT    NOT NULL,
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE,
    UNIQUE (query, source_id)
);
CREATE INDEX IF NOT EXISTS idx_searchcache_expires ON search_cache(expires_at);
