import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    discord_token: str
    spotify_client_id: str
    spotify_client_secret: str
    discord_guild_id: int

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv()

        discord_token = os.getenv("DISCORD_TOKEN") or ""
        spotify_client_id = os.getenv("SPOTIFY_CLIENT_ID") or ""
        spotify_client_secret = os.getenv("SPOTIFY_CLIENT_SECRET") or ""
        discord_guild_id = int(os.getenv("DISCORD_GUILD_ID") or "0")

        if not discord_token:
            raise ValueError("DISCORD_TOKEN is missing")

        if not spotify_client_id:
            raise ValueError("SPOTIFY_CLIENT_ID is missing")

        if not spotify_client_secret:
            raise ValueError("SPOTIFY_CLIENT_SECRET is missing")

        if discord_guild_id == 0:
            raise ValueError("DISCORD_GUILD_ID is missing")

        return cls(
            discord_token=discord_token,
            spotify_client_id=spotify_client_id,
            spotify_client_secret=spotify_client_secret,
            discord_guild_id=discord_guild_id,
        )