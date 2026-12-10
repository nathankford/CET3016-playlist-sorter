"""Tests for the extra features: analytics and audit log."""
import os, sys, tempfile, unittest
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from analytics import PlaylistAnalytics
from audit import AuditLog
from manager import PlaylistManager


def sample_manager():
    """Library with 5 entries: 4 unique songs ('Believer' appears twice)."""
    m = PlaylistManager()
    m.add_song("Workout", "Believer", "Imagine Dragons", "Rock")
    m.add_song("Workout", "Stronger", "Kanye West", "Hip-Hop")
    m.add_song("Chill", "Believer", "Imagine Dragons", "Rock")
    m.add_song("Chill", "Sunflower", "Post Malone", "Pop")
    m.add_song("Chill", "Thunder", "Imagine Dragons", "Rock")
    return m


class TestAnalytics(unittest.TestCase):
    def setUp(self):
        self.a = PlaylistAnalytics(sample_manager())

    def test_totals(self):
        self.assertEqual((self.a.total_playlists(), self.a.total_songs()), (2, 5))

    def test_genre_counts(self):
        self.assertEqual(self.a.genre_counts(), [("Rock", 3), ("Hip-Hop", 1), ("Pop", 1)])

    def test_top_singers(self):
        self.assertEqual(self.a.top_singers(1), [("Imagine Dragons", 3)])

    def test_largest_smallest(self):
        self.assertEqual(self.a.largest_playlist(), ("Chill", 3))
        self.assertEqual(self.a.smallest_playlist(), ("Workout", 2))

    def test_duplicate_percentage(self):
        self.assertEqual(self.a.duplicate_percentage(), 20.0)   # 1 repeat out of 5

    def test_empty_library(self):
        a = PlaylistAnalytics(PlaylistManager())
        self.assertEqual((a.total_songs(), a.duplicate_percentage()), (0, 0.0))
        self.assertIsNone(a.largest_playlist())
        self.assertIn("No songs", a.report_lines()[0])

    def test_report_does_not_change_data(self):
        self.a.report_lines()
        self.assertEqual(self.a.total_songs(), 5)


class TestAuditLog(unittest.TestCase):
    def test_log_and_read(self):
        with tempfile.TemporaryDirectory() as d:
            log = AuditLog(os.path.join(d, "log.txt"), clock=lambda: datetime(2026, 1, 2, 3, 4, 5))
            self.assertTrue(log.log("LOGIN_SUCCESS", "user=user123"))
            log.log("ACTION", "Add song")
            self.assertEqual(log.read_all(), ["2026-01-02 03:04:05 | LOGIN_SUCCESS | user=user123",
                                              "2026-01-02 03:04:05 | ACTION | Add song"])

    def test_unwritable_path_does_not_crash(self):
        self.assertFalse(AuditLog("/no_such_folder_xyz/log.txt").log("X"))

    def test_read_missing_file(self):
        self.assertEqual(AuditLog("definitely_missing_log.txt").read_all(), [])


class TestParsing(unittest.TestCase):
    def test_parse_song_item(self):
        self.assertEqual(PlaylistManager.parse_song_item(" A - B - C "), ("A", "B", "C"))
        with self.assertRaises(ValueError):
            PlaylistManager.parse_song_item("only - two")


class TestLoadFromUrl(unittest.TestCase):
    """Loading playlists from a URL (file:// URLs let us test without internet)."""
    def test_load_from_file_url(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "songs.txt"
            p.write_text("Rock: A - B - C; D - E - F\n", encoding="utf-8")
            m = PlaylistManager()
            self.assertEqual(m.load_from_url(p.as_uri()), (1, 0))
            self.assertEqual(len(m.get_playlist("Rock").songs), 2)

    def test_rejects_unsupported_scheme(self):
        with self.assertRaises(ValueError):
            PlaylistManager().load_from_url("ftp://example.com/songs.txt")

    def test_unreachable_file_url(self):
        with self.assertRaises(OSError):
            PlaylistManager().load_from_url("file:///no/such/songs_file.txt")

    def test_load_from_lines(self):
        m = PlaylistManager()
        self.assertEqual(m.load_from_lines(["Pop: X - Y - Z", "bad line"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
