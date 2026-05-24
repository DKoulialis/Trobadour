import base64
import re

import requests

from core.config import Config
from models.track import Track
from core.spotify_endpoints import SpotifyEndpoints


class SpotifyService:
    def __init__(self, config: Config):
        self.client_id = config.spotify_client_id
        self.client_secret = config.spotify_client_secret

    def get_playlist_tracks(self, url: str) -> list[Track]:
        playlist_id = self._extract_playlist_id(url)
        token = self._get_token()

        response = requests.get(
            SpotifyEndpoints.playlist_tracks(playlist_id),
            headers={"Authorization": f"Bearer {token}"},
            params={"limit": 50},
            timeout=10,
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            return []

        items = data.get("items")

        if not isinstance(items, list):
            return []

        tracks: list[Track] = []

        for item in items:
            track = self._parse_track(item)

            if track is not None:
                tracks.append(track)

        return tracks

    def _get_token(self) -> str:
        credentials = f"{self.client_id}:{self.client_secret}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()

        response = requests.post(
            SpotifyEndpoints.TOKEN,
            headers={
                "Authorization": f"Basic {encoded_credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={"grant_type": "client_credentials"},
            timeout=10,
        )

        response.raise_for_status()

        token = response.json().get("access_token")

        if not isinstance(token, str):
            raise ValueError("Spotify token missing")

        return token

    @staticmethod
    def _extract_playlist_id(url: str) -> str:
        match = re.search(r"spotify\.com/playlist/([a-zA-Z0-9]+)", url)

        if not match:
            raise ValueError("Unsupported Spotify playlist URL")

        return match.group(1)

    @staticmethod
    def _parse_track(item: object) -> Track | None:
        if not isinstance(item, dict):
            return None

        track = item.get("track")

        if not isinstance(track, dict):
            return None

        name = track.get("name")
        artists_data = track.get("artists")

        if not isinstance(name, str):
            return None

        artists: list[str] = []

        if isinstance(artists_data, list):
            for artist in artists_data:
                if isinstance(artist, dict):
                    artist_name = artist.get("name")

                    if isinstance(artist_name, str):
                        artists.append(artist_name)

        artist_text = ", ".join(artists)
        query = f"{name} {artist_text}" if artist_text else name

        return Track(query=query, title=name)

