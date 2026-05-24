class SpotifyEndpoints:
    TOKEN = "https://accounts.spotify.com/api/token"
    CURRENT_USER_PLAYLISTS = "https://api.spotify.com/v1/me/playlists"

    @staticmethod
    def playlist_tracks(playlist_id: str) -> str:
        return f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"