"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 8, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_dungeon_ui.py
Purpose: Utilizes unittest to test all of the classes and methods in dungeon_ui.py file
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
from ui import DungeonUI, DungeonMapRenderer
from game import GameState
from commands import CommandManager
from entities import Entity


class TestDungeonUI(unittest.TestCase):
    def setUp(self):
        self.ui = DungeonUI()
        self.game = GameState()

    def make_world(self, kind="Warrior"):
        self.game = GameState()
        self.game.create_new_game(7, 9, kind)
        return self.game.get_entity_from_list(1)

    def mock_player(self, **kwargs):
        game = Mock()
        game.get_player_info.return_value = SimpleNamespace(id=1, **kwargs)
        game.is_game_over.return_value = False
        return game

    def test_stat_bar_boundaries(self):
        for current, maximum, filled in [
            (-1, 100, 0),
            (0, 100, 0),
            (1, 100, 0),
            (4.99, 100, 1),
            (5, 100, 2),
            (49.99, 100, 19),
            (50, 100, 20),
            (99.99, 100, 39),
            (100, 100, 40),
            (101, 100, 40),
            (1, 0, 0),
            (0, 0, 0),
            (5, -1, 0),
            (0.5, 1, 20),
        ]:
            with self.subTest(current=current, maximum=maximum):
                self.assertEqual(
                    self.ui.generate_stat_bar(current, maximum),
                    "[" + "#" * filled + "-" * (40 - filled) + "]",
                )

    def test_header_exact(self):
        self.assertEqual(
            self.ui.render_header(),
            "\n".join(
                [
                    "=" * 120,
                    "TEXT-BASED RPG".center(120),
                    "ROGUELIKE DUNGEON".center(120),
                    "=" * 120,
                ]
            ),
        )

    def test_missing_player_sections(self):
        self.assertEqual(self.ui.render_player_hud(self.game), "Player does not exist!")
        for method in (
            "render_available_movement_positions",
            "render_equipment",
            "render_backpack",
            "render_dungeon_information",
            "render_current_tile_items",
        ):
            with self.subTest(method=method):
                self.assertEqual(getattr(self.ui, method)(self.game), "")

    def test_player_hud(self):
        for kind in ("Warrior", "Mage"):
            with self.subTest(kind=kind):
                self.make_world(kind)
                p = self.game.get_player_info()
                text = self.ui.render_player_hud(self.game)
                self.assertIn(f"Player: {p.e_type} [1]", text)
                self.assertIn("Status: Alive", text)
                self.assertIn(f'HP: [{"#"*40}] {p.health:g}/{p.max_health:g}', text)
                self.assertIn(
                    f"Attack: {p.attack:g} | Defence: {p.defence:g} | Speed: {p.speed:g}",
                    text,
                )
                if kind == "Mage":
                    self.assertIn(f'MP: [{"#"*40}] {p.mana:g}/{p.max_mana:g}', text)
                    self.assertIn(f"Spell Power: {p.spell_power:g}", text)
                else:
                    self.assertNotIn("MP:", text)
                    self.assertNotIn("Spell Power:", text)

    def test_dead_player_hud(self):
        p = self.make_world()
        p.update_single_stat("Health", 0)
        p.handle_death()
        self.assertIn("Status: Dead", self.ui.render_player_hud(self.game))

    def test_movement_wrapping(self):
        for count in (0, 1, 5, 6, 7, 11, 12, 13, 24, 25):
            with self.subTest(count=count):
                game = self.mock_player()
                positions = [(i, 2) for i in range(count)]
                game.get_available_movement_positions.return_value = positions
                lines = self.ui.render_available_movement_positions(game).splitlines()
                self.assertEqual(lines[0], f"AVAILABLE MOVEMENT POSITIONS ({count})")
                game.get_available_movement_positions.assert_called_once_with(1)
                if count:
                    self.assertEqual(
                        lines[1:-1],
                        [
                            "  ".join(map(str, positions[i : i + 12]))
                            for i in range(0, count, 12)
                        ],
                    )
                    self.assertEqual(lines[-1], "Move using: move 1 <x> <y>")
                else:
                    self.assertEqual(lines[1:], ["No available movement positions!"])

    def test_empty_entities(self):
        self.assertEqual(
            self.ui.render_entities(self.game),
            "ENTITIES ON CURRENT FLOOR (0)\nNo entities on current floor!",
        )

    def test_entity_sorting_and_status(self):
        self.game.create_grid(7, 7)
        for x, kind in enumerate(("Warrior", "Goblin", "Skeleton", "Ogre")):
            self.game.spawn_entity(x, 2, kind)
        self.game.get_entity_from_list(2).handle_death()
        self.game.get_entity_from_list(3).update_single_stat("Health", 0)
        infos = self.game.get_all_entities_info()
        with patch.object(
            self.game, "get_all_entities_info", return_value=list(reversed(infos))
        ), patch.object(self.game, "get_player_info", return_value=infos[0]):
            lines = self.ui.render_entities(self.game).splitlines()
        self.assertEqual(lines[0], "ENTITIES ON CURRENT FLOOR (4)")
        self.assertEqual([int(line.split()[0]) for line in lines[3:]], [1, 2, 3, 4])
        for line, status in zip(lines[3:], ("Alive", "Dead", "Dead", "Alive")):
            self.assertIn(status, line)
        self.assertIn("(Player)", lines[3])
        self.assertTrue(all("(Player)" not in line for line in lines[4:]))

    def test_equipment_slots(self):
        self.make_world()
        self.assertEqual(
            self.ui.render_equipment(self.game),
            "EQUIPPED ITEMS\nWeapon: None\nArmor: None\nAccessory: None",
        )
        for name, slot in [
            ("IronSword", "Weapon"),
            ("IronChestplate", "Armor"),
            ("RingOfHaste", "Accessory"),
        ]:
            item = self.game.create_item(name, "Rare")
            self.game.equip_item(1, item, slot)
            info = item.get_info()
            self.assertIn(
                f"{slot}: [{info.item_id}] {info.rarity} {info.name}",
                self.ui.render_equipment(self.game),
            )

    def test_backpack_capacity_and_duplicate_names(self):
        self.make_world()
        for count in range(Entity.BACKPACK_SIZE + 1):
            with self.subTest(count=count):
                lines = self.ui.render_backpack(self.game).splitlines()
                self.assertEqual(
                    lines[0], f"Backpack: ({count}/{Entity.BACKPACK_SIZE})"
                )
                self.assertEqual(len(lines), Entity.BACKPACK_SIZE + 1)
                for i, item in enumerate(self.game.get_player_info().backpack, 1):
                    self.assertEqual(
                        lines[i], f"{i}. [{item.item_id}] {item.rarity} {item.name}"
                    )
                for i in range(count + 1, Entity.BACKPACK_SIZE + 1):
                    self.assertEqual(lines[i], f"{i}. Empty")
                if count < Entity.BACKPACK_SIZE:
                    self.game.add_item_to_backpack(
                        1, self.game.create_item("IronSword")
                    )

    def test_dungeon_exit_message(self):
        p = self.make_world()
        floor = self.game.get_current_floor_info()
        text = self.ui.render_dungeon_information(self.game)
        for line in (
            f"Dimensions: {floor.width}x{floor.height}",
            f"Entrance: {floor.entrance}",
            f"Exit: {floor.exit}",
            f"Player Position: {floor.entrance}",
        ):
            self.assertIn(line, text)
        self.assertNotIn("You have reached the exit!", text)
        self.game.move_entity(1, *floor.exit)
        self.assertIn(
            "You have reached the exit! Enter 'next floor' to advance.",
            self.ui.render_dungeon_information(self.game),
        )
        p.handle_death()
        self.assertNotIn(
            "You have reached the exit!", self.ui.render_dungeon_information(self.game)
        )

    def test_command_guide(self):
        for kind in ("Warrior", "Mage", None):
            for dead in (False, True):
                with self.subTest(kind=kind, dead=dead):
                    self.game = GameState()
                    if kind:
                        p = self.make_world(kind)
                        if dead:
                            p.handle_death()
                    lines = self.ui.render_command_guide(self.game).splitlines()
                    commands = {line.split()[0] for line in lines[1:]}
                    self.assertTrue(
                        {
                            "inspect",
                            "tile",
                            "map",
                            "ui",
                            "state-info",
                            "history",
                            "undo",
                            "redo",
                            "save",
                            "load",
                            "new",
                        }
                        <= commands
                    )
                    for command in (
                        "move",
                        "attack",
                        "pickup",
                        "drop",
                        "swap",
                        "use",
                        "tick",
                        "next",
                    ):
                        self.assertEqual(command in commands, bool(kind and not dead))
                    self.assertEqual("cast" in commands, kind == "Mage" and not dead)
                    self.assertEqual("inventory" in commands, kind is not None)

    def test_current_tile_items(self):
        p = self.make_world()
        pos = self.game.get_player_info().position
        self.assertEqual(
            self.ui.render_current_tile_items(self.game),
            "ITEMS ON CURRENT TILE: (0)\nNo items on current tile.",
        )
        items = [self.game.create_item("IronSword", r) for r in ("Common", "Rare")]
        for item in items:
            self.game.add_item_to_tile(*pos, item)
        lines = self.ui.render_current_tile_items(self.game).splitlines()
        self.assertEqual(lines[0], "ITEMS ON CURRENT TILE: (2)")
        for line, item in zip(lines[1:3], items):
            info = item.get_info()
            self.assertEqual(line, f"[{info.item_id}] {info.rarity} {info.name}")
        self.assertEqual(lines[-1], "Pick up using: pickup 1 <item_id>")
        p.handle_death()
        self.assertNotIn("Pick up using:", self.ui.render_current_tile_items(self.game))

    def test_missing_current_tile(self):
        game = self.mock_player(position=(2, 2))
        game.get_game_tile_info.return_value = None
        self.assertEqual(self.ui.render_current_tile_items(game), "")

    def test_render_ui_rejections(self):
        with self.assertRaisesRegex(ValueError, "^Map does not exist!$"):
            self.ui.render_ui(self.game)
        self.game.create_grid(5, 5)
        with self.assertRaisesRegex(ValueError, "^Dungeon run does not exist!$"):
            self.ui.render_ui(self.game)

    def test_modifier_display_missing_player(self):
        self.assertEqual(self.ui.render_active_modifiers(self.game), "")
        self.assertEqual(self.ui.render_status_effects(self.game), "")

    def test_modifier_formatting(self):
        groups = (
            ("Flat_modifiers", (("Speed", -2), ("Mana", 5))),
            ("Percent_modifiers", (("Attack", 25),)),
        )
        self.assertEqual(
            self.ui.format_effect_groups(groups, False), ["Speed: -2", "Attack: +25%"]
        )
        self.assertIn("Mana: +5", self.ui.format_effect_groups(groups, True))

    def test_status_effect_durations(self):
        player = self.make_world()
        self.assertEqual(
            self.ui.render_status_effects(self.game), "ACTIVE STATUS EFFECTS\nNone"
        )
        for name, turns in (("Haste", 3), ("Permanent bonus", -1)):
            player.add_temp_buff(
                {
                    "Name": name,
                    "Turns": turns,
                    "Effects": {
                        "Flat_modifiers": {"Speed": 3},
                        "Percent_modifiers": {"Attack": 25},
                    },
                }
            )
        player.update_stats(self.game)
        output = self.ui.render_status_effects(self.game)
        self.assertIn("Haste - 3 turn(s) remaining", output)
        self.assertIn("Permanent bonus - Permanent", output)
        self.assertIn("Speed: +3", output)
        self.assertIn("Attack: +25%", output)
        self.assertIn("Attack: +50%", self.ui.render_active_modifiers(self.game))

    def test_equipment_and_terrain_modifiers(self):
        game = self.mock_player(
            inventory=(
                SimpleNamespace(
                    item_id=1, name="Sword", effects=(("Attack", "+5"), ("Mana", "+2"))
                ),
            ),
            position=(1, 1),
            active_modifiers=(("Flat_modifiers", (("Attack", 5), ("Speed", -2))),),
        )
        game.get_game_tile_info.return_value = SimpleNamespace(
            tile_type="ShallowWater", modifiers=(("Speed", "-2"),)
        )
        output = self.ui.render_active_modifiers(game)
        self.assertIn("Sword: Attack: +5", output)
        self.assertIn("Terrain: ShallowWater", output)
        self.assertIn("Speed: -2", output)
        self.assertNotIn("Mana", output)

    def test_complete_ui_read_only(self):
        for kind in ("Warrior", "Mage"):
            with self.subTest(kind=kind):
                self.make_world(kind)
                manager = CommandManager()
                before = self.game.create_memento(manager)
                sections = [
                    self.ui.render_header(),
                    self.ui.render_player_hud(self.game),
                    self.ui.render_active_modifiers(self.game),
                    self.ui.render_status_effects(self.game),
                    DungeonMapRenderer().render_viewport(self.game),
                    self.ui.render_available_movement_positions(self.game),
                    self.ui.render_entities(self.game),
                    self.ui.render_dungeon_information(self.game),
                    self.ui.render_current_tile_items(self.game),
                    self.ui.render_equipment(self.game),
                    self.ui.render_backpack(self.game),
                    self.ui.render_action_log(self.game),
                    self.ui.render_context_hints(self.game),
                    self.ui.render_command_guide(self.game),
                ]
                expected = (
                    "\n"
                    + ("\n" + "-" * 120 + "\n").join(filter(None, sections))
                    + "\n"
                    + "=" * 120
                )
                self.assertEqual(self.ui.render_ui(self.game), expected)
                self.assertEqual(self.ui.render_ui(self.game), expected)
                self.assertEqual(self.game.create_memento(manager), before)


if __name__ == "__main__":
    unittest.main()
