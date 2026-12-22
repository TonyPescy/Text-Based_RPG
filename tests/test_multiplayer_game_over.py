"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 21, 2026
Filename: test_multiplayer_game_over.py
Purpose: Utilizes unittest to test party defeat, run summary, and restarting connected sessions
"""

import io
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from dungeons import DungeonFloor, DungeonGenerator, DungeonPopulationManager
from entities.entity_state import AttackingState
from multiplayer import Client, Lobby, MultiplayerGame, Session
from ui import MultiplayerUI


def create_floor(floor_number, width, height):
    floor = DungeonFloor(floor_number, width, height)
    floor.set_entrance(1, 1)
    floor.set_exit(width - 2, height - 2)
    for x in range(width):
        for y in range(height):
            if x in (0, width - 1) or y in (0, height - 1):
                floor.get_grid().set_tile(x, y, "Wall")
    return floor


def populate_empty_floor(manager, state):
    # Fixed positions for repeatable defeat and restart tests.
    for player_id, position in zip(
        state.get_player_ids(), ((5, 5), (5, 6), (4, 5), (4, 6))
    ):
        state.move_entity(player_id, *position)


def find_entity(snapshot, player_id):
    return next(entity for entity in snapshot["entities"] if entity["id"] == player_id)


def wait_request(turn=1, run_id=1):
    return {
        "type": "game_command",
        "command": "wait",
        "turn_number": turn,
        "run_id": run_id,
    }


class TestLobbyRestart(unittest.TestCase):

    def setUp(self):
        self.lobby = Lobby()
        self.lobby.add_player(1, "Tony")
        self.lobby.add_player(7, "Alex")
        for player_id, player_class in ((1, "Warrior"), (7, "Mage")):
            self.lobby.set_player_class(player_id, player_class)
            self.lobby.set_player_ready(player_id, True)

    def test_reset_preserves_names_ids_classes_and_host(self):
        self.lobby.start_game(1)
        self.lobby.return_to_lobby(1)
        info = self.lobby.get_info()
        self.assertFalse(info["game_started"])
        self.assertFalse(info["can_start_game"])
        self.assertEqual(info["host_id"], 1)
        self.assertEqual(
            info["players"],
            [
                {
                    "player_id": 1,
                    "player_name": "Tony",
                    "player_class": "Warrior",
                    "ready": False,
                },
                {
                    "player_id": 7,
                    "player_name": "Alex",
                    "player_class": "Mage",
                    "ready": False,
                },
            ],
        )

    def test_only_host_can_reset_started_lobby(self):
        self.lobby.start_game(1)
        before = self.lobby.get_info()
        with self.assertRaisesRegex(ValueError, "Only the host"):
            self.lobby.return_to_lobby(7)
        self.assertEqual(self.lobby.get_info(), before)

    def test_reset_before_start_is_rejected(self):
        before = self.lobby.get_info()
        with self.assertRaisesRegex(ValueError, "not started"):
            self.lobby.return_to_lobby(1)
        self.assertEqual(self.lobby.get_info(), before)

    def test_reopened_lobby_allows_new_player_and_class_selection(self):
        self.lobby.start_game(1)
        self.lobby.return_to_lobby(1)
        self.lobby.add_player(9, "Chris")
        self.lobby.set_player_class(7, "Warrior")
        self.lobby.set_player_class(9, "Mage")
        for player_id in (1, 7, 9):
            self.lobby.set_player_ready(player_id, True)
        self.assertTrue(self.lobby.can_start_game())
        self.lobby.start_game(1)
        self.assertTrue(self.lobby.has_game_started())

    def test_reassigned_host_can_reset(self):
        self.lobby.start_game(1)
        self.lobby.remove_player(1)
        self.assertTrue(self.lobby.is_host(7))
        self.lobby.return_to_lobby(7)
        self.assertFalse(self.lobby.has_game_started())
        self.assertFalse(self.lobby.can_start_game())

    def test_empty_lobby_is_reopened_after_abandoned_run(self):
        self.lobby.start_game(1)
        self.lobby.remove_player(1)
        self.lobby.remove_player(7)
        self.assertFalse(self.lobby.has_game_started())
        self.lobby.add_player(9, "Chris")
        self.assertEqual(self.lobby.get_host_id(), 9)


class TestMultiplayerGameOver(unittest.TestCase):

    def make_game(self, run_id=1):
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_empty_floor
        ):
            return MultiplayerGame(
                15,
                15,
                [
                    {"player_id": 1, "player_name": "Tony", "player_class": "Warrior"},
                    {"player_id": 7, "player_name": "Alex", "player_class": "Mage"},
                ],
                run_id,
            )

    def test_one_dead_player_does_not_end_run(self):
        game = self.make_game()
        state = game._MultiplayerGame__game_state
        state.update_single_entity_stat(1, "Health", 0)
        self.assertFalse(game.is_game_over())
        self.assertEqual(game.get_snapshot()["living_player_ids"], [7])
        game.execute_game_command(7, wait_request())
        self.assertEqual(game.get_snapshot()["turn_number"], 2)

    def test_game_over_after_real_enemy_phase(self):
        game = self.make_game()
        state = game._MultiplayerGame__game_state
        for x, y in ((6, 5), (6, 6)):
            enemy_id = state.spawn_entity(x, y, "goblin")
            state.get_entity_from_list(enemy_id).transition_entity_state(
                AttackingState()
            )
        for pid in (1, 7):
            state.update_single_entity_stat(pid, "Health", 1)

        game.execute_game_command(1, wait_request())
        self.assertFalse(game.is_game_over())
        game.execute_game_command(7, wait_request())
        snapshot = game.get_snapshot()
        self.assertTrue(snapshot["game_over"])
        self.assertTrue(game.is_game_over())
        self.assertEqual(snapshot["pending_player_ids"], [])
        self.assertEqual(snapshot["living_player_ids"], [])
        self.assertEqual(snapshot["turn_number"], 2)

        with self.assertRaisesRegex(ValueError, "not alive"):
            game.execute_game_command(1, wait_request(turn=2))
        self.assertEqual(game.get_snapshot(), snapshot)

    def test_run_metrics_are_included_in_snapshot(self):
        game = self.make_game(3)
        state = game._MultiplayerGame__game_state
        enemy_id = state.spawn_entity(6, 5, "goblin")
        state.update_single_entity_stat(enemy_id, "Health", 1)
        state.attack_entity(1, enemy_id)
        snapshot = game.get_snapshot()
        self.assertEqual(snapshot["enemies_defeated"], 1)
        self.assertEqual(snapshot["run_id"], 3)
        self.assertEqual(snapshot["floor_number"], 1)

    def test_old_run_commands_cannot_execute_in_new_run(self):
        game = self.make_game(2)
        before = game.get_snapshot()
        for invalid_id in (1, True, "2", 2.0, None, 3):
            with self.subTest(run_id=invalid_id):
                with self.assertRaisesRegex(ValueError, "Run has changed"):
                    game.execute_game_command(1, wait_request(run_id=invalid_id))
                self.assertEqual(game.get_snapshot(), before)

        missing_id = wait_request()
        del missing_id["run_id"]
        with self.assertRaisesRegex(ValueError, "Run has changed"):
            game.execute_game_command(1, missing_id)
        self.assertEqual(game.get_snapshot(), before)
        game.execute_game_command(1, wait_request(run_id=2))
        self.assertEqual(game.get_snapshot()["acted_player_ids"], [1])

    def test_legacy_command_allowed_only_on_first_run(self):
        game = self.make_game()
        message = wait_request()
        del message["run_id"]
        game.execute_game_command(1, message)
        self.assertEqual(game.get_snapshot()["acted_player_ids"], [1])

    def test_run_id_does_not_bypass_exact_command_field_validation(self):
        game = self.make_game(2)
        before = game.get_snapshot()
        with self.assertRaisesRegex(ValueError, "Invalid wait command"):
            game.execute_game_command(1, dict(wait_request(run_id=2), player_id=7))
        self.assertEqual(game.get_snapshot(), before)

    def test_game_over_summary_shows_metrics_and_host_command(self):
        game = self.make_game()
        state = game._MultiplayerGame__game_state
        state.record_enemy_defeat(20)
        state.advance_turn()
        state.update_single_entity_stat(1, "Health", 0)
        state.update_single_entity_stat(7, "Health", 0)
        session = Mock()
        session.get_game_snapshot.return_value = game.get_snapshot()
        session.get_lobby_info.return_value = {"host_id": 1}
        session.get_client_id.return_value = 1
        session.get_messages.return_value = ("Alex (7): Good run!",)
        screen = MultiplayerUI().render_dungeon(session)
        for entry in (
            "GAME OVER - PARTY DEFEATED",
            "Floor reached: 1",
            "Turns completed: 1",
            "Enemies defeated: 1",
            "Tony (1) | Defeated",
            "Alex (7) | Defeated",
            "restart (or lobby)",
            "Good run!",
        ):
            self.assertIn(entry, screen)
        self.assertNotIn("attack <target_id>", screen)
        self.assertNotIn("Available movement positions", screen)
        session.get_client_id.return_value = 7
        guest_screen = MultiplayerUI().render_dungeon(session)
        self.assertIn("Waiting for the host", guest_screen)
        self.assertNotIn("restart (or lobby)", guest_screen)

    def test_client_actions_include_run_id_when_available(self):
        client = Client()
        with patch.object(client, "send") as send:
            client.move_player(3, 4, 5, 2)
            send.assert_called_once_with(
                {
                    "type": "game_command",
                    "command": "move",
                    "turn_number": 5,
                    "run_id": 2,
                    "x": 3,
                    "y": 4,
                }
            )
            send.reset_mock()
            client.return_to_lobby(2)
            send.assert_called_once_with({"type": "return_to_lobby", "run_id": 2})

    def test_session_ignores_retired_runs_and_older_revisions(self):
        session = Session()
        update = session._Session__update_game_snapshot
        close = session._Session__return_to_lobby
        first = {"run_id": 1, "revision": 30, "turn_number": 20}
        second = {"run_id": 2, "revision": 1, "turn_number": 1}
        self.assertTrue(update(first))
        close({"run_id": 1, "lobby": {"game_started": False}})
        self.assertIsNone(session.get_game_snapshot())
        self.assertFalse(update(dict(first, revision=999)))
        self.assertTrue(update(second))
        self.assertFalse(update(first))
        self.assertFalse(update(dict(second, revision=0)))
        close({"run_id": 1, "lobby": {"game_started": False}})
        self.assertEqual(session.get_game_snapshot(), second)


class TestMultiplayerRestartIntegration(unittest.TestCase):

    def setUp(self):
        self.host = Session()
        self.guest = Session()
        self.addCleanup(self.host.leave)
        self.addCleanup(self.guest.leave)
        self.host.host_game("Tony", port=0, host="127.0.0.1")
        self.server = self.host._Session__server
        self.port = self.host.get_address()[1]
        self.guest.join_game("127.0.0.1", self.port, "Alex")
        self.ready_and_start()

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for run lifecycle update!")

    def ready_and_start(self, run_id=1, host_class="Warrior", guest_class="Mage"):
        self.host.select_class(host_class)
        self.guest.select_class(guest_class)
        self.host.set_ready(True)
        self.guest.set_ready(True)
        self.wait_for(self.host, lambda: self.host.get_lobby_info()["can_start_game"])
        with patch.object(
            DungeonGenerator, "generate", side_effect=create_floor
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_empty_floor
        ):
            self.host.start_game(15, 15)
            for session in (self.host, self.guest):
                self.wait_for(
                    session,
                    lambda: (
                        session.get_game_snapshot() is not None
                        and session.get_game_snapshot()["run_id"] == run_id
                    ),
                )

    def wipe_party(self, grant_rewards=False):
        # Stage a defeated dungeon through the real server-owned GameState.
        with self.server._Server__lobby_lock:
            game = self.server._Server__game
            state = game._MultiplayerGame__game_state
            if grant_rewards:
                state.add_item_to_backpack(1, state.create_item("IronSword", "Rare"))
                state.record_enemy_defeat(8)
                state.advance_turn()
            for pid in state.get_living_player_ids():
                state.update_single_entity_stat(pid, "Health", 0)
            self.server._Server__broadcast_game_snapshot()
        for session in (self.host, self.guest):
            self.wait_for(session, lambda: session.get_game_snapshot()["game_over"])

    def return_party(self):
        self.host.return_to_lobby()
        for session in (self.host, self.guest):
            self.wait_for(
                session,
                lambda: (
                    session.get_game_snapshot() is None
                    and not session.get_lobby_info()["game_started"]
                ),
            )

    def wait_for_error(self, session, text):
        self.wait_for(
            session, lambda: any(text in msg for msg in session.get_messages())
        )
        self.assertTrue(session.is_connected())

    def test_host_can_restart_without_reconnect_and_state_is_fresh(self):
        self.wipe_party(grant_rewards=True)
        old = self.host.get_game_snapshot()
        self.assertEqual(old["enemies_defeated"], 1)
        self.assertTrue(find_entity(old, 1)["backpack"])
        ids = (self.host.get_client_id(), self.guest.get_client_id())
        self.return_party()

        for session in (self.host, self.guest):
            lobby = session.get_lobby_info()
            self.assertEqual(lobby["host_id"], ids[0])
            self.assertEqual(
                [player["player_id"] for player in lobby["players"]], list(ids)
            )
            self.assertEqual(
                [player["player_name"] for player in lobby["players"]], ["Tony", "Alex"]
            )
            self.assertEqual(
                [player["player_class"] for player in lobby["players"]],
                ["Warrior", "Mage"],
            )
            self.assertFalse(any(player["ready"] for player in lobby["players"]))
            self.assertTrue(session.is_connected())

        self.assertIsNone(self.server.get_game_snapshot())
        self.host.start_game()
        self.wait_for_error(self.host, "Lobby is not ready")
        self.ready_and_start(run_id=2, host_class="Mage", guest_class="Warrior")
        snapshot = self.host.get_game_snapshot()
        self.assertEqual(snapshot, self.guest.get_game_snapshot())
        self.assertEqual(snapshot["revision"], 1)
        self.assertEqual(snapshot["floor_number"], 1)
        self.assertEqual(snapshot["turn_number"], 1)
        self.assertEqual(snapshot["enemies_defeated"], 0)
        self.assertEqual(snapshot["pending_player_ids"], list(ids))
        self.assertFalse(snapshot["game_over"])
        for pid in ids:
            player = find_entity(snapshot, pid)
            self.assertEqual(player["health"], player["max_health"])
            self.assertFalse(player["backpack"])
            self.assertFalse(player["buffs"])
        self.assertEqual(find_entity(snapshot, 1)["type"], "mage")
        self.assertEqual(find_entity(snapshot, 1)["mana"], 100)
        self.assertEqual(find_entity(snapshot, 2)["type"], "warrior")

    def test_guest_cannot_return_party_to_lobby(self):
        self.wipe_party()
        before = self.server.get_game_snapshot()
        self.guest.return_to_lobby()
        self.wait_for_error(self.guest, "Only the host")
        self.assertEqual(self.server.get_game_snapshot(), before)
        self.assertTrue(self.server.get_lobby_info()["game_started"])

    def test_host_cannot_restart_active_run(self):
        before = self.server.get_game_snapshot()
        self.host.return_to_lobby()
        self.wait_for_error(self.host, "party is still alive")
        self.assertEqual(self.server.get_game_snapshot(), before)

    def test_malformed_restart_requests_are_recoverable(self):
        self.wipe_party()
        client = self.host._Session__client
        client.send({"type": "return_to_lobby", "run_id": True})
        self.wait_for_error(self.host, "Run has changed")
        client.send({"type": "return_to_lobby", "run_id": 1, "player_id": 1})
        self.wait_for_error(self.host, "Invalid return to lobby request")
        self.return_party()
        self.assertIsNone(self.server.get_game_snapshot())

    def test_stale_commands_rejected_after_restart_then_new_commands_work(self):
        self.wipe_party()
        self.return_party()
        self.ready_and_start(run_id=2)
        client = self.guest._Session__client
        client.wait_turn(turn_number=1, run_id=1)
        self.wait_for_error(self.guest, "Run has changed")
        client.wait_turn(turn_number=1)
        self.wait_for(
            self.guest,
            lambda: sum("Run has changed" in msg for msg in self.guest.get_messages())
            >= 2,
        )
        self.assertEqual(self.server.get_game_snapshot()["revision"], 1)

        self.host.wait_turn()
        self.guest.wait_turn()
        for session in (self.host, self.guest):
            self.wait_for(
                session, lambda: session.get_game_snapshot()["turn_number"] == 2
            )
        self.assertEqual(self.host.get_game_snapshot(), self.guest.get_game_snapshot())

    def test_old_return_request_cannot_close_new_defeated_run(self):
        self.wipe_party()
        self.return_party()
        self.ready_and_start(run_id=2)
        self.wipe_party()
        self.host._Session__client.return_to_lobby(1)
        self.wait_for_error(self.host, "Run has changed")
        self.assertEqual(self.server.get_game_snapshot()["run_id"], 2)
        self.return_party()

    def test_restart_is_idempotent_under_duplicate_requests(self):
        self.wipe_party()
        threads = [threading.Thread(target=self.host.return_to_lobby) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
        self.wait_for(self.host, lambda: self.host.get_game_snapshot() is None)
        self.wait_for(self.guest, lambda: self.guest.get_game_snapshot() is None)
        self.wait_for_error(self.host, "Game has not started")
        self.assertFalse(self.server.get_lobby_info()["game_started"])
        self.assertIsNone(self.server.get_game_snapshot())

    def test_new_guest_can_join_reopened_lobby(self):
        self.wipe_party()
        self.return_party()
        third = Session()
        self.addCleanup(third.leave)
        third.join_game("127.0.0.1", self.port, "Chris")
        self.wait_for(
            self.host, lambda: self.host.get_lobby_info()["player_count"] == 3
        )
        self.assertEqual(third.get_lobby_info()["player_count"], 3)
        self.assertFalse(third.get_lobby_info()["game_started"])

    def test_chat_still_works_after_game_over_and_return(self):
        self.wipe_party()
        self.guest.send_chat_message("Good run!")
        self.wait_for(
            self.host,
            lambda: any("Good run!" in msg for msg in self.host.get_messages()),
        )
        self.return_party()
        self.assertTrue(any("Good run!" in msg for msg in self.host.get_messages()))
        self.host.send_chat_message("Ready again?")
        self.wait_for(
            self.guest,
            lambda: any("Ready again?" in msg for msg in self.guest.get_messages()),
        )

    def test_reassigned_host_can_reopen_defeated_run(self):
        self.wipe_party()
        # Disconnect only the host's client, leaving the standalone listener running.
        self.host._Session__client.disconnect()
        self.wait_for(self.guest, lambda: self.guest.get_lobby_info()["host_id"] == 2)
        self.guest.return_to_lobby()
        self.wait_for(self.guest, lambda: self.guest.get_game_snapshot() is None)
        lobby = self.guest.get_lobby_info()
        self.assertEqual(lobby["player_count"], 1)
        self.assertFalse(lobby["game_started"])
        self.assertFalse(lobby["can_start_game"])

    def test_server_reopens_after_every_client_disconnects(self):
        self.host._Session__client.disconnect()
        self.guest._Session__client.disconnect()
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline and (
            self.server.get_lobby_info()["player_count"]
            or self.server.get_game_snapshot() is not None
        ):
            time.sleep(0.01)
        self.assertIsNone(self.server.get_game_snapshot())
        self.assertFalse(self.server.get_lobby_info()["game_started"])

        third = Session()
        self.addCleanup(third.leave)
        third.join_game("127.0.0.1", self.port, "Chris")
        self.assertEqual(third.get_lobby_info()["host_id"], third.get_client_id())
        self.assertTrue(third.is_connected())

    def test_ui_restart_returns_to_same_lobby_without_leaving_connection(self):
        self.wipe_party()
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.host), patch(
            "builtins.input", side_effect=["attack 99", "restart", "refresh", "leave"]
        ), redirect_stdout(io.StringIO()) as output:
            result = ui._MultiplayerUI__run_lobby()
        self.assertEqual(result, (False, "Left multiplayer lobby."))
        self.assertIn("GAME OVER", output.getvalue())
        self.assertIn("Game over! Wait for the host", output.getvalue())
        self.assertIn("MULTIPLAYER LOBBY", output.getvalue())
        self.assertTrue(self.host.is_connected())
        self.assertIsNone(self.host.get_game_snapshot())


if __name__ == "__main__":
    unittest.main()
