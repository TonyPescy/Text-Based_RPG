"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 18, 2026
Filename: test_multiplayer_turns.py
Purpose: Utlizes unittest to test player turns, round progression, and turn synchronization.
"""

# Imports
import io
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from game import GameState
from multiplayer import MultiplayerGame, Session
from ui import MultiplayerUI


def get_entity(snapshot, player_id):
    return next(entity for entity in snapshot["entities"] if entity["id"] == player_id)


def wait_request(turn_number=1, **kwargs):
    return {
        "type": "game_command",
        "command": "wait",
        "turn_number": turn_number,
        **kwargs,
    }


def move_request(x, y, turn_number=1):
    return {
        "type": "game_command",
        "command": "move",
        "x": x,
        "y": y,
        "turn_number": turn_number,
    }


def make_game(player_ids=(1, 12)):
    return MultiplayerGame(
        25,
        25,
        [
            {
                "player_id": player_id,
                "player_name": f"Player{player_id}",
                "player_class": "Warrior" if index % 2 == 0 else "Mage",
            }
            for index, player_id in enumerate(player_ids)
        ],
    )


class TestMultiplayerTurns(unittest.TestCase):

    def setUp(self):
        self.game = make_game()

    def assert_rejected(self, player_id, message, error):
        before = self.game.get_snapshot()
        with self.assertRaisesRegex(ValueError, error):
            self.game.execute_game_command(player_id, message)
        self.assertEqual(self.game.get_snapshot(), before)

    def wait(self, player_id, turn_number=1):
        self.game.execute_game_command(player_id, wait_request(turn_number))

    def test_initial_turn(self):
        snapshot = self.game.get_snapshot()
        self.assertEqual(snapshot["turn_number"], 1)
        self.assertEqual(snapshot["pending_player_ids"], [1, 12])
        self.assertEqual(snapshot["acted_player_ids"], [])

    def test_first_move_consumes_one_action(self):
        before = self.game.get_snapshot()
        destination = get_entity(before, 12)["available_moves"][0]
        self.game.execute_game_command(12, move_request(*destination))
        after = self.game.get_snapshot()
        self.assertEqual(after["revision"], before["revision"] + 1)
        self.assertEqual(after["turn_number"], 1)
        self.assertEqual(after["acted_player_ids"], [12])
        self.assertEqual(after["pending_player_ids"], [1])
        self.assertEqual(get_entity(after, 12)["position"], destination)
        self.assertEqual(get_entity(after, 12)["available_moves"], [])

    def test_wait_consumes_action_without_moving(self):
        before = self.game.get_snapshot()
        self.wait(12)
        after = self.game.get_snapshot()
        self.assertEqual(after["turn_number"], 1)
        self.assertEqual(after["pending_player_ids"], [1])
        self.assertEqual(
            get_entity(after, 12)["position"], get_entity(before, 12)["position"]
        )
        self.assertEqual(after["action_log"][-1], [1, "Player12 (12) waited."])

    def test_double_wait_rejected(self):
        self.wait(12)
        self.assert_rejected(12, wait_request(), "already acted")

    def test_move_after_wait_rejected(self):
        destination = get_entity(self.game.get_snapshot(), 12)["available_moves"][0]
        self.wait(12)
        self.assert_rejected(12, move_request(*destination), "already acted")

    def test_wait_after_move_rejected(self):
        destination = get_entity(self.game.get_snapshot(), 12)["available_moves"][0]
        self.game.execute_game_command(12, move_request(*destination))
        self.assert_rejected(12, wait_request(), "already acted")

    def test_invalid_move_does_not_consume_action(self):
        self.assert_rejected(12, move_request(0, 0), "impassable")
        self.wait(12)
        self.assertEqual(self.game.get_snapshot()["acted_player_ids"], [12])

    def test_round_advances_only_after_everyone_acts(self):
        original = self.game.get_snapshot()
        self.wait(12)
        self.wait(1)
        after = self.game.get_snapshot()
        self.assertEqual(after["revision"], original["revision"] + 2)
        self.assertEqual(after["turn_number"], 2)
        self.assertEqual(after["pending_player_ids"], [1, 12])
        self.assertEqual(after["acted_player_ids"], [])
        self.assertEqual([entry[0] for entry in after["action_log"][-2:]], [1, 1])
        self.wait(1, 2)
        self.assertEqual(self.game.get_snapshot()["action_log"][-1][0], 2)
        self.wait(12, 2)
        self.assertEqual(self.game.get_snapshot()["turn_number"], 3)

    def test_four_players_act_in_any_order(self):
        self.game = make_game((1, 6, 12, 27))
        for player_id in (27, 12, 1):
            self.wait(player_id)
            self.assertEqual(self.game.get_snapshot()["turn_number"], 1)
        self.assertEqual(self.game.get_snapshot()["pending_player_ids"], [6])
        self.wait(6)
        self.assertEqual(self.game.get_snapshot()["turn_number"], 2)
        self.assertEqual(self.game.get_snapshot()["pending_player_ids"], [1, 6, 12, 27])

    def test_stale_request_rejected_after_round_advances(self):
        self.wait(12)
        self.wait(1)
        self.assert_rejected(12, wait_request(), "Turn has changed")
        self.wait(12, 2)
        self.assertEqual(self.game.get_snapshot()["acted_player_ids"], [12])

    def test_future_or_invalid_turn_number_rejected(self):
        for number in (0, 2, -1, True, 1.0, "1", None):
            with self.subTest(number=number):
                self.assert_rejected(12, wait_request(number), "Turn has changed")

    def test_missing_turn_number_rejected(self):
        message = wait_request()
        del message["turn_number"]
        self.assert_rejected(12, message, "Invalid wait command")

    def test_wait_rejects_spoofed_player_id(self):
        self.assert_rejected(12, wait_request(player_id=1), "Invalid wait command")

    def test_pending_disconnect_completes_round(self):
        self.wait(1)
        self.game.remove_player(12)
        after = self.game.get_snapshot()
        self.assertEqual(after["turn_number"], 2)
        self.assertEqual(after["pending_player_ids"], [1])
        self.assertEqual(after["acted_player_ids"], [])
        self.assert_rejected(12, wait_request(2), "not connected")

    def test_acted_disconnect_does_not_skip_remaining_player(self):
        self.wait(12)
        self.game.remove_player(12)
        self.assertEqual(self.game.get_snapshot()["turn_number"], 1)
        self.assertEqual(self.game.get_snapshot()["pending_player_ids"], [1])
        self.wait(1)
        self.assertEqual(self.game.get_snapshot()["turn_number"], 2)

    def test_empty_party_does_not_advance(self):
        self.game.remove_player(1)
        self.game.remove_player(12)
        after = self.game.get_snapshot()
        self.assertEqual(after["turn_number"], 1)
        self.assertEqual(after["pending_player_ids"], [])
        self.assertTrue(after["game_over"])

    def test_dead_player_cannot_act_or_block_round(self):
        state = self.game._MultiplayerGame__game_state
        state.get_entity_from_list(12).update_single_stat("Health", 0)
        self.assertEqual(self.game.get_snapshot()["pending_player_ids"], [1])
        self.assert_rejected(12, wait_request(), "not alive")
        self.wait(1)
        self.assertEqual(self.game.get_snapshot()["turn_number"], 2)
        self.assertEqual(self.game.get_snapshot()["pending_player_ids"], [1])

    def test_ai_and_ticks_once_per_round_in_order(self):
        phases = []
        with patch.object(
            GameState,
            "process_tick_for_all_entities",
            side_effect=lambda: phases.append("tick") or [],
        ) as tick, patch.object(
            GameState,
            "process_ai_for_all_entities",
            side_effect=lambda: phases.append("ai"),
        ) as ai:
            self.wait(12)
            tick.assert_not_called()
            ai.assert_not_called()
            self.wait(1)
            ai.assert_called_once_with()
            tick.assert_called_once_with()
            self.assertEqual(phases, ["ai", "tick"])

    def test_temporary_buffs_expire_only_after_completed_rounds(self):
        state = self.game._MultiplayerGame__game_state
        player = state.get_entity_from_list(1)
        player.add_temp_buff(
            {
                "Name": "Test buff",
                "Effects": {"Flat_modifiers": {"Attack": 1}, "Percent_modifiers": {}},
                "Turns": 2,
            }
        )
        self.wait(12)
        self.assertIn("Test buff", get_entity(self.game.get_snapshot(), 1)["buffs"])
        self.wait(1)
        self.assertIn("Test buff", get_entity(self.game.get_snapshot(), 1)["buffs"])
        self.wait(12, 2)
        self.assertIn("Test buff", get_entity(self.game.get_snapshot(), 1)["buffs"])
        self.wait(1, 2)
        self.assertNotIn("Test buff", get_entity(self.game.get_snapshot(), 1)["buffs"])

    def test_ui_shows_action_status(self):
        session = Mock()
        session.get_client_id.return_value = 12
        session.get_display_name.return_value = "Player12 (12)"
        session.get_messages.return_value = ()
        session.get_game_snapshot.side_effect = self.game.get_snapshot
        ui = MultiplayerUI()
        self.assertIn("YOUR TURN - Choose an action.", ui.render_dungeon(session))
        self.assertIn("wait - Skip", ui.render_dungeon(session))
        self.wait(12)
        screen = ui.render_dungeon(session)
        self.assertIn("Action complete - Waiting for party members.", screen)
        self.assertIn("| Pending", screen)
        self.assertIn("| Acted", screen)


class TestMultiplayerTurnsIntegration(unittest.TestCase):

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
        self.host.start_game(25, 25)
        for session in (self.host, self.guest):
            self.wait_for(session, lambda: session.get_game_snapshot() is not None)

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for turn synchronization!")

    def wait_for_revision(self, revision):
        for session in (self.host, self.guest):
            self.wait_for(
                session, lambda: session.get_game_snapshot()["revision"] >= revision
            )
        self.assertEqual(self.host.get_game_snapshot(), self.guest.get_game_snapshot())

    def test_wait_updates_both_clients_and_advances_round(self):
        self.guest.wait_turn()
        self.wait_for_revision(2)
        self.assertEqual(
            self.host.get_game_snapshot()["acted_player_ids"],
            [self.guest.get_client_id()],
        )
        self.host.wait_turn()
        self.wait_for_revision(3)
        self.assertEqual(self.host.get_game_snapshot()["turn_number"], 2)
        self.assertEqual(self.guest.get_game_snapshot()["acted_player_ids"], [])

    def test_duplicate_and_stale_requests_are_recoverable(self):
        self.guest.wait_turn()
        self.wait_for_revision(2)
        self.guest.wait_turn()
        self.wait_for(
            self.guest,
            lambda: any(
                "already acted" in message for message in self.guest.get_messages()
            ),
        )
        self.assertEqual(self.guest.get_game_snapshot()["revision"], 2)
        self.host.wait_turn()
        self.wait_for_revision(3)
        self.guest._Session__client.send(wait_request(1))
        self.wait_for(
            self.guest,
            lambda: any(
                "Turn has changed" in message for message in self.guest.get_messages()
            ),
        )
        self.assertTrue(self.guest.is_connected())
        self.assertEqual(self.guest.get_game_snapshot()["revision"], 3)
        self.guest.wait_turn()
        self.wait_for_revision(4)
        self.assertEqual(self.host.get_game_snapshot()["turn_number"], 2)

    def test_simultaneous_waits_complete_one_round(self):
        threads = [
            threading.Thread(target=session.wait_turn)
            for session in (self.host, self.guest)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
        self.wait_for_revision(3)
        snapshot = self.host.get_game_snapshot()
        self.assertEqual(snapshot["turn_number"], 2)
        self.assertEqual(snapshot["revision"], 3)
        self.assertEqual(snapshot["pending_player_ids"], [1, 2])

    def test_disconnect_unblocks_waiting_player(self):
        self.host.wait_turn()
        self.wait_for_revision(2)
        self.guest.leave()
        self.wait_for(
            self.host, lambda: self.host.get_game_snapshot()["turn_number"] == 2
        )
        self.assertEqual(
            self.host.get_game_snapshot()["pending_player_ids"],
            [self.host.get_client_id()],
        )

    def test_chat_and_refresh_do_not_consume_action(self):
        before = self.host.get_game_snapshot()
        self.guest.request_game_state()
        self.guest.send_chat_message("Ready for the next room!")
        self.wait_for(
            self.host,
            lambda: any(
                "Ready for the next room!" in message
                for message in self.host.get_messages()
            ),
        )
        self.guest.poll_messages(timeout=0.1)
        self.assertEqual(self.host.get_game_snapshot(), before)
        self.assertEqual(self.guest.get_game_snapshot(), before)

    def test_dungeon_ui_wait_command(self):
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.guest), patch(
            "builtins.input", side_effect=["wait", "leave"]
        ), redirect_stdout(io.StringIO()):
            self.assertEqual(
                ui._MultiplayerUI__run_dungeon(), (False, "Left multiplayer dungeon.")
            )
        self.wait_for_revision(2)
        self.assertEqual(
            self.host.get_game_snapshot()["acted_player_ids"],
            [self.guest.get_client_id()],
        )


if __name__ == "__main__":
    unittest.main()
