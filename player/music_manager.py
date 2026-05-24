from player.guild import GuildPlayer
from services.audio_source import AudioSourceService


class MusicManager:
    def __init__(self, audio_source_service: AudioSourceService):
        self.audio_source_service = audio_source_service
        self.players: dict[int, GuildPlayer] = {}

    def get_player(self, guild_id: int) -> GuildPlayer:
        if guild_id not in self.players:
            self.players[guild_id] = GuildPlayer(self.audio_source_service)

        return self.players[guild_id]