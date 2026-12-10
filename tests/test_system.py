"""Automated tests (unittest). Run from project root: python -m unittest discover -s tests -v"""
import os, sys, random, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth import Authenticator, LOCK_SECONDS
from manager import PlaylistManager
from models import Song


class TestAuthentication(unittest.TestCase):
    """Feature 1: login and lockout."""
    def test_valid_login(self):
        self.assertEqual(Authenticator().login("user123", "Givemetheykey123"), "ok")

    def test_invalid_login(self):
        self.assertEqual(Authenticator().login("user123", "wrong"), "invalid")

    def test_password_case_sensitive(self):
        self.assertEqual(Authenticator().login("user123", "givemetheykey123"), "invalid")

    def test_lock_after_three_failures_and_unlock(self):
        now = [1000.0]
        a = Authenticator(clock=lambda: now[0])
        a.login("x", "x"); a.login("x", "x")
        self.assertEqual(a.login("x", "x"), "locked")
        self.assertEqual(a.login("user123", "Givemetheykey123"), "locked")  # even correct creds
        now[0] += LOCK_SECONDS + 1
        self.assertEqual(a.login("user123", "Givemetheykey123"), "ok")


class TestPlaylistOperations(unittest.TestCase):
    """Features 2-9: playlist operations."""
    def setUp(self):
        self.m = PlaylistManager()
        self.m.add_song("Rock", "Zebra", "Band A", "Rock")
        self.m.add_song("Rock", "Apple", "Band B", "Rock")
        self.m.add_song("Pop", "Apple", "Band B", "Pop")

    def test_add_song_creates_playlist(self):
        self.assertEqual(len(self.m.playlists), 2)
        self.assertEqual(len(self.m.get_playlist("rock").songs), 2)

    def test_add_song_rejects_empty(self):
        with self.assertRaises(ValueError):
            self.m.add_song("Rock", "", "x", "y")

    def test_change_song(self):
        self.assertTrue(self.m.change_song("Rock", "Zebra", "Zed", "", "Metal"))
        s = self.m.get_playlist("Rock").find_song("Zed")
        self.assertEqual((s.singer, s.genre), ("Band A", "Metal"))
        self.assertFalse(self.m.change_song("Rock", "Nope", "a", "b", "c"))

    def test_rename_playlist(self):
        self.assertTrue(self.m.rename_playlist("Pop", "Pop Hits"))
        self.assertIsNone(self.m.get_playlist("Pop"))
        self.assertFalse(self.m.rename_playlist("Pop Hits", "rock"))  # name taken

    def test_remove_playlist(self):
        self.assertTrue(self.m.remove_playlist("Rock"))
        self.assertEqual([p.name for p in self.m.playlists], ["Pop"])
        self.assertFalse(self.m.remove_playlist("Rock"))

    def test_remove_song(self):
        self.assertTrue(self.m.remove_song("Rock", "apple"))
        self.assertEqual(len(self.m.get_playlist("Rock").songs), 1)
        self.assertFalse(self.m.remove_song("Rock", "apple"))

    def test_find_duplicates(self):
        d = self.m.find_duplicates()
        self.assertEqual(d, {("apple", "band b"): ["Rock", "Pop"]})

    def test_no_duplicates(self):
        self.m.remove_playlist("Pop")
        self.assertEqual(self.m.find_duplicates(), {})

    def test_sort_playlists(self):
        self.m.sort_playlists()
        self.assertEqual([p.name for p in self.m.playlists], ["Pop", "Rock"])

    def test_sort_songs(self):
        self.m.sort_all_songs()
        self.assertEqual([s.name for s in self.m.get_playlist("Rock").songs], ["Apple", "Zebra"])

    def test_shuffle_keeps_same_songs(self):
        for i in range(20):
            self.m.add_song("Big", f"S{i}", "X", "Y")
        before = [s.name for s in self.m.get_playlist("Big").songs]
        self.m.shuffle_all_songs(random.Random(1))
        after = [s.name for s in self.m.get_playlist("Big").songs]
        self.assertNotEqual(before, after)
        self.assertEqual(sorted(before), sorted(after))


class TestFileIO(unittest.TestCase):
    """Feature 10 and playlist download: export/load."""
    def test_export_format_and_round_trip(self):
        m = PlaylistManager()
        m.add_song("Rock", "A", "S1", "Rock"); m.add_song("Rock", "B", "S2", "Pop")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "out.txt")
            m.export_to_file(path)
            with open(path) as f:
                self.assertEqual(f.read(), "Rock: A - S1 - Rock; B - S2 - Pop\n")
            m2 = PlaylistManager()
            self.assertEqual(m2.load_from_file(path), (1, 0))
            self.assertEqual(len(m2.get_playlist("Rock").songs), 2)

    def test_load_skips_bad_lines(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "in.txt")
            with open(path, "w") as f:
                f.write("Good: A - B - C\nno colon here\nBad: only two - parts\n")
            m = PlaylistManager()
            self.assertEqual(m.load_from_file(path), (1, 2))

    def test_load_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            PlaylistManager().load_from_file("does_not_exist.txt")


if __name__ == "__main__":
    unittest.main()
