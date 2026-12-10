"""Menu / interface tests: drive the real console menu with scripted input (requirement 11)."""
import io, os, sys, tempfile, unittest
from contextlib import redirect_stdout
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main
from audit import AuditLog
from auth import Authenticator
from manager import PlaylistManager


def run_menu(inputs, mgr=None):
    """Run main.run() feeding 'inputs' as the typed lines; return (screen_text, manager)."""
    mgr = mgr or PlaylistManager()
    buf = io.StringIO()
    with tempfile.TemporaryDirectory() as d, \
         patch("builtins.input", side_effect=inputs), redirect_stdout(buf):
        main.run(mgr, AuditLog(os.path.join(d, "log.txt")))
    return buf.getvalue(), mgr


class TestMenuSession(unittest.TestCase):
    def test_full_session_all_operations(self):
        with tempfile.TemporaryDirectory() as d:
            export_path = os.path.join(d, "out.txt")
            out, mgr = run_menu([
                "1", "Chill", "Believer", "Imagine Dragons", "Rock", "",     # 1 add
                "1", "Workout", "Believer", "Imagine Dragons", "Rock", "",
                "1", "Workout", "Alpha", "Zed", "Pop", "",
                "2", "Workout", "Alpha", "Omega", "", "Jazz", "",            # 2 change
                "6", "",                                                     # 6 duplicates
                "3", "Chill", "Relax", "",                                   # 3 rename
                "5", "Workout", "Omega", "",                                 # 5 remove song
                "7", "", "8", "", "9", "",                                   # 7,8,9
                "12", "",                                                    # show all
                "10", export_path, "",                                       # 10 export
                "4", "Relax", "y", "",                                       # 4 remove playlist
                "0"])
            self.assertIn("Added: Believer - Imagine Dragons - Rock", out)
            self.assertIn("Song updated.", out)
            self.assertIn("found in: Chill, Workout", out)       # duplicate shows both playlists
            self.assertIn("Playlist renamed.", out)
            self.assertIn("Song removed.", out)
            self.assertIn("Playlists sorted A-Z.", out)
            self.assertIn("Playlist removed.", out)
            self.assertEqual([p.name for p in mgr.playlists], ["Workout"])
            with open(export_path) as f:
                self.assertEqual(f.read(), "Relax: Believer - Imagine Dragons - Rock\n"
                                           "Workout: Believer - Imagine Dragons - Rock\n")

    def test_invalid_option_does_not_crash(self):
        out, _ = run_menu(["99", "", "0"])
        self.assertIn("Invalid option", out)

    def test_empty_song_name_shows_error(self):
        out, mgr = run_menu(["1", "Pop", "", "Singer", "Pop", "", "0"])
        self.assertIn("[ERROR]", out)
        self.assertEqual(mgr.playlists, [])

    def test_missing_file_shows_error(self):
        out, _ = run_menu(["11", "no_such_file_123.txt", "", "0"])
        self.assertIn("[ERROR]", out)

    def test_remove_playlist_can_be_cancelled(self):
        mgr = PlaylistManager(); mgr.add_song("Keep", "A", "B", "C")
        run_menu(["4", "Keep", "n", "", "0"], mgr)
        self.assertEqual(len(mgr.playlists), 1)

    def test_analytics_option(self):
        mgr = PlaylistManager(); mgr.add_song("P", "A", "B", "Rock")
        out, _ = run_menu(["13", "", "0"], mgr)
        self.assertIn("ANALYTICS REPORT", out)


class TestLoginFlow(unittest.TestCase):
    def _login(self, creds):
        """creds: list of (username, password) tried in order. Returns (result, screen)."""
        users = [u for u, _ in creds]; pwds = [p for _, p in creds]
        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as d, \
             patch("builtins.input", side_effect=users), \
             patch("getpass.getpass", side_effect=pwds), redirect_stdout(buf):
            result = main.login(Authenticator(), AuditLog(os.path.join(d, "log.txt")))
        return result, buf.getvalue()

    def test_login_success(self):
        result, out = self._login([("user123", "Givemetheykey123")])
        self.assertTrue(result); self.assertIn("Login successful", out)

    def test_retry_then_success(self):
        result, out = self._login([("user123", "bad"), ("user123", "Givemetheykey123")])
        self.assertTrue(result); self.assertIn("Attempt 1 of 3", out)

    def test_three_failures_lock(self):
        result, out = self._login([("a", "b")] * 3)
        self.assertFalse(result); self.assertIn("Locked for 5 minutes", out)


if __name__ == "__main__":
    unittest.main()
