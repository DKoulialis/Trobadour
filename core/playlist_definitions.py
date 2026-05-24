from dataclasses import dataclass


@dataclass(frozen=True)
class PlaylistDefinition:
    name: str
    url: str


GENERIC_PLAYLISTS = [
    PlaylistDefinition(
        name="D&D Adventuring #1",
        url="https://open.spotify.com/playlist/1YRsfv4siqhryyrSY8ssNb?si=ae6bc8aaee944152",
    ),
    PlaylistDefinition(
        name="D&D Adventuring #2",
        url="https://open.spotify.com/playlist/0CUwq1PInZIspuXcsCAM3J?si=00f0bd209ca8433e",
    ),
    PlaylistDefinition(
        name="D&D Battling #1",
        url="https://open.spotify.com/playlist/3Do2BGv6aP4zXPPgF9bgaC?si=ae4762d4bc634965",
    ),
    PlaylistDefinition(
        name="D&D Battling #2",
        url="https://open.spotify.com/playlist/6FohP6m1ipvNjgllOH4HLt?si=a92d593ecb2247e3",
    ),
    PlaylistDefinition(
        name="D&D BBEG Battling #1",
        url="https://open.spotify.com/playlist/6NF9NIrfu6kFB9RX0yHqBY?si=ab98a8ea82ae4334",
    )
]

QUICK_PLAYLISTS = [
    PlaylistDefinition(
        name="Marketplace",
        url="https://open.spotify.com/playlist/64dqscmIEgPvVNYlzUMHgG?si=b3aa608d57ba43be",
    ),
    PlaylistDefinition(
        name="Nighttime",
        url="https://open.spotify.com/playlist/4KMrd0y8F6ssr9ZawK7run?si=650fa7bcee1f49f4",
    ),
]