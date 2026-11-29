"""M6.5: a plain-text log file for each real match, with a time stamp on every line.

Only main.py's Game uses this, with the events of the match being played: the rules (battle.py)
never touch files, and the computer's imagined shots (ai.py, on copies of the Battle) never reach
a log. The files go in LOG_FOLDER, the "logs" folder next to this file, whatever folder the game
is started from. A file that can't be written never stops the game: the log just ends, and
`problem` says why.
"""
import datetime
from pathlib import Path

LOG_FOLDER = Path(__file__).resolve().parent / "logs"
STAMP = "%Y-%m-%d %H:%M:%S"


class MatchLog:
    """One match's log file. start() creates it; write() adds lines; close() ends it.

    folder: where the file goes (created if missing). clock: gives the time of each line (the
    tests pass a fixed one).
    """

    def __init__(self, folder=LOG_FOLDER, clock=datetime.datetime.now):
        self.folder = Path(folder)
        self.clock = clock
        self.path = None  # the file, once start() has created it
        self.problem = None  # why the log stopped (a file error), or None
        self._file = None

    @property
    def active(self):
        """True between a successful start() and close() (or the first file error)."""
        return self._file is not None

    def start(self, lines):
        """Create a new file named after the time, e.g. match_2026-11-28_15-07-42.txt (with _2, _3
        if a match already started in that second), and write `lines`. Returns True if it worked."""
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            base = self.clock().strftime("match_%Y-%m-%d_%H-%M-%S")
            for number in range(1, 100):
                path = self.folder / (base + ("" if number == 1 else f"_{number}") + ".txt")
                try:
                    self._file = open(path, "x", encoding="utf-8")  # "x": never overwrite a log
                    break
                except FileExistsError:
                    continue
            else:
                raise OSError(f"too many logs named {base}")
            self.path = path
        except OSError as error:
            self._fail(error)
            return False
        return self.write(lines)

    def write(self, lines):
        """Add `lines`, each after the current time. Returns False if the log is not active."""
        if self._file is None:
            return False
        stamp = self.clock().strftime(STAMP)
        try:
            for line in lines:
                self._file.write(f"[{stamp}] {line}\n")
            self._file.flush()  # a crash later still leaves everything written so far
        except OSError as error:
            self._fail(error)
            return False
        return True

    def close(self, lines=()):
        """Write the last `lines` and close the file. Closing twice is harmless."""
        if self._file is None:
            return
        self.write(lines)
        try:
            if self._file is not None:
                self._file.close()
        except OSError as error:
            self.problem = str(error)
        self._file = None

    def _fail(self, error):
        self.problem = str(error) or type(error).__name__
        if self._file is not None:
            try:
                self._file.close()
            except OSError:
                pass
        self._file = None
