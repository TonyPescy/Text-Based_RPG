"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 23, 2026
Filename: live_terminal_input.py
Purpose: Prevents blocking of reading inputs when screen auto refreshes.
"""

# Imports
import codecs
import os
import sys
import time


# Live Terminal Input
# Handles platform-specific keyboard input while the multiplayer UI is active
class LiveTerminalInput:

    # Interval for checking for the key
    POLL_INTERVAL = 0.05

    def __init__(self):
        self.__windows = os.name == "nt"
        self.__fd = None
        self.__terminal_settings = None
        self.__decoder = None
        self.__escape = ""
        self.__escape_deadline = 0.0
        self.__high_surrogate = ""

    # Enter
    # Prepares the keyboard for character-by-character input
    # Params: None
    # Returns: LiveTerminalInput
    def __enter__(self):
        if not self.__windows:
            # Unix terminals normally wait for Enter before delivering input
            import termios
            import tty

            self.__fd = sys.stdin.fileno()
            self.__terminal_settings = termios.tcgetattr(self.__fd)
            self.__decoder = codecs.getincrementaldecoder(
                sys.stdin.encoding or "utf-8"
            )(errors="replace")

            # Disable line buffering and echo, but retain Ctrl+C handling
            tty.setcbreak(self.__fd, termios.TCSANOW)

        return self

    # Exit
    # Restores normal terminal input even when leaving through an exception
    # Params: exception_type; exception; traceback
    # Returns: None
    def __exit__(self, exception_type, exception, traceback):
        if self.__terminal_settings is not None:
            import termios

            termios.tcsetattr(self.__fd, termios.TCSANOW, self.__terminal_settings)
            self.__terminal_settings = None

    # Read Key
    # Waits briefly for an available keystroke without waiting for Enter
    # Params: None
    # Returns: str or None - Key if available
    def read_key(self):
        if self.__windows:
            return self.__read_windows_key()

        return self.__read_unix_key()

    # Read Windows Key
    # Polls the Windows console and ignores extended keys (arrows, function keys)
    # Params: None
    # Returns: str or None
    def __read_windows_key(self):
        import msvcrt

        # No input yet - yield control to the UI after a short delay
        if not msvcrt.kbhit():
            time.sleep(self.POLL_INTERVAL)
            return None

        key = msvcrt.getwch()

        # Extended keys have a prefix followed by a second character
        if key in ("\x00", "\xe0"):
            msvcrt.getwch()
            return None

        # Windows may provide supplementary Unicode characters as two code units
        if 0xD800 <= ord(key) <= 0xDBFF:
            self.__high_surrogate = key
            return None

        if 0xDC00 <= ord(key) <= 0xDFFF:
            high_surrogate = self.__high_surrogate
            self.__high_surrogate = ""
            if not high_surrogate:
                return None
            return (
                (high_surrogate + key)
                .encode("utf-16-le", errors="surrogatepass")
                .decode("utf-16-le")
            )

        self.__high_surrogate = ""
        return key

    # Read Unix Key
    # Polls the terminal and decodes characters without blocking the UI
    # Params: None
    # Returns: str or None
    def __read_unix_key(self):
        import select

        readable, _, _ = select.select([self.__fd], [], [], self.POLL_INTERVAL)
        if not readable:
            return None

        # Read directly from the descriptor to avoid buffered read-ahead
        data = os.read(self.__fd, 1)
        if not data:
            raise EOFError

        key = self.__decoder.decode(data)
        if not key:
            return None

        # Ignore terminal escape sequences so arrow keys do not insert text
        if time.monotonic() > self.__escape_deadline:
            self.__escape = ""

        if key == "\x1b":
            self.__escape = key
            self.__escape_deadline = time.monotonic() + 0.1
            return None

        if self.__escape == "\x1b":
            self.__escape = key if key in ("[", "O") else ""
            return None

        if self.__escape:
            if "@" <= key <= "~":
                self.__escape = ""
            return None

        return key
