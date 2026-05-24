import asyncio
from collections import deque
from typing import Any

import discord

from models.track import Track
from services.audio_source import AudioSourceService
from core.settings import FFMPEG_OPTIONS


class GuildPlayer:

    def __init__(self, audio_source_service: AudioSourceService):
        self.audio_source_service = audio_source_service
        self.queue: deque[Track] = deque()
        self.current: Track | None = None
        self.previous: Track | None = None
        self.repeat = True
        self.original_queue: list[Track] = []

    def load_queue(self, tracks: list[Track]) -> None:
        self.queue.clear()
        self.queue.extend(tracks)
        self.original_queue = list(tracks)
        self.current = None
        self.previous = None

    async def play_next(self, ctx: Any) -> None:
        if not self.queue:
            if self.repeat and self.original_queue:
                self.queue.extend(self.original_queue)
            else:
                self.current = None
                await ctx.channel.send("Queue finished.")
                return

        if ctx.voice_client is None:
            await ctx.channel.send("I am not connected to a voice channel.")
            return

        track = self.queue.popleft()
        playable_track = await asyncio.to_thread(
            self.audio_source_service.get_audio_source,
            track,
        )

        if playable_track.audio_url is None:
            await ctx.channel.send("Could not find audio URL.")
            return

        self.previous = self.current
        self.current = playable_track

        source = discord.FFmpegPCMAudio(
            playable_track.audio_url,
            **FFMPEG_OPTIONS,
        )

        def after(_: Any) -> None:
            asyncio.run_coroutine_threadsafe(play_next_safe(), ctx.bot.loop)

        async def play_next_safe() -> None:
            try:
                await self.play_next(ctx)
            except Exception as error:
                await ctx.channel.send(f"Playback error: `{error}`")

        ctx.voice_client.play(source, after=after)

        await ctx.channel.send(f"Now playing: **{playable_track.title}**")

    def pause_or_resume(self, voice_client: Any) -> str:
        if voice_client.is_playing():
            voice_client.pause()
            return "Paused."

        if voice_client.is_paused():
            voice_client.resume()
            return "Resumed."

        return "Nothing is currently playing."

    def skip(self, voice_client: Any) -> str:
        if not voice_client.is_playing() and not voice_client.is_paused():
            return "Nothing is currently playing."

        voice_client.stop()
        return "Skipping to next song."

    def stop(self) -> None:
        self.queue.clear()
        self.current = None
        self.previous = None