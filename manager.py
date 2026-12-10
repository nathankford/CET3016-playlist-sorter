"""PlaylistManager: holds all playlists and implements every system operation."""
import urllib.request
from urllib.parse import urlparse
from models import Song, Playlist

MAX_DOWNLOAD_BYTES = 1_000_000   # refuse downloads bigger than ~1 MB
ALLOWED_SCHEMES = ("http", "https", "file")


class PlaylistManager:
    """Manages a collection of playlists (add, change, remove, sort, shuffle, file I/O)."""

    def __init__(self):
        """Start with no playlists."""
        self.playlists = []

    # ---------- helpers ----------
    def get_playlist(self, name):
        """Return the playlist with this name (case-insensitive) or None."""
        for p in self.playlists:
            if p.name.lower() == name.strip().lower():
                return p
        return None

    @staticmethod
    def parse_song_item(item):
        """Split 'Name - Singer - Genre' into a (name, singer, genre) tuple.

        A static method: it needs no access to self, so it can be used and tested alone.
        Raises:
            ValueError: if the text does not have exactly three parts."""
        parts = [x.strip() for x in item.split(" - ")]   # split on ' - ' and trim spaces
        if len(parts) != 3:
            raise ValueError("Song must be written as 'Name - Singer - Genre'.")
        return tuple(parts)

    # ---------- operations 1-5 ----------
    def add_song(self, playlist_name, song_name, singer, genre):
        """Op 1: add a song; the playlist is created if it does not exist yet."""
        song = Song(song_name, singer, genre)       # validates input
        playlist = self.get_playlist(playlist_name)
        if playlist is None:
            playlist = Playlist(playlist_name)
            self.playlists.append(playlist)
        playlist.add_song(song)
        return song

    def change_song(self, playlist_name, old_name, new_name, new_singer, new_genre):
        """Op 2: change name/singer/genre. Blank new values keep the old value.

        Returns True if the song was found and updated, else False."""
        playlist = self.get_playlist(playlist_name)
        song = playlist.find_song(old_name) if playlist else None
        if song is None:
            return False
        song.name = new_name.strip() or song.name
        song.singer = new_singer.strip() or song.singer
        song.genre = new_genre.strip() or song.genre
        return True

    def rename_playlist(self, old_name, new_name):
        """Op 3: rename a playlist. Fails (False) if missing, empty or name already used."""
        playlist = self.get_playlist(old_name)
        new_name = new_name.strip()
        if playlist is None or not new_name:
            return False
        other = self.get_playlist(new_name)
        if other is not None and other is not playlist:
            return False
        playlist.name = new_name
        return True

    def remove_playlist(self, name):
        """Op 4: remove a playlist together with all its songs."""
        playlist = self.get_playlist(name)
        if playlist is None:
            return False
        self.playlists.remove(playlist)
        return True

    def remove_song(self, playlist_name, song_name):
        """Op 5: remove one song from the named playlist."""
        playlist = self.get_playlist(playlist_name)
        return playlist.remove_song(song_name) if playlist else False

    # ---------- operation 6 ----------
    def find_duplicates(self):
        """Op 6: find songs (same name + singer) that occur more than once.

        Returns:
            dict: {(name, singer): [playlist names containing it]} for duplicates only.
            A playlist is listed twice if it holds the song twice."""
        seen = {}
        for p in self.playlists:
            for s in p.songs:
                # setdefault creates an empty list the first time a song is seen,
                # then we record which playlist it was found in
                seen.setdefault(s.key(), []).append(p.name)
        # dictionary comprehension: keep only songs that appear in 2+ places
        return {k: v for k, v in seen.items() if len(v) > 1}

    # ---------- operations 7-9 ----------
    def sort_playlists(self):
        """Op 7: sort playlists by name ascending (case-insensitive)."""
        # lambda key = playlist name in lower case, so sorting ignores capitalisation
        self.playlists.sort(key=lambda p: p.name.lower())

    def sort_all_songs(self):
        """Op 8: sort the songs of every playlist by name ascending."""
        for p in self.playlists:
            p.sort_songs()

    def shuffle_all_songs(self, rng=None):
        """Op 9: shuffle the songs of every playlist."""
        for p in self.playlists:
            p.shuffle_songs(rng)

    # ---------- file I/O (op 10 and playlist download) ----------
    def export_to_file(self, path):
        """Op 10: write one line per playlist: 'Name: Song - Singer - Genre; Song - ...'."""
        with open(path, "w", encoding="utf-8") as f:
            for p in self.playlists:
                f.write(f"{p.name}: " + "; ".join(str(s) for s in p.songs) + "\n")

    def load_from_file(self, path):
        """Load playlists from a local text file (same format as the export).

        Returns:
            tuple: (playlists_loaded, bad_lines) - malformed lines are skipped.
        Raises:
            FileNotFoundError: if the file does not exist."""
        with open(path, encoding="utf-8") as f:
            return self.load_from_lines(f)

    def load_from_url(self, url, timeout=10):
        """Download a playlist text file from a URL and load it.

        Only http, https and file URLs are accepted, and the download size is
        capped, as basic protection against unsafe or huge inputs.
        Args:
            url (str): e.g. https://example.com/songs.txt
            timeout (int): seconds to wait before giving up.
        Returns:
            tuple: (playlists_loaded, bad_lines)
        Raises:
            ValueError: unsupported URL type, file too large, or not valid UTF-8 text.
            OSError (incl. URLError): the server or file could not be reached."""
        if urlparse(url).scheme.lower() not in ALLOWED_SCHEMES:
            raise ValueError("URL must start with http://, https:// or file://")
        with urllib.request.urlopen(url, timeout=timeout) as response:
            data = response.read(MAX_DOWNLOAD_BYTES + 1)    # read one byte extra to detect oversize
        if len(data) > MAX_DOWNLOAD_BYTES:
            raise ValueError("Downloaded file is too large.")
        return self.load_from_lines(data.decode("utf-8").splitlines())

    def load_from_lines(self, lines):
        """Parse an iterable of text lines ('Playlist: Song - Singer - Genre; ...').

        Shared by load_from_file and load_from_url.
        Returns:
            tuple: (playlists_loaded, bad_lines)"""
        loaded, bad = 0, 0
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if ":" not in line:
                bad += 1
                continue
            name, _, rest = line.partition(":")
            try:
                # split the line on ';', trim each piece, and skip empty pieces
                # (filter(None, ...) drops empty strings)
                for item in filter(None, (x.strip() for x in rest.split(";"))):
                    # '*' unpacks the (name, singer, genre) tuple into 3 arguments
                    self.add_song(name, *self.parse_song_item(item))
                if self.get_playlist(name) is None:   # playlist with no songs
                    self.playlists.append(Playlist(name))
                loaded += 1
            except ValueError:
                bad += 1
        return loaded, bad
