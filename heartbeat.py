import asyncio
import base64
import os
import re
from typing import Any, cast

import discord
import requests
import yt_dlp
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN") or ""
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID") or ""
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET") or ""
DISCORD_GUILD_ID = int(os.getenv("DISCORD_GUILD_ID") or "0")
GUILD_IDS = [DISCORD_GUILD_ID]

bot = discord.Bot(intents=discord.Intents.default())

queues: dict[int, list[str]] = {}
current_tracks: dict[int, dict[str, Any] | None] = {}
previous_tracks: dict[int, dict[str, Any] | None] = {}

YTDL_OPTIONS = {
    "format": "bestaudio/best",
    "quiet": True,
    "no_warnings": True,
    "default_search": "ytsearch1",
    "noplaylist": True,
}

FFMPEG_OPTIONS = {
    "before_options": (
        "-reconnect 1 "
        "-reconnect_streamed 1 "
        "-reconnect_at_eof 1 "
        "-reconnect_delay_max 5"
    ),
    "options": "-vn",
}

def is_owner_or_admin(ctx: Any) -> bool:
    guild = ctx.guild
    author = ctx.author

    if guild is None:
        return False

    if author == guild.owner:
        return True

    permissions = getattr(author, "guild_permissions", None)

    if permissions is None:
        return False

    return bool(getattr(permissions, "administrator", False))


async def require_owner_or_admin(ctx: Any) -> bool:
    if not is_owner_or_admin(ctx):
        await ctx.respond("Only the server owner or an administrator can use this command.", ephemeral=True)
        return False

    return True


def get_spotify_token() -> str:
    credentials = f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_CLIENT_SECRET}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()

    response = requests.post(
        "https://accounts.spotify.com/api/token",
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


def get_spotify_playlist_tracks(url: str) -> list[str]:
    match = re.search(r"spotify\.com/playlist/([a-zA-Z0-9]+)", url)

    if not match:
        raise ValueError("Unsupported Spotify playlist URL")

    playlist_id = match.group(1)
    token = get_spotify_token()

    response = requests.get(
        f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks",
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

    tracks: list[str] = []

    for item in items:
        if not isinstance(item, dict):
            continue

        track = item.get("track")

        if not isinstance(track, dict):
            continue

        name = track.get("name")
        artists_data = track.get("artists")

        if not isinstance(name, str):
            continue

        artists: list[str] = []

        if isinstance(artists_data, list):
            for artist in artists_data:
                if isinstance(artist, dict):
                    artist_name = artist.get("name")

                    if isinstance(artist_name, str):
                        artists.append(artist_name)

        artist_text = ", ".join(artists)
        tracks.append(f"{name} {artist_text}" if artist_text else name)

    return tracks


def get_audio_url(query: str) -> tuple[str, str]:
    with yt_dlp.YoutubeDL(cast(Any, YTDL_OPTIONS)) as ydl:
        info = ydl.extract_info(query, download=False)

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
        title = query

    return url, title


async def play_next(ctx: Any) -> None:
    guild = ctx.guild
    channel = ctx.channel
    voice_client = ctx.voice_client

    if guild is None or channel is None:
        return

    guild_id = guild.id
    queue = queues.get(guild_id, [])

    if not queue:
        current_tracks[guild_id] = None
        await channel.send("Queue finished.")
        return

    if voice_client is None:
        await channel.send("I am not connected to a voice channel.")
        return

    query = queue.pop(0)
    audio_url, title = await asyncio.to_thread(get_audio_url, query)

    previous_tracks[guild_id] = current_tracks.get(guild_id)
    current_tracks[guild_id] = {
        "query": query,
        "title": title,
        "remaining": len(queue),
    }

    source = discord.FFmpegPCMAudio(audio_url, **FFMPEG_OPTIONS)

    def after(_: Any) -> None:
        asyncio.run_coroutine_threadsafe(play_next(ctx), bot.loop)

    voice_client.play(source, after=after)

    await channel.send(f"Now playing: **{title}**")


@bot.event
async def on_ready() -> None:
    print(f"Logged in as {bot.user}")


@bot.slash_command(
    name="playlist",
    description="Play a Spotify playlist in a voice channel",
    guild_ids=GUILD_IDS,
)
async def playlist(
        ctx,
        playlist_url: str,
        voice_channel: discord.Option(discord.VoiceChannel, "Choose the voice channel"),  # type: ignore
):
    await ctx.defer()

    if not is_owner_or_admin(ctx):
        await ctx.followup.send("Only the server owner or an administrator can use this command.", ephemeral=True)
        return

    try:
        tracks = await asyncio.wait_for(
            asyncio.to_thread(get_spotify_playlist_tracks, playlist_url),
            timeout=20,
        )

        if not tracks:
            await ctx.followup.send("No playable tracks found in that playlist.")
            return

        voice_client = ctx.voice_client

        if voice_client:
            await voice_client.move_to(voice_channel)
        else:
            permissions = voice_channel.permissions_for(ctx.guild.me)

            if not permissions.connect:
                await ctx.followup.send("I do not have Connect permission for that voice channel.")
                return

            if not permissions.speak:
                await ctx.followup.send("I do not have Speak permission for that voice channel.")
                return

            try:
                voice_client = await asyncio.wait_for(
                    voice_channel.connect(),
                    timeout=20,
                )
            except asyncio.TimeoutError:
                await ctx.followup.send("Timed out connecting to the voice channel. Check bot voice permissions.")
                return

        queues[ctx.guild.id] = tracks
        current_tracks[ctx.guild.id] = None
        previous_tracks[ctx.guild.id] = None

        await ctx.followup.send(
            f"Loaded **{len(tracks)}** tracks. Joining **{voice_channel.name}**."
        )

        if not voice_client.is_playing():
            await play_next(ctx)

    except Exception as error:
        await ctx.followup.send(f"Playlist error: `{error}`")


@bot.slash_command(
    name="pause",
    description="Pause or resume the current song",
    guild_ids=GUILD_IDS,
)
async def pause(ctx):
    if not await require_owner_or_admin(ctx):
        return

    voice_client = ctx.voice_client

    if not voice_client:
        await ctx.respond("I am not connected to a voice channel.", ephemeral=True)
        return

    if voice_client.is_playing():
        voice_client.pause()
        await ctx.respond("Paused.")
        return

    if voice_client.is_paused():
        voice_client.resume()
        await ctx.respond("Resumed.")
        return

    await ctx.respond("Nothing is currently playing.", ephemeral=True)


@bot.slash_command(
    name="next",
    description="Skip to the next song",
    guild_ids=GUILD_IDS,
)
async def next_song(ctx):
    if not await require_owner_or_admin(ctx):
        return

    voice_client = ctx.voice_client

    if not voice_client:
        await ctx.respond("I am not connected to a voice channel.", ephemeral=True)
        return

    if not voice_client.is_playing() and not voice_client.is_paused():
        await ctx.respond("Nothing is currently playing.", ephemeral=True)
        return

    voice_client.stop()
    await ctx.respond("Skipping to next song.")


@bot.slash_command(
    name="tune",
    description="Show details for the current or previous song",
    guild_ids=GUILD_IDS,
)
async def tune(
        ctx,
        song: discord.Option(str, "Which song?", choices=["current", "previous"]) = "current",  # type: ignore
):
    guild = ctx.guild

    if guild is None:
        await ctx.respond("This command can only be used in a server.", ephemeral=True)
        return

    track = current_tracks.get(guild.id) if song == "current" else previous_tracks.get(guild.id)

    if track is None:
        await ctx.respond(f"No {song} song found.", ephemeral=True)
        return

    await ctx.respond(
        f"**{song.title()} tune**\n"
        f"Title: **{track.get('title')}**\n"
        f"Search: `{track.get('query')}`\n"
        f"Remaining in queue: **{track.get('remaining')}**"
    )


@bot.slash_command(
    name="stop",
    description="Stop playing and leave the voice channel",
    guild_ids=GUILD_IDS,
)
async def stop(ctx):
    if not await require_owner_or_admin(ctx):
        return

    guild = ctx.guild
    voice_client = ctx.voice_client

    if guild is not None:
        queues[guild.id] = []
        current_tracks[guild.id] = None
        previous_tracks[guild.id] = None

    if voice_client:
        await voice_client.disconnect()
        await ctx.respond("Stopped and disconnected.")
    else:
        await ctx.respond("I am not connected to a voice channel.", ephemeral=True)


bot.run(DISCORD_TOKEN)