from __future__ import annotations

import re
import time
import unicodedata

from beatports.beatport import BeatportClient
from beatports.models import BeatportTrack, MatchResult, ScrapedTrack


def match_tracks(
    tracks: list[ScrapedTrack],
    client: BeatportClient,
    delay: float = 0.3,
    on_progress: callable = None,
) -> list[MatchResult]:
    """Match a list of scraped tracks against the Beatport catalog.

    Uses a two-pass strategy:
      Pass 1: Search with full "artist title" query
      Pass 2: Simplified query (strip remix info, feat., normalize accents)
    """
    results: list[MatchResult] = []

    for track in tracks:
        match = _match_single(track, client)
        results.append(match)

        if on_progress:
            on_progress(match)

        time.sleep(delay)

    return results


def _match_single(track: ScrapedTrack, client: BeatportClient) -> MatchResult:
    """Try to match a single track, using two passes."""
    # Pass 1: Full query
    query = f"{track.artist} {track.title}"
    bp_tracks = client.search_tracks(query, per_page=5)

    best = _find_best_match(track, bp_tracks)
    if best:
        return best

    # Pass 2: Simplified query
    simplified_query = _simplify_query(track.artist, track.title)
    if simplified_query != query:
        bp_tracks = client.search_tracks(simplified_query, per_page=5)
        best = _find_best_match(track, bp_tracks)
        if best:
            return best

    return MatchResult(scraped=track)


def _find_best_match(
    scraped: ScrapedTrack, candidates: list[BeatportTrack]
) -> MatchResult | None:
    """Find the best matching Beatport track from search results."""
    for bp_track in candidates:
        if _validate_match(scraped, bp_track):
            return MatchResult(
                scraped=scraped,
                beatport_match=bp_track,
                confidence=1.0,
            )
    return None


def _validate_match(scraped: ScrapedTrack, bp_track: BeatportTrack) -> bool:
    """Check that at least one artist word from the scraped track appears
    in the Beatport result's artist list, to avoid garbage matches."""
    scraped_words = set(normalize(scraped.artist).lower().split())
    bp_artist_str = " ".join(normalize(a) for a in bp_track.artists).lower()
    bp_words = set(bp_artist_str.split())

    # At least one significant word must overlap (skip very short words)
    significant = {w for w in scraped_words if len(w) > 2}
    if not significant:
        significant = scraped_words

    return bool(significant & bp_words)


def _simplify_query(artist: str, title: str) -> str:
    """Strip remix parentheticals, feat. clauses, and normalize accents."""
    artist = normalize(artist)
    title = normalize(title)

    # Remove feat./ft./featuring clauses
    artist = re.sub(r"\s*(feat\.?|ft\.?|featuring)\s+.*", "", artist, flags=re.I)

    # Remove parenthetical remix/edit info from title
    title = re.sub(r"\s*[\(\[].*?(?:remix|edit|mix|version|dub).*?[\)\]]", "", title, flags=re.I)

    # Remove trailing parentheticals if any remain
    title = re.sub(r"\s*[\(\[].*?[\)\]]\s*$", "", title)

    return f"{artist.strip()} {title.strip()}"


def normalize(text: str) -> str:
    """Normalize unicode accents and special characters."""
    # Decompose unicode, strip combining marks (accents)
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))
