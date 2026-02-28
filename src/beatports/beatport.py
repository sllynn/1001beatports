from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import httpx

from beatports.models import BeatportTrack

BASE_URL = "https://api.beatport.com/v4"
CLIENT_ID = "0GIvkCltVIuPkkwSJHp6NDb3s0potTjLBQr388Dd"
REDIRECT_URI = f"{BASE_URL}/auth/o/post-message/"


class BeatportClient:
    """Beatport API v4 client using OAuth 2.0 for authentication."""

    def __init__(self, username: str, password: str) -> None:
        self._username = username
        self._password = password
        self._client = httpx.Client(follow_redirects=False, timeout=30.0)
        self._token: str | None = None

    def authenticate(self) -> None:
        """Perform the 3-step OAuth flow: login -> authorize -> token."""
        # Step 1: Login to establish session cookies
        resp = self._client.post(
            f"{BASE_URL}/auth/login/",
            json={"username": self._username, "password": self._password},
        )
        resp.raise_for_status()

        # Step 2: Authorize — get the authorization code from redirect
        resp = self._client.get(
            f"{BASE_URL}/auth/o/authorize/",
            params={
                "response_type": "code",
                "client_id": CLIENT_ID,
                "redirect_uri": REDIRECT_URI,
            },
        )

        if resp.status_code not in (301, 302, 303, 307, 308):
            raise RuntimeError(
                f"Expected redirect from authorize, got {resp.status_code}"
            )

        location = resp.headers["location"]
        parsed = urlparse(location)
        qs = parse_qs(parsed.query)

        if "code" not in qs:
            raise RuntimeError(f"No code in redirect URL: {location}")

        code = qs["code"][0]

        # Step 3: Exchange code for access token
        resp = self._client.post(
            f"{BASE_URL}/auth/o/token/",
            data={
                "client_id": CLIENT_ID,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
            },
        )
        resp.raise_for_status()
        token_data = resp.json()
        self._token = token_data["access_token"]

    def _headers(self) -> dict[str, str]:
        if not self._token:
            raise RuntimeError("Not authenticated — call authenticate() first")
        return {"Authorization": f"Bearer {self._token}"}

    def search_tracks(self, query: str, per_page: int = 10) -> list[BeatportTrack]:
        """Search the Beatport catalog for tracks matching a query."""
        resp = self._client.get(
            f"{BASE_URL}/catalog/search/",
            params={"q": query, "type": "tracks", "per_page": per_page},
            headers=self._headers(),
        )
        resp.raise_for_status()
        data = resp.json()

        tracks_data = data.get("tracks", data.get("results", []))
        if isinstance(tracks_data, dict):
            tracks_data = tracks_data.get("data", tracks_data.get("results", []))

        results: list[BeatportTrack] = []
        for item in tracks_data:
            artists = []
            for a in item.get("artists", []):
                name = a.get("name", "") if isinstance(a, dict) else str(a)
                if name:
                    artists.append(name)

            results.append(
                BeatportTrack(
                    id=item["id"],
                    name=item.get("name", ""),
                    artists=artists,
                    mix_name=item.get("mix_name", ""),
                )
            )

        return results

    def create_playlist(self, name: str) -> int:
        """Create a new user playlist and return its ID."""
        resp = self._client.post(
            f"{BASE_URL}/my/playlists/",
            json={"name": name},
            headers=self._headers(),
        )
        resp.raise_for_status()
        return resp.json()["id"]

    def add_tracks_to_playlist(self, playlist_id: int, track_ids: list[int]) -> None:
        """Bulk-add tracks to a playlist."""
        if not track_ids:
            return

        resp = self._client.post(
            f"{BASE_URL}/my/playlists/{playlist_id}/tracks/bulk/",
            json={"track_ids": track_ids},
            headers=self._headers(),
        )
        resp.raise_for_status()

    def close(self) -> None:
        self._client.close()
