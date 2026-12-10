"""Console interface for the Music Playlist Sorter. Run: python main.py"""
import getpass
from auth import Authenticator
from manager import PlaylistManager
from audit import AuditLog
from analytics import PlaylistAnalytics

WIDTH = 56  # width of banners and dividers

# Readable names for the audit log, keyed by menu choice
OPERATIONS = {"1": "Add song", "2": "Change song", "3": "Rename playlist",
              "4": "Remove playlist", "5": "Remove song", "6": "Find duplicates",
              "7": "Sort playlists", "8": "Sort songs", "9": "Shuffle songs",
              "10": "Export to file", "11": "Load from file", "12": "Show all playlists",
              "13": "Analytics report", "0": "Exit"}

MENU = """
  PLAYLIST OPERATIONS
   1. Add song to a playlist
   2. Change song in a playlist
   3. Rename a playlist
   4. Remove a playlist
   5. Remove a song from a playlist

  ORGANISE
   6. Find duplicated songs
   7. Sort playlists by name (A-Z)
   8. Sort songs in each playlist (A-Z)
   9. Shuffle songs in each playlist

  FILES & VIEW
  10. Export playlists to a file
  11. Load playlists from a file or URL
  12. Show all playlists
  13. Analytics report  (extra feature)

   0. Exit
"""


def banner(text):
    """Print a boxed heading line of fixed width.

    Args:
        text (str): the heading to display.
    """
    print("\n" + "=" * WIDTH)
    print(text.center(WIDTH))
    print("=" * WIDTH)


def section(text):
    """Print a smaller heading with an underline for an operation."""
    print(f"\n--- {text} ---")


def pause():
    """Wait for Enter so output stays readable before the menu redraws."""
    input("\nPress Enter to continue...")


def ok(message):
    """Print a success message."""
    print(f"  [OK]    {message}")


def fail(message):
    """Print a failure / warning message."""
    print(f"  [ERROR] {message}")


def ask(prompt):
    """Read a line of input with a consistent '>' style prompt."""
    return input(f"  {prompt}: ")


def login(auth, audit):
    """Prompt for credentials until success or lockout.

    Args:
        auth (Authenticator): handles checking and lockout.
        audit (AuditLog): records every login outcome.
    Returns:
        bool: True if logged in, False if locked out.
    """
    banner("MUSIC PLAYLIST SORTER - LOGIN")
    while True:
        if auth.is_locked():
            fail(f"Account locked. Try again in {auth.remaining_lock_seconds()} seconds "
                 "(5 minutes after 3 failed attempts).")
            return False
        user = ask("Username")
        pwd = getpass.getpass("  Password: ")   # hidden input
        result = auth.login(user, pwd)
        if result == "ok":
            audit.log("LOGIN_SUCCESS", f"user={user}")
            ok("Login successful. Welcome!")
            return True
        if result == "locked":
            audit.log("ACCOUNT_LOCKED", f"user={user} - 3 failed attempts, locked 5 minutes")
            fail("Too many failed attempts. Locked for 5 minutes.")
            return False
        audit.log("LOGIN_FAILED", f"user={user} attempt={auth.failed_attempts}")
        fail(f"Invalid credentials. Attempt {auth.failed_attempts} of 3.")


def show_all(mgr):
    """Print every playlist with numbered songs in a readable layout."""
    section("ALL PLAYLISTS")
    if not mgr.playlists:
        print("  (no playlists yet - add a song or load a file)")
        return
    for p in mgr.playlists:
        # conditional expression adds an 's' only when the count is not exactly 1
        print(f"\n  {p.name}  ({len(p.songs)} song{'s' if len(p.songs) != 1 else ''})")
        print("  " + "-" * (WIDTH - 4))
        if not p.songs:
            print("    (empty)")
        for i, s in enumerate(p.songs, 1):
            print(f"   {i:>2}. {s.name:<24} {s.singer:<18} [{s.genre}]")


def list_names(mgr):
    """Show existing playlist names as a hint before asking the user for one."""
    if mgr.playlists:
        print("  Existing playlists: " + ", ".join(p.name for p in mgr.playlists))


def show_duplicates(mgr):
    """Display each duplicated song and every playlist that contains it."""
    section("DUPLICATED SONGS")
    dups = mgr.find_duplicates()
    if not dups:
        ok("No duplicated songs found.")
        return
    print(f"  Found {len(dups)} duplicated song(s):\n")
    for (name, singer), playlists in dups.items():
        print(f"   * '{name.title()}' by {singer.title()}")
        print(f"       found in: {', '.join(playlists)}")


def show_analytics(mgr):
    """Print the analytics report (extra feature)."""
    section("ANALYTICS REPORT")
    for line in PlaylistAnalytics(mgr).report_lines():
        print(line)


def handle_choice(mgr, choice):
    """Run the operation matching the menu choice.

    Returns:
        bool: False when the user chose to exit, otherwise True.
    """
    if choice == "1":
        section("ADD SONG")
        list_names(mgr)
        song = mgr.add_song(ask("Playlist name"), ask("Song name"),
                            ask("Singer"), ask("Genre"))
        ok(f"Added: {song}")
    elif choice == "2":
        section("CHANGE SONG  (leave a field blank to keep it)")
        list_names(mgr)
        done = mgr.change_song(ask("Playlist name"), ask("Current song name"),
                               ask("New song name"), ask("New singer"), ask("New genre"))
        # one-line if/else: call ok() on success, otherwise fail()
        ok("Song updated.") if done else fail("Song or playlist not found.")
    elif choice == "3":
        section("RENAME PLAYLIST")
        list_names(mgr)
        done = mgr.rename_playlist(ask("Current name"), ask("New name"))
        ok("Playlist renamed.") if done else fail(
            "Rename failed (playlist missing, empty name, or name already used).")
    elif choice == "4":
        section("REMOVE PLAYLIST")
        list_names(mgr)
        name = ask("Playlist to remove")
        if mgr.get_playlist(name) and ask("Delete it and ALL its songs? (y/n)").lower() != "y":
            print("  Cancelled.")
        else:
            ok("Playlist removed.") if mgr.remove_playlist(name) else fail("Playlist not found.")
    elif choice == "5":
        section("REMOVE SONG")
        list_names(mgr)
        done = mgr.remove_song(ask("Playlist name"), ask("Song name"))
        ok("Song removed.") if done else fail("Song or playlist not found.")
    elif choice == "6":
        show_duplicates(mgr)
    elif choice == "7":
        mgr.sort_playlists(); ok("Playlists sorted A-Z."); show_all(mgr)
    elif choice == "8":
        mgr.sort_all_songs(); ok("Songs sorted A-Z in every playlist."); show_all(mgr)
    elif choice == "9":
        mgr.shuffle_all_songs(); ok("Songs shuffled in every playlist."); show_all(mgr)
    elif choice == "10":
        section("EXPORT")
        path = ask("File name to save (e.g. playlists.txt)")
        mgr.export_to_file(path); ok(f"Exported {len(mgr.playlists)} playlist(s) to {path}")
    elif choice == "11":
        section("LOAD")
        source = ask("File name or URL (e.g. sample_playlists.txt)").strip()
        if source.lower().startswith(("http://", "https://", "file://")):
            print("  Downloading...")
            loaded, bad = mgr.load_from_url(source)      # download from the web
        else:
            loaded, bad = mgr.load_from_file(source)     # local file
        ok(f"Loaded {loaded} playlist line(s).")
        if bad:
            fail(f"{bad} invalid line(s) were skipped.")
    elif choice == "12":
        show_all(mgr)
    elif choice == "13":
        show_analytics(mgr)
    elif choice == "0":
        banner("Goodbye!")
        return False
    else:
        fail("Invalid option - please choose a number from 0 to 13.")
    return True


def run(mgr, audit):
    """Main menu loop: show menu, read a choice, run it, log it, repeat until exit."""
    running = True
    while running:
        banner("MAIN MENU")
        print(MENU)
        choice = input("  Choose an option (0-13): ").strip()
        try:
            running = handle_choice(mgr, choice)
            audit.log("ACTION", OPERATIONS.get(choice, f"invalid option '{choice}'"))
        except (ValueError, OSError) as e:   # empty input, missing file, etc.
            fail(str(e))
            audit.log("ERROR", f"{OPERATIONS.get(choice, 'unknown')}: {e}")
        if running:
            pause()


def main():
    """Program entry point: authenticate, then show the menu."""
    audit = AuditLog()
    if login(Authenticator(), audit):
        run(PlaylistManager(), audit)


if __name__ == "__main__":
    main()
