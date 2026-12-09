"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 9, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_ui.py
Purpose: Utilizes unittest to test Generic functionality.
"""

# Imports
import io
import re
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from command_line_interface import CLI
from dungeon_map_renderer import DungeonMapRenderer
from dungeon_ui import DungeonUI, clear_interactive_screen


class TestUI(unittest.TestCase):
    def setUp(self):
        self.cli = CLI()
        self.gs = self.cli.game_state
        self.ui = DungeonUI()

    def run_command(self, command):
        with redirect_stdout(io.StringIO()) as output:
            self.cli.process_command(command)
        return output.getvalue()

    def test_viewport_and_full_map(self):
        self.run_command("new game 50 50 warrior")
        renderer = DungeonMapRenderer()
        for position in ((1, 1), (25, 25), (48, 48)):
            with patch.object(self.gs, "get_player_info") as player:
                player.return_value.position = position
                rows = re.findall(
                    r"^(\d\d)  (.+)$", renderer.render_viewport(self.gs), re.M
                )
                self.assertEqual(len(rows), 11)
                self.assertTrue(all(len(row) == 11 for _, row in rows))
                self.assertIn(position[1], [int(y) for y, _ in rows])
        self.assertEqual(
            len(re.findall(r"^\d\d  ", renderer.render_map(self.gs), re.M)), 50
        )

    def test_interactive_clear(self):
        # Non-interactive terminal
        with patch("dungeon_ui.is_interactive_terminal", return_value=False), patch(
            "dungeon_ui.os.system"
        ) as system, redirect_stdout(io.StringIO()) as output:
            clear_interactive_screen()
            system.assert_not_called()
            self.assertEqual(output.getvalue(), "")

        # Linux terminal
        with patch("dungeon_ui.is_interactive_terminal", return_value=True), patch(
            "dungeon_ui.os.name", "posix"
        ), redirect_stdout(io.StringIO()) as output:
            clear_interactive_screen()
            self.assertEqual(output.getvalue(), "\033[2J\033[H")

        # Windows terminal
        with patch("dungeon_ui.is_interactive_terminal", return_value=True), patch(
            "dungeon_ui.os.name", "nt"
        ), patch("dungeon_ui.os.system") as system:
            clear_interactive_screen()
            system.assert_called_once_with("cls")

    def test_title_and_hints(self):
        self.assertIn("load <filename>", self.ui.render_title_screen())
        self.assertIn("quit", self.ui.render_title_screen())
        self.run_command("new game 9 9 mage")
        self.gs.update_single_entity_stat(1, "health", 1)
        self.gs.update_single_entity_stat(1, "mana", 0)
        hints = self.ui.render_context_hints(self.gs)
        self.assertIn("Low health", hints)
        self.assertIn("Low mana", hints)
        self.gs.get_entity_from_list(1).handle_death()
        self.assertIn("Run ended", self.ui.render_context_hints(self.gs))
        with redirect_stdout(io.StringIO()) as output:
            self.cli.display_game_over()
        self.assertIn("Enemies Defeated: 0", output.getvalue())
        self.assertIn("Turns Survived: 0", output.getvalue())
        self.assertIn("quit", output.getvalue())

    def test_defeat_count_history_and_persistence(self):
        self.run_command("new game 9 9 warrior")
        for info in self.gs.get_all_entities_info():
            if info.id != 1:
                self.gs.remove_entity_from_game(info.id)
        p = self.gs.get_player_info()
        x, y = p.position
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if self.gs.is_tile_passable(a, b):
                eid = self.gs.spawn_entity(a, b, "goblin")
                break
        else:
            self.fail("No adjacent tile")
        self.gs.update_single_entity_stat(eid, "health", 1)
        self.assertNotIn("error:", self.run_command(f"attack 1 {eid}"))
        self.assertEqual(self.gs.get_enemies_defeated(), 1)
        self.run_command("undo")
        self.assertEqual(self.gs.get_enemies_defeated(), 0)
        self.run_command("redo")
        self.assertEqual(self.gs.get_enemies_defeated(), 1)
        manager = self.cli.game_state_manager
        data = manager.memento_to_data(self.gs.create_memento(self.cli.command_manager))
        manager.validate_save_data(data)
        self.gs.restore(
            manager.data_to_memento(data), self.cli.command_manager, manager
        )
        self.assertEqual(self.gs.get_enemies_defeated(), 1)
        self.run_command("new game 9 9 mage")
        self.assertEqual(self.gs.get_enemies_defeated(), 0)
