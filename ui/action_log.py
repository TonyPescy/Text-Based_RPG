"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 9, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: action_log.py
Purpose: Houses all action_log classes and methods for the UI.
"""

# Imports
from collections import deque
from dataclasses import dataclass


class ActionLog:
    MAX_ENTRIES = 10

    @dataclass(frozen=True)
    class Memento:
        entries: tuple

    def __init__(self):
        self.__entries = deque(maxlen=self.MAX_ENTRIES)

    # Add Entry
    # Records a gameplay event and discards the oldest entry when full.
    # Params: turn - int - Current turn; message - str - Event description
    # Returns: None
    def add_entry(self, turn, message):
        if (
            type(turn) is not int
            or turn < 1
            or not isinstance(message, str)
            or not message.strip()
        ):
            raise ValueError("Invalid action log entry!")
        self.__entries.append((turn, message))

    # Get Entries
    # Returns an immutable snapshot of recent events.
    # Params: None
    # Returns: tuple - Recent events
    def get_entries(self):
        return tuple(self.__entries)

    # Clear
    # Removes all recorded events.
    # Params: None
    # Returns: None
    def clear(self):
        self.__entries.clear()

    # Create Memento
    # Captures the current log.
    # Params: None
    # Returns: ActionLog.Memento
    def create_memento(self):
        return self.Memento(self.get_entries())

    # Restore
    # Validates and restores a saved log without modifying it on failure.
    # Params: memento - ActionLog.Memento
    # Returns: None
    def restore(self, memento):
        if not isinstance(memento, self.Memento):
            raise TypeError("Invalid ActionLog Memento!")
        if (
            not isinstance(memento.entries, tuple)
            or len(memento.entries) > self.MAX_ENTRIES
        ):
            raise ValueError("Invalid action log!")
        restored = ActionLog()
        for entry in memento.entries:
            if not isinstance(entry, tuple) or len(entry) != 2:
                raise ValueError("Invalid action log entry!")
            restored.add_entry(*entry)
        self.__entries = restored.__entries
