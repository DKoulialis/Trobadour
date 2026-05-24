from dataclasses import dataclass


@dataclass(frozen=True)
class Track:
    query: str
    title: str | None = None
    audio_url: str | None = None