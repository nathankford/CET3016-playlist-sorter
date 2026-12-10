"""Data models for the Music Playlist Sorter (Song and Playlist classes)."""
import random


class Song:
    """A single song with a name, singer and genre."""

    def __init__(self, name, singer, genre):
        """Create a song. All fields must be non-empty strings.

        Args:
            name (str): song title.
            singer (str): singer / artist name.
            genre (str): song type (e.g. Pop, Rock).
        Raises:
            ValueError: if any field is empty.
        """
        # strip() removes accidental leading/trailing spaces from user input
        name, singer, genre = name.strip(), singer.strip(), genre.strip()
        # an empty string is 'falsy', so this rejects any blank field
        if not (name and singer and genre):
            raise ValueError("Song name, singer and genre must not be empty.")
        self.name, self.singer, self.genre = name, singer, genre

    def key(self):
        """Return a case-insensitive identity (name, singer) used for duplicate checks."""
        return (self.name.lower(), self.singer.lower())

    def __str__(self):
        """Human-readable form used on screen and in the export file."""
        return f"{self.name} - {self.singer} - {self.genre}"


class Playlist:
    """A named, ordered collection of Song objects."""

    def __init__(self, name):
        """Create an empty playlist. Raises ValueError if the name is empty."""
        name = name.strip()
        if not name:
            raise ValueError("Playlist name must not be empty.")
        self.name = name
        self.songs = []

    def add_song(self, song):
        """Append a Song to this playlist."""
        self.songs.append(song)

    def find_song(self, song_name):
        """Return the first song whose name matches (case-insensitive), else None."""
        for song in self.songs:
            if song.name.lower() == song_name.strip().lower():
                return song
        return None

    def remove_song(self, song_name):
        """Remove the first song with the given name. Return True if removed."""
        song = self.find_song(song_name)
        if song is None:
            return False
        self.songs.remove(song)
        return True

    def sort_songs(self):
        """Sort songs by name, ascending and case-insensitive."""
        # key=lambda: a tiny one-line function returning the lower-cased name,
        # so 'apple' and 'Banana' sort correctly regardless of capital letters
        self.songs.sort(key=lambda s: s.name.lower())

    def shuffle_songs(self, rng=None):
        """Shuffle songs in place. An optional random.Random can be given for testing."""
        (rng or random).shuffle(self.songs)
