"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: test_multiplayer_game_state.py
Purpose: Utilizes unittest to test shared dungeon initialization and multiplayer player management.
"""

import json
import unittest
from collections import deque
from dataclasses import replace
from unittest.mock import patch

from commands.command_manager import CommandManager
from dungeons import DungeonFloor, DungeonGenerator
from game.game_state import GameState
from game.game_state_manager import GameStateManager


class TestMultiplayerGameState(unittest.TestCase):

    def setUp(self):
        self.gs = GameState()
        self.cm = CommandManager()
        self.gsm = GameStateManager()

    def create_party(self, players=None):
        if players is None:
            players = {2: "warrior", 5: "mage", 9: "warrior"}
        self.gs.create_multiplayer_game(15, 15, players)

    def test_creates_shared_dungeon(self):
        self.create_party()
        self.assertTrue(self.gs.is_multiplayer())
        self.assertTrue(self.gs.is_map_created())
        self.assertEqual(self.gs.get_current_floor_info().floor_number, 1)
        self.assertEqual(self.gs.get_grid_dimensions(), (15, 15))
        self.assertEqual(self.gs.get_game_state_info()[0], 1)
        self.assertFalse(self.gs.is_game_over())

    def test_player_ids_match_client_ids_with_gaps(self):
        self.create_party({12: "Mage", 3: "Warrior", 7: "mage"})
        self.assertEqual(self.gs.get_player_ids(), (3, 7, 12))
        self.assertEqual(
            [(info.id, info.e_type.lower()) for info in self.gs.get_all_players_info()],
            [(3, "warrior"), (7, "mage"), (12, "mage")],
        )
        self.assertIsNone(self.gs.get_player_info(1))
        self.assertEqual(self.gs.get_player_info().id, 3)

    def test_spawn_positions_unique_reachable_and_not_exit(self):
        self.create_party({1: "Mage", 4: "Warrior", 12: "Mage", 13: "Warrior"})
        floor = self.gs.get_current_floor()
        info = floor.get_info()
        positions = set()
        grid = floor.get_grid()
        # Connectivity of the tiles ignores temporary entity occupancy.
        reachable = {info.entrance}
        queue = deque([info.entrance])
        while queue:
            x, y = queue.popleft()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (
                    0 <= nx < info.width
                    and 0 <= ny < info.height
                    and (nx, ny) not in reachable
                    and grid.is_passable(nx, ny)
                ):
                    reachable.add((nx, ny))
                    queue.append((nx, ny))

        players = self.gs.get_all_players_info()
        self.assertEqual(players[0].position, info.entrance)
        for player in players:
            x, y = player.position
            self.assertNotIn(player.position, positions)
            self.assertNotEqual(player.position, info.exit)
            self.assertTrue(grid.is_passable(x, y))
            self.assertIn(player.position, reachable)
            self.assertEqual(self.gs.get_entity_id_from_tile(x, y), player.id)
            positions.add(player.position)

    def test_enemy_ids_do_not_conflict_with_reserved_player_ids(self):
        floor = DungeonFloor(1, 15, 15)
        floor.set_entrance(1, 1)
        floor.set_exit(13, 13)
        with patch.object(DungeonGenerator, "generate", return_value=floor):
            self.create_party({5: "Warrior", 99: "Mage"})
        ids = [info.id for info in self.gs.get_all_entities_info()]
        self.assertEqual(len(set(ids)), len(ids))
        enemies = [
            info for info in self.gs.get_all_entities_info() if info.id not in (5, 99)
        ]
        self.assertTrue(enemies)
        self.assertTrue(all(info.id > 99 for info in enemies))
        self.assertIsNone(self.gs.get_player_info(enemies[0].id))
        self.assertGreater(self.gs.create_memento(self.cm).entity_ids_issued, max(ids))

    def test_population_does_not_spawn_on_players(self):
        self.create_party()
        for player in self.gs.get_all_players_info():
            tile = self.gs.get_game_tile_info(*player.position)
            self.assertEqual(tuple(tile.occupants), (player.id,))
            self.assertEqual(len(tile.item_list), 0)

    def test_cannot_spawn_extra_player_after_generation(self):
        self.create_party()
        before = self.gs.create_memento(self.cm)
        with self.assertRaisesRegex(ValueError, "Players are assigned"):
            self.gs.spawn_entity(*self.gs.get_current_floor_info().exit, "mage")
        self.assertEqual(self.gs.create_memento(self.cm), before)

    def test_invalid_rosters_do_not_replace_existing_game(self):
        self.gs.create_new_game(15, 15)
        before = self.gs.create_memento(self.cm)
        invalid = (
            {},
            {1: "mage"},
            {i: "mage" for i in range(1, 6)},
            {0: "mage", 2: "mage"},
            {True: "mage", 3: "warrior"},
            {"1": "mage", 2: "mage"},
            {1: "goblin", 2: "mage"},
            {1: "mage", 2: None},
            [(1, "mage"), (2, "mage")],
        )
        for roster in invalid:
            with self.subTest(roster=roster), self.assertRaises(ValueError):
                self.gs.create_multiplayer_game(15, 15, roster)
            self.assertEqual(self.gs.create_memento(self.cm), before)

    def test_invalid_dimensions_do_not_replace_existing_game(self):
        self.gs.create_new_game(15, 15)
        before = self.gs.create_memento(self.cm)
        with self.assertRaises(ValueError):
            self.gs.create_multiplayer_game(4, 15, {1: "mage", 2: "warrior"})
        self.assertEqual(self.gs.create_memento(self.cm), before)

    def small_floor(self):
        floor = DungeonFloor(1, 5, 5)
        grid = floor.get_grid()
        for x in range(5):
            for y in range(5):
                if (x, y) not in ((1, 1), (1, 2)):
                    grid.set_tile(x, y, "Wall")
        floor.set_entrance(1, 1)
        floor.set_exit(1, 2)
        return floor

    def test_retries_when_generated_floor_is_too_small(self):
        valid_floor = DungeonFloor(1, 5, 5)
        valid_floor.set_entrance(0, 0)
        valid_floor.set_exit(4, 4)
        with patch.object(
            DungeonGenerator, "generate", side_effect=[self.small_floor(), valid_floor]
        ) as generate:
            self.gs.create_multiplayer_game(5, 5, {1: "mage", 2: "warrior"})
        self.assertEqual(generate.call_count, 2)
        self.assertIs(self.gs.get_current_floor(), valid_floor)

    def test_exhausted_spawn_attempts_preserve_existing_game(self):
        self.gs.create_new_game(15, 15)
        before = self.gs.create_memento(self.cm)
        with patch.object(
            DungeonGenerator, "generate", return_value=self.small_floor()
        ):
            with self.assertRaisesRegex(ValueError, "Not enough room"):
                self.gs.create_multiplayer_game(5, 5, {1: "mage", 2: "warrior"})
        self.assertEqual(self.gs.create_memento(self.cm), before)

    def test_party_game_over_requires_all_players_to_die(self):
        self.create_party({2: "mage", 4: "warrior"})
        self.gs.update_single_entity_stat(2, "Health", 0)
        self.assertEqual(self.gs.get_living_player_ids(), (4,))
        self.assertFalse(self.gs.is_game_over())
        self.gs.get_entity_from_list(4).handle_death()
        self.assertTrue(self.gs.is_game_over())

    def test_defeated_player_is_not_removed_or_counted_as_enemy(self):
        self.create_party()
        player = self.gs.get_entity_from_list(5)
        player.handle_death()
        self.gs.record_enemy_defeat(5)
        self.gs.remove_defeated_entity(5)
        self.assertIs(self.gs.get_entity_from_list(5), player)
        self.assertEqual(self.gs.get_enemies_defeated(), 0)
        self.assertNotIn(5, self.gs.get_living_player_ids())
        self.assertNotIn(5, self.gs.process_tick_for_all_entities())

    def test_removed_player_is_not_considered_alive(self):
        self.create_party({2: "warrior", 8: "mage"})
        self.gs.remove_entity_from_game(2)
        self.assertEqual(self.gs.get_player_ids(), (2, 8))
        self.assertEqual(self.gs.get_living_player_ids(), (8,))
        self.assertFalse(self.gs.is_game_over())
        self.gs.remove_entity_from_game(8)
        self.assertTrue(self.gs.is_game_over())

    def test_nearest_player_targets_surviving_party_member(self):
        # Use an open floor so the surviving player is reachable.
        floor = DungeonFloor(1, 15, 15)
        floor.set_entrance(1, 1)
        floor.set_exit(13, 13)
        with patch.object(DungeonGenerator, "generate", return_value=floor):
            self.create_party({2: "Mage", 5: "Warrior"})
        self.gs.update_single_entity_stat(2, "health", 0)
        enemy = next(info for info in self.gs.get_all_entities_info() if info.id > 5)
        self.assertEqual(self.gs.get_nearest_player(enemy).id, 5)

    def test_single_player_new_game_resets_party(self):
        self.create_party()
        self.gs.create_new_game(15, 15, "mage")
        self.assertFalse(self.gs.is_multiplayer())
        self.assertEqual(self.gs.get_player_ids(), (1,))
        self.assertEqual(self.gs.get_player_info().id, 1)
        self.assertEqual(self.gs.get_player_info().e_type.lower(), "mage")
        self.assertEqual(
            self.gs.get_player_info().position,
            self.gs.get_current_floor_info().entrance,
        )
        self.gs.process_turn()

    def test_reset_map_clears_active_roster(self):
        self.create_party()
        self.gs.reset_map()
        self.assertFalse(self.gs.is_multiplayer())
        self.assertEqual(self.gs.get_player_ids(), ())

    def test_multiplayer_turn_and_floor_processing_are_guarded(self):
        self.create_party()
        before = self.gs.create_memento(self.cm)
        for operation in (
            self.gs.process_turn,
            self.gs.process_ai_for_all_entities,
            self.gs.advance_floor,
        ):
            with self.assertRaisesRegex(ValueError, "Multiplayer"):
                operation()
            self.assertEqual(self.gs.create_memento(self.cm), before)

    def test_memento_restore_retains_player_ids(self):
        self.create_party()
        snapshot = self.gs.create_memento(self.cm)
        restored = GameState()
        restored.restore(snapshot, self.cm, self.gsm)
        self.assertEqual(restored.get_player_ids(), self.gs.get_player_ids())
        self.assertEqual(
            restored.get_all_players_info(), self.gs.get_all_players_info()
        )
        self.assertTrue(restored.is_multiplayer())

    def test_json_round_trip_retains_roster_and_dead_player(self):
        self.create_party()
        self.gs.get_entity_from_list(5).handle_death()
        data = json.loads(
            json.dumps(self.gsm.memento_to_data(self.gs.create_memento(self.cm)))
        )
        self.gsm.validate_save_data(data)
        restored = GameState()
        restored.restore(self.gsm.data_to_memento(data), self.cm, self.gsm)
        self.assertEqual(restored.get_player_ids(), (2, 5, 9))
        self.assertEqual(restored.get_living_player_ids(), (2, 9))
        self.assertTrue(restored.is_multiplayer())

    def test_older_save_without_roster_restores_single_player(self):
        self.gs.create_new_game(15, 15)
        data = self.gsm.memento_to_data(self.gs.create_memento(self.cm))
        del data["game_state"]["player_ids"]
        self.gsm.validate_save_data(data)
        self.gs.restore(self.gsm.data_to_memento(data), self.cm, self.gsm)
        self.assertEqual(self.gs.get_player_ids(), (1,))
        self.assertFalse(self.gs.is_multiplayer())

    def test_invalid_memento_player_ids_rejected(self):
        self.create_party()
        snapshot = self.gs.create_memento(self.cm)
        with self.assertRaises(ValueError):
            self.gs.restore(replace(snapshot, player_ids=(2, 2)), self.cm, self.gsm)
        self.assertEqual(self.gs.create_memento(self.cm), snapshot)

    def test_invalid_json_roster_rejected(self):
        self.create_party()
        data = self.gsm.memento_to_data(self.gs.create_memento(self.cm))
        for ids in ([2, 2], [2, True], [2, 0], [], [2], "bad"):
            data["game_state"]["player_ids"] = ids
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.gsm.validate_save_data(data)


if __name__ == "__main__":
    unittest.main()
