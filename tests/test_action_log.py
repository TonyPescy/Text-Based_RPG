"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 9, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_action_log.py
Purpose: Utilizes unittest to test action log functionality.
"""

# Imports
import unittest
from action_log import ActionLog
from command_line_interface import CLI
from dungeon_ui import DungeonUI
from contextlib import redirect_stdout
from io import StringIO


class TestActionLog(unittest.TestCase):
    def test_capacity_and_snapshot(self):
        log = ActionLog()
        for turn in range(1, 13):
            log.add_entry(turn, str(turn))
        self.assertEqual(len(log.get_entries()), 10)
        self.assertEqual(log.get_entries()[0], (3, "3"))
        saved = log.create_memento()
        log.clear()
        log.restore(saved)
        self.assertEqual(log.get_entries(), saved.entries)

    def test_invalid_restore_preserves_log(self):
        log = ActionLog()
        log.add_entry(1, "Wait")
        with self.assertRaises(ValueError):
            log.restore(ActionLog.Memento(((0, "Invalid"),)))
        self.assertEqual(log.get_entries(), ((1, "Wait"),))

    def test_wait_undo_redo_and_render(self):
        cli = CLI()
        with redirect_stdout(StringIO()):
            cli.process_command("new game 9 9 warrior")
            before = cli.game_state.get_action_log()
            cli.process_command("tick")
            after = cli.game_state.get_action_log()
            self.assertIn((1, "Player waited."), after)
            self.assertIn(
                "Player waited.", DungeonUI().render_action_log(cli.game_state)
            )
            cli.process_command("undo")
            self.assertEqual(cli.game_state.get_action_log(), before)
            cli.process_command("redo")
            self.assertEqual(cli.game_state.get_action_log(), after)
            cli.process_command("new game 9 9 mage")
            self.assertEqual(cli.game_state.get_action_log(), ())
