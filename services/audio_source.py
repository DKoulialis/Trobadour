from typing import Any, cast
from core.settings import YTDL_OPTIONS
import yt_dlp

from models.track import Track


class AudioSourceService:


    def get_audio_source(self, track: Track) -> Track:
        with yt_dlp.YoutubeDL(YTDL_OPTIONS) as ydl:
            info = ydl.extract_info(track.query, download=False)

        if not isinstance(info, dict):
            raise ValueError("Could not read audio source")

        entries = info.get("entries")

        if isinstance(entries, list):
            if not entries:
                raise ValueError("No audio search results found")

            first_entry = entries[0]

            if not isinstance(first_entry, dict):
                raise ValueError("Could not read audio entry")

            info = first_entry

        url = info.get("url")
        title = info.get("title")

        if not isinstance(url, str):
            raise ValueError("Could not find audio URL")

        if not isinstance(title, str):
            title = track.title or track.query

        return Track(
            query=track.query,
            title=title,
            audio_url=url,
        )