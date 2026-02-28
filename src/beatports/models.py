from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ScrapedTrack:
    position: int
    artist: str
    title: str
    is_mashup: bool = False


@dataclass
class BeatportTrack:
    id: int
    name: str
    artists: list[str]
    mix_name: str = ""


@dataclass
class MatchResult:
    scraped: ScrapedTrack
    beatport_match: BeatportTrack | None = None
    confidence: float = 0.0


@dataclass
class TracklistInfo:
    tracklist_id: str
    title: str
    dj_name: str
    tracks: list[ScrapedTrack] = field(default_factory=list)
