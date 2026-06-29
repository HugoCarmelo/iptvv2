"""
Modèles de contenu Xtream normalisés (Live / Movies / Series).
Posters = URLs directes (Option A — pas de stockage local, contrainte RPi).
"""

from pydantic import BaseModel


# -----------------------------------------------------------------------------
# Catégories (commun aux 3 types)
# -----------------------------------------------------------------------------
class Category(BaseModel):
    category_id: str
    category_name: str


# -----------------------------------------------------------------------------
# Live TV
# -----------------------------------------------------------------------------
class Channel(BaseModel):
    stream_id: int
    name: str
    logo: str | None = None           # URL directe
    category_id: str | None = None
    epg_channel_id: str | None = None


# -----------------------------------------------------------------------------
# Films
# -----------------------------------------------------------------------------
class Movie(BaseModel):
    stream_id: int
    name: str
    poster: str | None = None         # URL directe
    category_id: str | None = None
    rating: float | None = None
    year: str | None = None
    container_extension: str | None = None    # mp4, mkv... (→ décide proxy/remux)


class MovieDetail(Movie):
    plot: str | None = None
    duration: str | None = None
    genre: str | None = None
    cast: str | None = None
    director: str | None = None


# -----------------------------------------------------------------------------
# Séries
# -----------------------------------------------------------------------------
class Series(BaseModel):
    series_id: int
    name: str
    poster: str | None = None
    category_id: str | None = None
    rating: float | None = None
    year: str | None = None


class Episode(BaseModel):
    episode_id: int
    title: str
    season: int
    episode_num: int
    container_extension: str | None = None


class Season(BaseModel):
    season_number: int
    episodes: list[Episode]


class SeriesDetail(Series):
    plot: str | None = None
    cast: str | None = None
    director: str | None = None
    genre: str | None = None
    seasons: list[Season] = []
