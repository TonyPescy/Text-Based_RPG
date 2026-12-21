"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 21, 2026
Filename: test_multiplayer_floor_progression.py
Purpose: Utilizes unittest to test shared floor transitions, cooperative descent, and player preservation.
"""

# Imports
import io
import json
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from commands import CommandManager
from dungeons import DungeonFloor, DungeonGenerator, DungeonPopulationManager
from game import GameState, GameStateManager
from multiplayer import MultiplayerGame, Session
from ui import MultiplayerUI


def create_floor(floor_number, width, height):
    floor = DungeonFloor(floor_number, width, height)
    grid = floor.get_grid()
    for x in range(width):
        for y in range(height):
            if x in (0, width - 1) or y in (0, height - 1):
                grid.set_tile(x, y, "Wall")
    floor.set_entrance(1, 1)
    floor.set_exit(width - 2, height - 2)
    return floor


def create_small_floor(floor_number, width, height):
    floor = DungeonFloor(floor_number, width, height)
    grid = floor.get_grid()
    for x in range(width):
        for y in range(height):
            if (x, y) not in ((1, 1), (1, 2)):
                grid.set_tile(x, y, "Wall")
    floor.set_entrance(1, 1)
    floor.set_exit(1, 2)
    return floor


def populate_empty_floor(manager, state):
    pass


def populate_next_floor(manager, state):
    # Use the normal engine to apply floor-specific scaling.
    state.spawn_entity(7, 7, "goblin")
    state.spawn_loot(8, 7, "IronSword", "Rare")


def move_party_to_exit(state):
    x, y = state.get_current_floor_info().exit
    for index, player_id in enumerate(state.get_living_player_ids()):
        state.move_entity(player_id, x - index, y)


def populate_network_floor(manager, state):
    if state.get_current_floor_info().floor_number == 1:
        move_party_to_exit(state)
    else:
        populate_next_floor(manager, state)


def request(command="descend", turn=1, **kwargs):
    return {"type": "game_command", "command": command, "turn_number": turn, **kwargs}


def find_entity(snapshot, player_id):
    return next(entity for entity in snapshot["entities"] if entity["id"] == player_id)


class TestMultiplayerFloorProgression(unittest.TestCase):

    def setUp(self):
        self.game = self.make_game()
        self.state = self.game._MultiplayerGame__game_state
        self.cm = self.game._MultiplayerGame__command_manager

    def make_game(self, player_ids=(1, 12)):
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_empty_floor
        ):
            return MultiplayerGame(
                15,
                15,
                [
                    {
                        "player_id": player_id,
                        "player_name": f"Player{player_id}",
                        "player_class": "Mage" if index % 2 else "Warrior",
                    }
                    for index, player_id in enumerate(player_ids)
                ],
            )

    def descend(self, player_id, turn=1):
        self.game.execute_game_command(player_id, request(turn=turn))

    def wait(self, player_id, turn=1):
        self.game.execute_game_command(player_id, request("wait", turn))

    def complete_descent(self, turn=1):
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_next_floor
        ):
            for player_id in self.state.get_living_player_ids():
                self.descend(player_id, turn)

    def assert_rejected(self, message, error, player_id=1):
        before = self.game.get_snapshot()
        with self.assertRaisesRegex(ValueError, error):
            self.game.execute_game_command(player_id, message)
        self.assertEqual(self.game.get_snapshot(), before)

    def test_party_must_gather_at_exit(self):
        self.assertEqual(self.state.get_exit_ready_player_ids(), ())
        self.assert_rejected(request(), "within 3 walkable tiles")
        x, y = self.state.get_current_floor_info().exit
        self.state.move_entity(1, x, y)
        self.assertEqual(self.state.get_exit_ready_player_ids(), (1,))
        self.assert_rejected(request(), "within 3 walkable tiles")
        self.assertEqual(self.game.get_snapshot()["acted_player_ids"], [])

    def test_exit_range_counts_walkable_path_not_manhattan_distance(self):
        x, y = self.state.get_current_floor_info().exit
        self.state.move_entity(1, x, y)
        self.state.move_entity(12, x - 2, y)
        self.state.set_game_grid_tile(x - 1, y, "Wall")
        self.assertEqual(self.state.get_exit_ready_player_ids(), (1,))
        self.assert_rejected(request(), "within 3 walkable tiles")

    def test_first_vote_does_not_advance_floor_or_run_ai(self):
        move_party_to_exit(self.state)
        with patch.object(GameState, "process_ai_for_all_entities") as ai, patch.object(
            GameState, "advance_multiplayer_floor"
        ) as advance:
            self.descend(12)
            ai.assert_not_called()
            advance.assert_not_called()
        snapshot = self.game.get_snapshot()
        self.assertEqual(snapshot["floor_number"], 1)
        self.assertEqual(snapshot["turn_number"], 1)
        self.assertEqual(snapshot["descending_player_ids"], [12])
        self.assertEqual(snapshot["acted_player_ids"], [12])
        self.assertEqual(snapshot["pending_player_ids"], [1])
        self.assertEqual(snapshot["revision"], 2)

    def test_unanimous_descent_advances_once_without_enemy_or_buff_phase(self):
        move_party_to_exit(self.state)
        with patch.object(GameState, "process_ai_for_all_entities") as ai, patch.object(
            GameState, "process_tick_for_all_entities"
        ) as tick, patch.object(
            GameState,
            "advance_multiplayer_floor",
            autospec=True,
            side_effect=GameState.advance_multiplayer_floor,
        ) as advance:
            self.complete_descent()
            ai.assert_not_called()
            tick.assert_not_called()
            advance.assert_called_once_with(self.state)
        snapshot = self.game.get_snapshot()
        self.assertEqual(snapshot["floor_number"], 2)
        self.assertEqual(snapshot["turn_number"], 2)
        self.assertEqual(snapshot["revision"], 3)
        self.assertEqual(snapshot["descending_player_ids"], [])
        self.assertEqual(snapshot["acted_player_ids"], [])
        self.assertEqual(snapshot["pending_player_ids"], [1, 12])
        self.assertTrue(
            any(
                "Party entered dungeon floor 2" in message
                for _, message in snapshot["action_log"]
            )
        )

    def test_four_players_can_descend_without_sharing_exit_tile(self):
        self.game = self.make_game((1, 5, 12, 18))
        self.state = self.game._MultiplayerGame__game_state
        move_party_to_exit(self.state)
        self.assertEqual(self.state.get_exit_ready_player_ids(), (1, 5, 12, 18))
        self.complete_descent()
        positions = [
            self.state.get_player_info(pid).position
            for pid in self.state.get_player_ids()
        ]
        self.assertEqual(len(set(positions)), 4)
        self.assertEqual(self.game.get_snapshot()["floor_number"], 2)
        self.assertEqual(self.game.get_snapshot()["pending_player_ids"], [1, 5, 12, 18])

    def test_successive_floors_increment_floor_and_turn_without_reset(self):
        for turn in range(1, 5):
            move_party_to_exit(self.state)
            self.complete_descent(turn)
            snapshot = self.game.get_snapshot()
            self.assertEqual(snapshot["floor_number"], turn + 1)
            self.assertEqual(snapshot["turn_number"], turn + 1)
            self.assertEqual(snapshot["revision"], 1 + turn * 2)

    def test_floor_transition_preserves_player_objects_items_health_mana_and_buffs(
        self,
    ):
        move_party_to_exit(self.state)
        warrior = self.state.get_entity_from_list(1)
        mage = self.state.get_entity_from_list(12)
        weapon = self.state.create_item("IronSword", "Rare")
        potion = self.state.create_item("ManaPotion", "Epic")
        self.state.equip_item(1, weapon, "Weapon")
        self.state.add_item_to_backpack(12, potion)
        mage.add_temp_buff(
            {
                "Name": "Test buff",
                "Effects": {"Flat_modifiers": {"Attack": 2}, "Percent_modifiers": {}},
                "Turns": 3,
            }
        )
        self.state.update_entity(1)
        self.state.update_entity(12)
        self.state.update_single_entity_stat(1, "Health", 31)
        self.state.update_single_entity_stat(12, "Health", 20)
        self.state.update_single_entity_stat(12, "Mana", 17)
        before = {pid: self.state.get_player_info(pid) for pid in (1, 12)}
        self.complete_descent()

        self.assertIs(self.state.get_entity_from_list(1), warrior)
        self.assertIs(self.state.get_entity_from_list(12), mage)
        self.assertIs(warrior.get_equipped_item("Weapon"), weapon)
        self.assertIs(mage.get_item_from_backpack(potion.item_id), potion)
        for pid in (1, 12):
            after = self.state.get_player_info(pid)
            for field in (
                "health",
                "max_health",
                "inventory",
                "backpack",
                "temp_buffs",
                "active_modifiers",
            ):
                self.assertEqual(getattr(after, field), getattr(before[pid], field))
        self.assertEqual(self.state.get_player_info(12).mana, 17)

    def test_floor_transition_recalculates_terrain_modifiers(self):
        move_party_to_exit(self.state)
        x, y = self.state.get_player_info(1).position
        self.state.set_game_grid_tile(x, y, "Forest")
        self.state.update_entity(1)
        before = self.state.get_player_info(1)
        self.assertEqual(before.defence, 15)
        self.complete_descent()
        after = self.state.get_player_info(1)
        self.assertEqual(after.defence, 10)
        self.assertEqual(after.speed, 5)
        self.assertEqual(after.health, before.health)

    def test_new_floor_discards_old_enemies_loot_and_action_points(self):
        enemy_id = self.state.spawn_entity(5, 5, "goblin")
        self.state.spawn_loot(4, 4, "IronSword", "Common")
        old_item_id = self.state.get_game_tile_info(4, 4).item_list[0].item_id
        self.state.process_ai_for_all_entities()
        old_points = dict(self.state.create_memento(self.cm, False).enemy_action_points)
        self.assertIn(enemy_id, old_points)
        self.state.record_enemy_defeat(enemy_id)
        defeats = self.state.get_enemies_defeated()
        move_party_to_exit(self.state)
        self.complete_descent()
        self.assertIsNone(self.state.get_entity_from_list(enemy_id))
        self.assertEqual(
            self.state.create_memento(self.cm, False).enemy_action_points, ()
        )
        self.assertEqual(self.state.get_enemies_defeated(), defeats)
        snapshot = self.game.get_snapshot()
        new_enemy = next(
            entity for entity in snapshot["entities"] if entity["type"] == "goblin"
        )
        self.assertGreater(new_enemy["id"], enemy_id)
        self.assertIn("Dungeon Scaling", new_enemy["buffs"])
        self.assertGreater(new_enemy["max_health"], 45)
        new_item_id = snapshot["loot"][0]["items"][0]["item_id"]
        self.assertGreater(new_item_id, old_item_id)
        self.assertEqual(len(snapshot["loot"]), 1)

    def test_population_uses_new_floor_for_enemy_and_rarity_weights(self):
        move_party_to_exit(self.state)
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "roll_enemy", return_value="Goblin"
        ) as enemies, patch.object(
            DungeonPopulationManager, "roll_rarity", return_value="Rare"
        ) as rarity:
            self.descend(1)
            self.descend(12)
        self.assertGreater(enemies.call_count, 0)
        self.assertGreater(rarity.call_count, 0)
        self.assertTrue(all(call.args == (2,) for call in enemies.call_args_list))
        self.assertTrue(all(call.args == (2,) for call in rarity.call_args_list))
        snapshot = self.game.get_snapshot()
        self.assertTrue(
            all(
                item["rarity"] == "Rare"
                for tile in snapshot["loot"]
                for item in tile["items"]
            )
        )

    def test_new_floor_spawn_positions_and_occupancy(self):
        move_party_to_exit(self.state)
        self.complete_descent()
        floor = self.state.get_current_floor_info()
        positions = []
        for player_id in (1, 12):
            position = self.state.get_player_info(player_id).position
            self.assertNotEqual(position, floor.exit)
            self.assertTrue(self.state.is_tile_passable(*position))
            self.assertEqual(self.state.get_entity_id_from_tile(*position), player_id)
            self.assertTrue(self.state.is_within_range(*floor.entrance, *position, 1))
            positions.append(position)
        self.assertEqual(len(set(positions)), 2)
        self.assertEqual((floor.width, floor.height), (15, 15))

    def test_generation_retries_if_floor_has_too_few_spawn_tiles(self):
        move_party_to_exit(self.state)
        self.descend(1)
        with patch.object(
            DungeonGenerator,
            "generate",
            side_effect=[
                create_small_floor(2, 15, 15),
                create_floor(2, 15, 15),
            ],
        ) as generate, patch.object(
            DungeonPopulationManager, "populate_floor", populate_next_floor
        ):
            self.descend(12)
        self.assertEqual(generate.call_count, 2)
        self.assertEqual(self.game.get_snapshot()["floor_number"], 2)

    def test_engine_generation_failure_preserves_entire_old_state(self):
        move_party_to_exit(self.state)
        before = self.state.create_memento(self.cm)
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_small_floor
        ) as generate:
            with self.assertRaisesRegex(ValueError, "Not enough room"):
                self.state.advance_multiplayer_floor()
        self.assertEqual(generate.call_count, self.state.MAX_SPAWN_ATTEMPTS)
        self.assertEqual(self.state.create_memento(self.cm), before)

    def test_failed_unanimous_descent_finishes_round_and_allows_retry(self):
        move_party_to_exit(self.state)
        with patch.object(DungeonGenerator, "generate", side_effect=create_small_floor):
            self.descend(1)
            self.descend(12)
        snapshot = self.game.get_snapshot()
        self.assertEqual(snapshot["floor_number"], 1)
        self.assertEqual(snapshot["turn_number"], 2)
        self.assertFalse(snapshot["descending_player_ids"])
        self.assertTrue(
            any("Descent failed" in message for _, message in snapshot["action_log"])
        )
        self.complete_descent(2)
        self.assertEqual(self.game.get_snapshot()["floor_number"], 2)

    def test_duplicate_stale_and_spoofed_votes_are_rejected(self):
        move_party_to_exit(self.state)
        self.assert_rejected(request(player_id=12), "Invalid descend command")
        self.assert_rejected(request(turn=True), "Turn has changed")
        self.descend(1)
        self.assert_rejected(request(), "already acted")
        self.assert_rejected(request("wait"), "already acted")
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_empty_floor
        ):
            self.descend(12)
        self.assert_rejected(request(), "Turn has changed")

    def test_cannot_vote_after_teammate_used_other_action(self):
        move_party_to_exit(self.state)
        self.wait(12)
        self.assert_rejected(request(), "already acted")
        self.wait(1)
        self.complete_descent(2)
        self.assertEqual(self.game.get_snapshot()["floor_number"], 2)

    def test_nonunanimous_vote_cancels_descent_and_runs_normal_enemy_phase(self):
        move_party_to_exit(self.state)
        self.descend(1)
        with patch.object(GameState, "process_ai_for_all_entities") as ai, patch.object(
            GameState, "process_tick_for_all_entities", return_value=[]
        ) as tick:
            self.wait(12)
            ai.assert_called_once_with()
            tick.assert_called_once_with()
        snapshot = self.game.get_snapshot()
        self.assertEqual(snapshot["floor_number"], 1)
        self.assertEqual(snapshot["turn_number"], 2)
        self.assertEqual(snapshot["descending_player_ids"], [])
        self.assertTrue(
            any("Descent cancelled" in message for _, message in snapshot["action_log"])
        )

    def test_disconnect_unblocks_remaining_votes_and_reserves_id(self):
        move_party_to_exit(self.state)
        self.descend(1)
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_next_floor
        ):
            self.assertTrue(self.game.remove_player(12))
        snapshot = self.game.get_snapshot()
        self.assertEqual(snapshot["floor_number"], 2)
        self.assertEqual(snapshot["player_ids"], [1, 12])
        self.assertEqual(snapshot["living_player_ids"], [1])
        self.assertFalse(snapshot["players"][1]["connected"])
        self.assertIsNone(self.state.get_player_info(12))
        self.assertTrue(
            all(
                entity["id"] > 12
                for entity in snapshot["entities"]
                if entity["id"] != 1
            )
        )

    def test_defeated_party_member_remains_spectator_without_blocking_descent(self):
        move_party_to_exit(self.state)
        self.state.update_single_entity_stat(12, "Health", 0)
        self.assert_rejected(request(), "not alive", player_id=12)
        self.complete_descent()
        snapshot = self.game.get_snapshot()
        self.assertEqual(snapshot["floor_number"], 2)
        self.assertEqual(snapshot["player_ids"], [1, 12])
        self.assertEqual(snapshot["living_player_ids"], [1])
        self.assertTrue(snapshot["players"][1]["connected"])
        self.assertIsNone(self.state.get_player_info(12))
        self.assertFalse(snapshot["game_over"])

        session = Mock()
        session.get_client_id.return_value = 12
        session.get_display_name.return_value = "Player12 (12)"
        session.get_game_snapshot.return_value = snapshot
        session.get_messages.return_value = ()
        screen = MultiplayerUI().render_dungeon(session)
        self.assertIn("Spectating the remaining party", screen)
        self.assertIn("Defeated - Spectating", screen)

    def test_party_wipe_cannot_descend(self):
        move_party_to_exit(self.state)
        for pid in (1, 12):
            self.state.update_single_entity_stat(pid, "Health", 0)
        self.assert_rejected(request(), "not alive")
        with self.assertRaisesRegex(ValueError, "No living players"):
            self.state.advance_multiplayer_floor()
        self.assertEqual(self.game.get_snapshot()["floor_number"], 1)

    def test_single_player_floor_guard_unchanged(self):
        state = GameState()
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_empty_floor
        ):
            state.create_new_game(15, 15)
            with self.assertRaisesRegex(ValueError, "multiplayer dungeon"):
                state.advance_multiplayer_floor()
            state.move_entity(1, *state.get_current_floor_info().exit)
            state.advance_floor()
        self.assertEqual(state.get_current_floor_info().floor_number, 2)

    def test_multiplayer_floor_memento_roundtrip(self):
        move_party_to_exit(self.state)
        self.state.update_single_entity_stat(12, "Health", 0)
        self.complete_descent()
        memento = self.state.create_memento(self.cm)
        restored = GameState()
        restored.restore(memento, CommandManager(), GameStateManager())
        self.assertEqual(restored.create_memento(CommandManager()), memento)
        snapshot = self.game.get_snapshot()
        self.assertEqual(json.loads(json.dumps(snapshot)), snapshot)

    def test_ui_exit_status_and_vote_progress(self):
        move_party_to_exit(self.state)
        session = Mock()
        session.get_client_id.return_value = 1
        session.get_display_name.return_value = "Player1 (1)"
        session.get_game_snapshot.side_effect = self.game.get_snapshot
        session.get_messages.return_value = ()
        ui = MultiplayerUI()
        screen = ui.render_dungeon(session)
        self.assertIn("Nearby: 2/2", screen)
        self.assertIn("All players: descend", screen)
        self.descend(1)
        screen = ui.render_dungeon(session)
        self.assertIn("Ready to descend: 1/2", screen)
        self.assertIn("Waiting for party members", screen)


class TestMultiplayerFloorIntegration(unittest.TestCase):

    def setUp(self):
        self.host = Session()
        self.guest = Session()
        self.addCleanup(self.host.leave)
        self.addCleanup(self.guest.leave)
        self.host.host_game("Tony", port=0, host="127.0.0.1")
        self.guest.join_game("127.0.0.1", self.host.get_address()[1], "Alex")
        self.host.select_class("Warrior")
        self.host.set_ready(True)
        self.guest.select_class("Mage")
        self.guest.set_ready(True)
        self.wait_for(self.host, lambda: self.host.get_lobby_info()["can_start_game"])
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_network_floor
        ):
            self.host.start_game(15, 15)
            self.wait_for(self.host, lambda: self.host.get_game_snapshot() is not None)
            self.wait_for(
                self.guest, lambda: self.guest.get_game_snapshot() is not None
            )

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for floor update!")

    def wait_for_revision(self, revision):
        for session in (self.host, self.guest):
            self.wait_for(
                session, lambda: session.get_game_snapshot()["revision"] >= revision
            )
        self.assertEqual(self.host.get_game_snapshot(), self.guest.get_game_snapshot())

    def test_two_clients_receive_identical_new_floor_and_roster(self):
        self.host.descend_floor()
        self.wait_for_revision(2)
        self.assertEqual(self.guest.get_game_snapshot()["floor_number"], 1)
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_next_floor
        ):
            self.guest.descend_floor()
            self.wait_for_revision(3)
        snapshot = self.host.get_game_snapshot()
        self.assertEqual(snapshot["floor_number"], 2)
        self.assertEqual(snapshot["pending_player_ids"], [1, 2])
        self.assertEqual(snapshot["turn_number"], 2)
        self.assertTrue(self.host.is_connected())
        self.assertTrue(self.guest.is_connected())

    def test_simultaneous_descents_generate_only_one_floor(self):
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ) as generate, patch.object(
            DungeonPopulationManager, "populate_floor", populate_next_floor
        ):
            threads = [
                threading.Thread(target=session.descend_floor)
                for session in (self.host, self.guest)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=2)
                self.assertFalse(thread.is_alive())
            self.wait_for_revision(3)
            generate.assert_called_once_with(2, 15, 15)
        self.assertEqual(self.host.get_game_snapshot()["floor_number"], 2)

    def test_stale_floor_requests_do_not_disconnect_players(self):
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_next_floor
        ):
            self.host.descend_floor()
            self.guest.descend_floor()
            self.wait_for_revision(3)
        self.host._Session__client.descend_floor(turn_number=1)
        self.wait_for(
            self.host,
            lambda: any(
                "Turn has changed" in message for message in self.host.get_messages()
            ),
        )
        self.assertEqual(self.host.get_game_snapshot()["revision"], 3)
        self.assertTrue(self.host.is_connected())
        self.host.wait_turn()
        self.wait_for_revision(4)

    def test_ui_descend_and_next_floor_alias_forward_to_session(self):
        ui = MultiplayerUI()
        session = Mock()
        session.is_connected.return_value = True
        session.get_game_snapshot.return_value = None
        with patch.object(ui, "_MultiplayerUI__session", session), patch(
            "builtins.input",
            side_effect=["descend", "next floor", "descend 2", "leave"],
        ), redirect_stdout(io.StringIO()) as output:
            ui._MultiplayerUI__run_dungeon()
        self.assertEqual(session.descend_floor.call_count, 2)
        self.assertIn("Invalid dungeon command", output.getvalue())


if __name__ == "__main__":
    unittest.main()
