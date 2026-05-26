import asyncio

import discord

from core.config import Config
from core.permissions import is_owner_or_admin, require_owner_or_admin
from core.playlist_definitions import GENERIC_PLAYLISTS
from core.playlist_definitions import QUICK_PLAYLISTS
from player.music_manager import MusicManager
from services.audio_source import AudioSourceService
from services.spotify import SpotifyService


def create_bot(config: Config) -> discord.Bot:
    bot = discord.Bot(intents=discord.Intents.default())
    guild_ids = [config.discord_guild_id]

    spotify_service = SpotifyService(config)
    audio_source_service = AudioSourceService()
    music_manager = MusicManager(audio_source_service)

    @bot.event
    async def on_ready() -> None:
        print(f"Logged in as {bot.user}")

    @bot.slash_command(
        name="playlist",
        description="Play a Spotify playlist in a voice channel",
        guild_ids=guild_ids,
    )
    async def playlist(
            ctx,
            playlist_url: discord.Option(str,"Choose the playlist", choices=[playlist.name for playlist in GENERIC_PLAYLISTS],), # type: ignore
            voice_channel: discord.Option(discord.VoiceChannel, "Choose the voice channel"),  # type: ignore
    ):
        await ctx.defer()

        if not is_owner_or_admin(ctx):
            await ctx.followup.send(
                "Only the server owner or an administrator can use this command.",
                ephemeral=True,
            )
            return

        if ctx.guild is None:
            await ctx.followup.send(
                "This command can only be used in a server.",
                ephemeral=True,
            )
            return

        selected_playlist = next(
            (playlist for playlist in GENERIC_PLAYLISTS if playlist.name == playlist_url),
            None,
        )

        if selected_playlist is None:
            await ctx.followup.send("Playlist not found.", ephemeral=True)
            return

        try:
            tracks = await asyncio.wait_for(
                asyncio.to_thread(
                    spotify_service.get_playlist_tracks,
                    selected_playlist.url,
                ),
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
                    await ctx.followup.send(
                        "I do not have Connect permission for that voice channel."
                    )
                    return

                if not permissions.speak:
                    await ctx.followup.send(
                        "I do not have Speak permission for that voice channel."
                    )
                    return

                try:
                    voice_client = await asyncio.wait_for(
                        voice_channel.connect(),
                        timeout=20,
                    )
                except asyncio.TimeoutError:
                    await ctx.followup.send(
                        "Timed out connecting to the voice channel. Check bot voice permissions."
                    )
                    return

            player = music_manager.get_player(ctx.guild.id)
            player.load_queue(tracks)

            was_playing = voice_client.is_playing() or voice_client.is_paused()

            await ctx.followup.send(
                f"Loaded **{len(tracks)}** tracks from "
                f"**{selected_playlist.name}**. Joining **{voice_channel.name}**."
            )

            if was_playing:
                voice_client.stop()
            else:
                await player.play_next(ctx)

        except Exception as error:
            await ctx.followup.send(f"Playlist error: `{error}`")

    @bot.slash_command(
        name="volume",
        description="Set bot music volume",
        guild_ids=guild_ids,
    )
    async def volume(
            ctx,
            level: discord.Option(int,"Choose volume level",choices=[0, 1, 2, 3],),  # type: ignore
    ):
        if not await require_owner_or_admin(ctx):
            return

        if ctx.guild is None:
            await ctx.respond(
                "This command can only be used in a server.",
                ephemeral=True,
            )
            return

        player = music_manager.get_player(ctx.guild.id)

        applied_volume = player.set_volume(
            level,
            ctx.voice_client,
        )

        percentage = int(applied_volume * 100)

        await ctx.respond(
            f"Volume set to **Level {level}** "
            f"(**{percentage}%**)."
        )


    @bot.slash_command(
        name="quick",
        description="Quickly play a playlist in your current voice channel",
        guild_ids=guild_ids,
    )
    async def quick(
            ctx,
            playlist_name: discord.Option(str,"Choose the quick playlist", choices=[playlist.name for playlist in QUICK_PLAYLISTS],),  # type: ignore
    ):
        await ctx.defer()

        if not is_owner_or_admin(ctx):
            await ctx.followup.send(
                "Only the server owner or an administrator can use this command.",
                ephemeral=True,
            )
            return

        if ctx.guild is None:
            await ctx.followup.send(
                "This command can only be used in a server.",
                ephemeral=True,
            )
            return

        if ctx.author.voice is None or ctx.author.voice.channel is None:
            await ctx.followup.send(
                "You need to be in a voice channel to use /quick.",
                ephemeral=True,
            )
            return

        selected_playlist = next(
            (playlist for playlist in QUICK_PLAYLISTS if playlist.name == playlist_name),
            None,
        )

        if selected_playlist is None:
            await ctx.followup.send("Playlist not found.", ephemeral=True)
            return

        voice_channel = ctx.author.voice.channel

        try:
            tracks = await asyncio.wait_for(
                asyncio.to_thread(
                    spotify_service.get_playlist_tracks,
                    selected_playlist.url,
                ),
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
                    await ctx.followup.send(
                        "I do not have Connect permission for your voice channel."
                    )
                    return

                if not permissions.speak:
                    await ctx.followup.send(
                        "I do not have Speak permission for your voice channel."
                    )
                    return

                try:
                    voice_client = await asyncio.wait_for(
                        voice_channel.connect(),
                        timeout=20,
                    )
                except asyncio.TimeoutError:
                    await ctx.followup.send(
                        "Timed out connecting to your voice channel."
                    )
                    return

            player = music_manager.get_player(ctx.guild.id)
            player.load_queue(tracks)

            was_playing = voice_client.is_playing() or voice_client.is_paused()

            await ctx.followup.send(
                f"Loaded **{len(tracks)}** tracks from "
                f"**{selected_playlist.name}**. Joining **{voice_channel.name}**."
            )

            if was_playing:
                voice_client.stop()
            else:
                await player.play_next(ctx)

        except Exception as error:
            await ctx.followup.send(f"Quick playlist error: `{error}`")


    @bot.slash_command(
        name="pause",
        description="Pause or resume the current song",
        guild_ids=guild_ids,
    )
    async def pause(ctx):
        if not await require_owner_or_admin(ctx):
            return

        if ctx.voice_client is None:
            await ctx.respond("I am not connected to a voice channel.", ephemeral=True)
            return

        if ctx.guild is None:
            await ctx.respond("This command can only be used in a server.", ephemeral=True)
            return

        player = music_manager.get_player(ctx.guild.id)
        message = player.pause_or_resume(ctx.voice_client)

        ephemeral = message == "Nothing is currently playing."
        await ctx.respond(message, ephemeral=ephemeral)

    @bot.slash_command(
        name="next",
        description="Skip to the next song",
        guild_ids=guild_ids,
    )
    async def next_song(ctx):
        if not await require_owner_or_admin(ctx):
            return

        if ctx.voice_client is None:
            await ctx.respond("I am not connected to a voice channel.", ephemeral=True)
            return

        if ctx.guild is None:
            await ctx.respond("This command can only be used in a server.", ephemeral=True)
            return

        player = music_manager.get_player(ctx.guild.id)
        message = player.skip(ctx.voice_client)

        ephemeral = message == "Nothing is currently playing."
        await ctx.respond(message, ephemeral=ephemeral)

    @bot.slash_command(
        name="tune",
        description="Show details for the current or previous song",
        guild_ids=guild_ids,
    )
    async def tune(
            ctx,
            song: discord.Option(str, "Which song?", choices=["current", "previous"]) = "current",  # type: ignore
    ):
        if ctx.guild is None:
            await ctx.respond("This command can only be used in a server.", ephemeral=True)
            return

        player = music_manager.get_player(ctx.guild.id)
        track = player.current if song == "current" else player.previous

        if track is None:
            await ctx.respond(f"No {song} song found.", ephemeral=True)
            return

        await ctx.respond(
            f"**{song.title()} tune**\n"
            f"Title: **{track.title}**\n"
            f"Search: `{track.query}`\n"
            f"Remaining in queue: **{len(player.queue)}**"
        )

    @bot.slash_command(
        name="stop",
        description="Stop playing and leave the voice channel",
        guild_ids=guild_ids,
    )
    async def stop(ctx):
        if not await require_owner_or_admin(ctx):
            return

        if ctx.guild is None:
            await ctx.respond("This command can only be used in a server.", ephemeral=True)
            return

        player = music_manager.get_player(ctx.guild.id)
        player.stop()

        if ctx.voice_client:
            await ctx.voice_client.disconnect()
            await ctx.respond("Stopped and disconnected.")
        else:
            await ctx.respond("I am not connected to a voice channel.", ephemeral=True)

    return bot