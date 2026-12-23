"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 8, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_roguelite_integration.py
Purpose: Utilizes unittest to test all of the classes and methods in a gameplay-like session.
"""

# Imports
import unittest
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
from commands.command_line_interface import CLI
from dungeons import DungeonPopulationManager


class TestRogueliteIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def command(self, cli, text):
        with redirect_stdout(io.StringIO()) as output:
            cli.process_command(text)
        result = output.getvalue()
        self.assertNotIn("error:", result, (text, result))
        return result

    def world(self, player="Warrior", clear=True):
        cli = CLI()
        self.command(cli, f"new game 9 9 {player}")
        if clear:
            for entity in cli.game_state.get_all_entities_info():
                if entity.id != 1:
                    cli.game_state.remove_entity_from_game(entity.id)
        return cli

    def snapshot(self, cli, history=False):
        data = cli.game_state_manager.memento_to_data(
            cli.game_state.create_memento(
                cli.command_manager, include_command_history=history
            )
        )
        data["game_state"].pop("is_saved", None)
        return json.loads(json.dumps(data))

    def adjacent_enemy(self, cli, kind="Goblin"):
        gs = cli.game_state
        x, y = gs.get_player_info().position
        pos = next(
            p
            for p in gs.get_available_movement_positions(1)
            if abs(p[0] - x) + abs(p[1] - y) == 1
        )
        return gs.spawn_entity(*pos, kind)

    def add_loot(self, cli, name, rarity="Common"):
        gs = cli.game_state
        item = gs.create_item(name, rarity)
        gs.add_item_to_tile(*gs.get_player_info().position, item)
        return item.get_info().item_id

    def assert_roundtrip(self, cli, before, after):
        self.command(cli, "undo")
        self.assertEqual(self.snapshot(cli), before)
        with patch.object(
            cli.game_state,
            "process_turn",
            side_effect=AssertionError("Redo reran turn"),
        ):
            self.command(cli, "redo")
        self.assertEqual(self.snapshot(cli), after)

    def test_combat_death_and_random_loot_replay(self):
        for player, action in [("Warrior", "attack"), ("Mage", "cast")]:
            with self.subTest(player=player):
                cli = self.world(player)
                gs = cli.game_state
                enemy = self.adjacent_enemy(cli)
                pos = gs.get_entity_info_from_list(enemy).position
                gs.update_single_entity_stat(enemy, "health", 1)
                self.command(
                    cli,
                    f"{action} 1 {enemy}" + (" fireball" if action == "cast" else ""),
                )
                self.assertFalse(gs.get_entity_from_list(enemy).is_alive())
                self.command(cli, "tick")
                before = self.snapshot(cli)
                with patch.object(
                    DungeonPopulationManager,
                    "roll_enemy_loot",
                    return_value=("ironsword", "Rare"),
                ) as roll:
                    self.command(cli, "tick")
                    roll.assert_called_once()
                self.assertIsNone(gs.get_entity_from_list(enemy))
                self.assertFalse(gs.get_game_tile_info(*pos).occupants)
                self.assertTrue(
                    any(
                        i.rarity == "Rare"
                        for i in gs.get_game_tile_info(*pos).item_list
                    )
                )
                after = self.snapshot(cli)
                # Item counters deliberately remain monotonic across undo.
                before["game_state"]["item_ids_issued"] = after["game_state"][
                    "item_ids_issued"
                ]
                with patch.object(
                    DungeonPopulationManager,
                    "roll_enemy_loot",
                    side_effect=AssertionError("Loot rerolled"),
                ):
                    self.assert_roundtrip(cli, before, after)

    def test_enemy_ai_fatal_turn_and_recovery(self):
        cli = self.world()
        gs = cli.game_state
        enemy = self.adjacent_enemy(cli)
        gs.set_game_grid_tile(*gs.get_player_info().position, "Floor")
        gs.set_game_grid_tile(*gs.get_entity_info_from_list(enemy).position, "Floor")
        self.command(cli, "tick")  # Enemy detects player.
        gs.update_single_entity_stat(1, "health", 1)
        before = self.snapshot(cli)
        self.command(cli, "tick")
        self.assertTrue(gs.is_game_over())
        self.assertIsNotNone(gs.get_entity_from_list(1))
        after = self.snapshot(cli)
        self.assert_roundtrip(cli, before, after)
        with redirect_stdout(io.StringIO()) as output:
            cli.process_command("tick")
        self.assertEqual(output.getvalue(), "error: Game is over!\n")
        self.assertEqual(self.snapshot(cli), after)
        self.command(cli, "undo")
        self.assertFalse(gs.is_game_over())

    def test_retreat_reengagement_and_persistence(self):
        from entities.entity import Entity
        from game.game_state import GameState
        from commands.command_manager import CommandManager
        from game.game_state_manager import GameStateManager

        for kind in ("Goblin", "Skeleton"):
            with self.subTest(kind=kind):
                gs = GameState()
                gs.create_grid(15, 15)
                gs.spawn_entity(7, 7, "Warrior")
                gs.spawn_entity(6, 7, kind)
                enemy = gs.get_entity_from_list(2)
                enemy.restore_state_manager(Entity.StateManagerMemento("Attacking"), gs)
                gs.update_single_entity_stat(2, "health", 1)
                self.assertEqual(enemy.update_entity_state(), "Attacking -> Fleeing")
                self.assertEqual(enemy.update_entity_state(), "Fleeing -> Attacking")
                self.assertFalse(enemy.create_state_manager_memento().can_retreat)
                x, y = enemy.get_info().position
                self.assertEqual(abs(x - 6) + abs(y - 7), enemy.get_info().speed)
                cm, sm = CommandManager(), GameStateManager()
                data = sm.memento_to_data(gs.create_memento(cm))
                gs.restore(sm.data_to_memento(json.loads(json.dumps(data))), cm, sm)
                enemy = gs.get_entity_from_list(2)
                self.assertFalse(enemy.create_state_manager_memento().can_retreat)
                for _ in range(10):
                    result = enemy.update_entity_state()
                    self.assertNotEqual(result, "Attacking -> Fleeing")
                    if result == "Attacking -> Attack Made":
                        break
                self.assertEqual(result, "Attacking -> Attack Made")
                self.assertTrue(enemy.create_state_manager_memento().can_retreat)
                self.assertEqual(enemy.update_entity_state(), "Attacking -> Fleeing")

    def test_equipment_consumable_and_floor_transition(self):
        for player in ("Warrior", "Mage"):
            with self.subTest(player=player):
                cli = self.world(player)
                gs = cli.game_state
                sword = self.add_loot(cli, "ironsword", "Rare")
                potion = self.add_loot(cli, "smallhealthpotion")
                for item in (sword, potion):
                    self.command(cli, f"pickup 1 {item}")
                self.command(cli, f"swap 1 weapon {sword}")
                gs.update_single_entity_stat(1, "health", 1)
                before = self.snapshot(cli)
                self.command(cli, f"use 1 {potion}")
                self.assertGreater(gs.get_player_info().health, 1)
                self.assertNotIn(
                    potion, [i.item_id for i in gs.get_player_info().backpack]
                )
                self.assert_roundtrip(cli, before, self.snapshot(cli))
                equipped = gs.get_equipped_item_info(1, "Weapon")
                enemy = self.adjacent_enemy(cli)
                gs.move_entity(1, *gs.get_current_floor_info().exit)
                self.command(cli, "next floor")
                self.assertEqual(gs.get_current_floor_info().floor_number, 2)
                self.assertEqual(
                    gs.get_player_info().position, gs.get_current_floor_info().entrance
                )
                self.assertEqual(gs.get_equipped_item_info(1, "Weapon"), equipped)
                self.assertIsNone(gs.get_entity_from_list(enemy))
                self.assertEqual(cli.command_manager.get_history_info(), (0, 0))

    def test_disk_history_roundtrip_and_branch(self):
        for player in ("Warrior", "Mage"):
            with self.subTest(player=player):
                cli = self.world(player)
                item = self.add_loot(cli, "ironsword", "Legendary")
                self.command(cli, f"pickup 1 {item}")
                self.command(cli, "tick")
                self.command(cli, "undo")
                path = str(Path(self.temp.name) / "history.json")
                cli.game_state_manager.save_game(
                    cli.game_state, path, cli.command_manager
                )
                fresh = CLI()
                fresh.game_state_manager.load_game(
                    fresh.game_state, path, fresh.command_manager
                )
                self.assertEqual(self.snapshot(fresh, True), self.snapshot(cli, True))
                for action in ("redo", "undo", "undo", "redo", "tick"):
                    self.command(cli, action)
                    self.command(fresh, action)
                    self.assertEqual(
                        self.snapshot(fresh, True), self.snapshot(cli, True)
                    )
                self.assertEqual(fresh.command_manager.get_history_info(), (2, 0))

    def test_fresh_process_save_load_with_history(self):
        main = Path(__file__).resolve().parents[1] / "main.py"

        def run(commands):
            result = subprocess.run(
                [sys.executable, str(main)],
                cwd=self.temp.name,
                input="\n".join(commands) + "\n",
                text=True,
                capture_output=True,
                timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("error:", result.stdout)
            self.assertIn("Thank you for playing!", result.stdout)
            return result.stdout

        for player in ("warrior", "mage"):
            with self.subTest(player=player):
                run(
                    [
                        f"new game 9 9 {player}",
                        "tick",
                        "tick",
                        "undo",
                        "save original",
                        "quit",
                    ]
                )
                run(["load original", "redo", "undo", "save restored"])

                def read(name):
                    return json.loads(
                        (
                            Path(self.temp.name) / "save_files" / f"{name}.json"
                        ).read_text()
                    )

                self.assertEqual(read("original"), read("restored"))

    def test_generated_world_consistency(self):
        for player in ("Warrior", "Mage"):
            for size in (5, 9, 20):
                with self.subTest(player=player, size=size):
                    cli = CLI()
                    self.command(cli, f"new game {size} {size} {player}")
                    gs = cli.game_state
                    for _ in range(3):
                        floor = gs.get_current_floor_info()
                        entities = gs.get_all_entities_info()
                        self.assertEqual(
                            len(
                                [
                                    e
                                    for e in entities
                                    if e.e_type.lower() in ("warrior", "mage")
                                ]
                            ),
                            1,
                        )
                        self.assertEqual(
                            len({e.position for e in entities}), len(entities)
                        )
                        for e in entities:
                            self.assertIn(
                                e.id, gs.get_game_tile_info(*e.position).occupants
                            )
                            self.assertTrue(gs.is_tile_passable(*e.position))
                        self.assertEqual(gs.get_player_info().position, floor.entrance)
                        self.assertTrue(gs.is_tile_passable(*floor.exit))
                        gs.move_entity(1, *floor.exit)
                        self.command(cli, "next floor")
                        self.assertEqual(
                            gs.get_current_floor_info().floor_number,
                            floor.floor_number + 1,
                        )


if __name__ == "__main__":
    unittest.main()
