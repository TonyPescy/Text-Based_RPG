"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 8, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_dungeon_map_renderer.py
Purpose: Utilizes unittest to test all of the classes and methods in dungeon_map_renderer.py file
"""

"""
NOTE: These commands are written with the idea that they will only be called with
the correct typing or the expected correct parameters from the CLIs process command. 
As such this testing may lack certain cases. This is handled in the CLI, which is
why the CLI test file is far larger than any other test file. To avoid the extra 
redundant code in this file as well as the grid.py, we will only be looking at 
cases that can be tested without an entire refactor of all of the entire game logic.

TLDR: This will primarily test only success cases as any and all error handling of 
these functions are handled within the CLI prior to calling this function.
"""

# Imports
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from ui import DungeonMapRenderer
from dungeons import DungeonFloor
from game import GameState
from commands import CommandManager


class TestDungeonMapRenderer(unittest.TestCase):
    def setUp(self):
        self.renderer = DungeonMapRenderer()
        self.game = GameState()
        self.game.create_grid(7, 5)

    def symbol(self, x=2, y=2, floor=None):
        return self.renderer.get_tile_symbol(self.game, floor, x, y)

    def mock_tile(self, terrain="Floor", occupants=(), items=()):
        game = Mock()
        game.get_game_tile_info.return_value = SimpleNamespace(
            tile_type=terrain, occupants=occupants, item_list=items
        )
        game.get_entity_from_list.return_value = None
        return game

    def test_terrain_symbols(self):
        for terrain, expected in [
            ("Floor", "."),
            ("Wall", "#"),
            ("ShallowWater", "~"),
            ("Forest", "T"),
        ]:
            with self.subTest(terrain=terrain):
                self.game.set_game_grid_tile(2, 2, terrain)
                self.assertEqual(self.symbol(), expected)

    def test_entity_symbols_and_death(self):
        for kind, expected in [
            ("Warrior", "@"),
            ("Mage", "@"),
            ("Goblin", "G"),
            ("Skeleton", "S"),
            ("Ogre", "O"),
        ]:
            with self.subTest(kind=kind):
                self.game = GameState()
                self.game.create_grid(7, 5)
                eid = self.game.spawn_entity(2, 2, kind)
                self.assertEqual(self.symbol(), expected)
                self.game.get_entity_from_list(eid).handle_death()
                self.assertEqual(self.symbol(), "X")

    def test_loot_over_terrain(self):
        for terrain in ("Floor", "Forest", "ShallowWater"):
            with self.subTest(terrain=terrain):
                self.game = GameState()
                self.game.create_grid(7, 5)
                self.game.set_game_grid_tile(2, 2, terrain)
                self.game.spawn_loot(2, 2, "IronSword")
                self.game.spawn_loot(2, 2, "IronSword")
                self.assertEqual(self.symbol(), "$")

    def test_priority_matrix(self):
        for endpoint in (None, "entrance", "exit", "both"):
            for loot in (False, True):
                for occupant in ("none", "missing", "living", "dead", "unknown"):
                    with self.subTest(endpoint=endpoint, loot=loot, occupant=occupant):
                        game = self.mock_tile(
                            "Forest",
                            () if occupant == "none" else (1,),
                            (object(),) if loot else (),
                        )
                        floor = SimpleNamespace(
                            entrance=(
                                (2, 2) if endpoint in ("entrance", "both") else (0, 0)
                            ),
                            exit=(2, 2) if endpoint in ("exit", "both") else (4, 4),
                        )
                        if occupant in ("living", "dead", "unknown"):
                            entity = Mock()
                            entity.is_alive.return_value = occupant != "dead"
                            entity.get_info.return_value = SimpleNamespace(
                                e_type="invalid" if occupant == "unknown" else "Goblin"
                            )
                            game.get_entity_from_list.return_value = entity
                        expected = {"living": "G", "dead": "X", "unknown": "?"}.get(
                            occupant
                        )
                        if expected is None:
                            expected = (
                                "<"
                                if endpoint in ("entrance", "both")
                                else ">" if endpoint == "exit" else "$" if loot else "T"
                            )
                        self.assertEqual(
                            self.renderer.get_tile_symbol(game, floor, 2, 2), expected
                        )

    def test_missing_tile(self):
        game = Mock()
        game.get_game_tile_info.return_value = None
        self.assertEqual(self.renderer.get_tile_symbol(game, None, -1, 0), "?")
        game.get_entity_from_list.assert_not_called()

    def test_unknown_and_case_insensitive_terrain(self):
        for terrain, expected in [
            ("fOrEsT", "T"),
            ("WALL", "#"),
            ("unknown", "?"),
            ("", "?"),
        ]:
            with self.subTest(terrain=terrain):
                self.assertEqual(
                    self.renderer.get_tile_symbol(self.mock_tile(terrain), None, 0, 0),
                    expected,
                )

    def test_first_occupant_selected(self):
        game = self.mock_tile(occupants=(7, 8))
        entity = Mock()
        entity.is_alive.return_value = True
        entity.get_info.return_value = SimpleNamespace(e_type="oGrE")
        game.get_entity_from_list.return_value = entity
        self.assertEqual(self.renderer.get_tile_symbol(game, None, 0, 0), "O")
        game.get_entity_from_list.assert_called_once_with(7)

    def test_no_map(self):
        with self.assertRaisesRegex(ValueError, "^Map does not exist!$"):
            self.renderer.render_map(GameState())

    def test_exact_standalone_output(self):
        self.game.set_game_grid_tile(0, 0, "Wall")
        self.game.set_game_grid_tile(6, 0, "Forest")
        self.game.set_game_grid_tile(0, 4, "ShallowWater")
        self.game.spawn_entity(3, 2, "Mage")
        self.game.spawn_loot(6, 4, "IronSword")
        self.assertEqual(
            self.renderer.render_map(self.game),
            "\n".join(
                [
                    "Game Map - Turn 1",
                    "",
                    "    0 0 0 0 0 0 0",
                    "    0 1 2 3 4 5 6",
                    "00  # . . . . . T",
                    "01  . . . . . . .",
                    "02  . . . @ . . .",
                    "03  . . . . . . .",
                    "04  ~ . . . . . $",
                    "",
                    "Legend:",
                    "@ = Player | G = Goblin | S = Skeleton | O = Ogre",
                    "# = Wall | . = Floor | ~ = Water | T = Forest",
                    "$ = Loot | X = Dead Entity",
                    "< = Entrance | > = Exit | ? = Unknown",
                ]
            ),
        )

    def test_dimensions_and_coordinate_labels(self):
        for width, height in [(5, 5), (5, 50), (50, 5), (10, 11), (11, 10), (50, 50)]:
            with self.subTest(width=width, height=height):
                game = GameState()
                game.create_grid(width, height)
                lines = self.renderer.render_map(game).splitlines()
                self.assertEqual(len(lines), height + 10)
                self.assertEqual(
                    lines[2], "    " + " ".join(str(x // 10) for x in range(width))
                )
                self.assertEqual(
                    lines[3], "    " + " ".join(str(x % 10) for x in range(width))
                )
                for y in range(height):
                    self.assertEqual(
                        lines[4 + y], f"{y:02d}  " + " ".join(["."] * width)
                    )

    def test_row_major_iteration(self):
        with patch.object(self.renderer, "get_tile_symbol", return_value=".") as symbol:
            self.renderer.render_map(self.game)
        self.assertEqual(
            [c.args for c in symbol.call_args_list],
            [(self.game, None, x, y) for y in range(5) for x in range(7)],
        )

    def test_dungeon_header_and_endpoints(self):
        floor = DungeonFloor(12, grid=self.game._GameState__grid)
        floor.set_entrance(0, 0)
        floor.set_exit(6, 4)
        self.game._GameState__current_floor = floor
        self.game.advance_turn()
        lines = self.renderer.render_map(self.game).splitlines()
        self.assertEqual(lines[0], "Dungeon Floor 12 - Turn 2")
        self.assertEqual(lines[4][4], "<")
        self.assertEqual(lines[8][-1], ">")
        self.game.spawn_entity(0, 0, "Warrior")
        self.assertEqual(self.renderer.render_map(self.game).splitlines()[4][4], "@")
        self.game.move_entity(1, 6, 4)
        lines = self.renderer.render_map(self.game).splitlines()
        self.assertEqual(lines[4][4], "<")
        self.assertEqual(lines[8][-1], "@")

    def test_generated_dungeon_render_is_read_only(self):
        for kind in ("Warrior", "Mage"):
            with self.subTest(kind=kind):
                game = GameState()
                game.create_new_game(15, 10, kind)
                manager = CommandManager()
                before = game.create_memento(manager)
                rendered = self.renderer.render_map(game)
                self.assertEqual(rendered, self.renderer.render_map(game))
                self.assertEqual(before, game.create_memento(manager))
                info = game.get_current_floor_info()
                lines = rendered.splitlines()
                x, y = info.entrance
                self.assertEqual(lines[4 + y][4 + 2 * x], "@")
                x, y = info.exit
                self.assertEqual(lines[4 + y][4 + 2 * x], ">")
                self.assertEqual(
                    sum(row[4:].count("@") for row in lines[4 : 4 + info.height]), 1
                )


if __name__ == "__main__":
    unittest.main()
