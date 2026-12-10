"""Analytics: summary statistics about the playlist library."""
from collections import Counter


class PlaylistAnalytics:
    """Computes statistics from a PlaylistManager (read-only: never changes the data)."""

    def __init__(self, manager):
        """Args: manager (PlaylistManager): the library to analyse."""
        self.manager = manager

    def _all_songs(self):
        """Return every song from every playlist as one flat list."""
        # nested list comprehension: loop over playlists, then over each one's songs
        return [s for p in self.manager.playlists for s in p.songs]

    def total_playlists(self):
        """Number of playlists."""
        return len(self.manager.playlists)

    def total_songs(self):
        """Number of song entries across all playlists."""
        return len(self._all_songs())

    def genre_counts(self):
        """Return a list of (genre, count), most common first (ties alphabetical)."""
        # Counter tallies how often each genre appears (generator expression feeds it)
        counts = Counter(s.genre.title() for s in self._all_songs())
        # sort key (-count, name): highest count first, then alphabetical for ties
        return sorted(counts.items(), key=lambda gc: (-gc[1], gc[0]))

    def top_singers(self, n=3):
        """Return the n singers with the most songs as (singer, count) pairs."""
        counts = Counter(s.singer.title() for s in self._all_songs())
        # same ordering as genres; [:n] keeps only the first n results
        return sorted(counts.items(), key=lambda sc: (-sc[1], sc[0]))[:n]

    def largest_playlist(self):
        """Return (name, size) of the biggest playlist, or None if there are none."""
        if not self.manager.playlists:
            return None
        p = max(self.manager.playlists, key=lambda pl: len(pl.songs))
        return p.name, len(p.songs)

    def smallest_playlist(self):
        """Return (name, size) of the smallest playlist, or None if there are none."""
        if not self.manager.playlists:
            return None
        p = min(self.manager.playlists, key=lambda pl: len(pl.songs))
        return p.name, len(p.songs)

    def duplicate_percentage(self):
        """Percentage of song entries that are repeats of a song already in the library.

        Example: 10 entries, 8 unique songs -> 2 repeats -> 20.0
        """
        songs = self._all_songs()
        if not songs:
            return 0.0
        # a set keeps each (name, singer) once, so its length = number of unique songs
        unique = len({s.key() for s in songs})
        return round((len(songs) - unique) / len(songs) * 100, 1)

    def report_lines(self):
        """Build the full report as a list of printable lines (text bar chart for genres)."""
        if self.total_songs() == 0:
            return ["  No songs to analyse yet - load or add some first."]
        lines = [f"  Playlists: {self.total_playlists()}    Songs: {self.total_songs()}",
                 f"  Duplicate entries: {self.duplicate_percentage()}% of all songs",
                 f"  Largest playlist : {self.largest_playlist()[0]} ({self.largest_playlist()[1]} songs)",
                 f"  Smallest playlist: {self.smallest_playlist()[0]} ({self.smallest_playlist()[1]} songs)",
                 "", "  Songs per genre:"]
        for genre, count in self.genre_counts():
            # '#' * count repeats the character to draw the bar; :<12 pads the genre to 12 chars
            lines.append(f"    {genre:<12} {'#' * count} ({count})")
        lines += ["", "  Top singers:"]
        for singer, count in self.top_singers():
            lines.append(f"    {singer:<20} {count} song{'s' if count != 1 else ''}")
        return lines
