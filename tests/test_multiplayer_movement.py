"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 18, 2026
Filename: test_multiplayer_movement.py
Purpose: Utlizes unittest to test server movement and multiplayer syncing.
"""

# Imports

import io
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from commands import CommandManager, MoveCommand
from multiplayer import MultiplayerGame, Session
from ui import MultiplayerUI


def get_entity(snapshot, entity_id):
    return next(entity for entity in snapshot["entities"] if entity["id"] == entity_id)


def move_request(x, y, turn_number=1, **kwargs):
    return {
        "type": "game_command",
        "command": "move",
        "x": x,
        "y": y,
        "turn_number": turn_number,
        **kwargs,
    }


class TestMultiplayerMovement(unittest.TestCase):

    def setUp(self):
        self.game = MultiplayerGame(
            25,
            25,
            [
                {"player_id": 1, "player_name": "Tony", "player_class": "Warrior"},
                {"player_id": 12, "player_name": "Alex", "player_class": "Mage"},
            ],
        )

    def available_move(self, player_id=12):
        positions = get_entity(self.game.get_snapshot(), player_id)["available_moves"]
        self.assertTrue(positions, "Generated player must have a reachable destination")
        return positions[0]

    def assert_rejected(self, player_id, message, error):
        original = self.game.get_snapshot()
        with self.assertRaisesRegex(ValueError, error):
            self.game.execute_game_command(player_id, message)
        self.assertEqual(self.game.get_snapshot(), original)

    def test_move_uses_existing_command_manager_and_move_command(self):
        before = self.game.get_snapshot()
        destination = self.available_move()
        original_execute = CommandManager.execute_command
        executed = []

        def record_execute(manager, command):
            executed.append(command)
            return original_execute(manager, command)

        with patch.object(CommandManager, "execute_command", record_execute):
            self.game.execute_game_command(12, move_request(*destination))

        self.assertEqual(len(executed), 1)
        self.assertIsInstance(executed[0], MoveCommand)
        after = self.game.get_snapshot()
        self.assertEqual(get_entity(after, 12)["position"], destination)
        self.assertEqual(
            get_entity(after, 1),
            {
                **get_entity(before, 1),
                "available_moves": get_entity(after, 1)["available_moves"],
            },
        )
        self.assertEqual(after["revision"], before["revision"] + 1)
        self.assertEqual(after["turn_number"], before["turn_number"])
        self.assertIn("moved to", after["action_log"][-1][1])
        self.assertNotIn(destination, get_entity(after, 12)["available_moves"])

    def test_move_rejects_occupied_tile(self):
        destination = get_entity(self.game.get_snapshot(), 1)["position"]
        self.assert_rejected(12, move_request(*destination), "already present")

    def test_move_rejects_current_tile(self):
        destination = get_entity(self.game.get_snapshot(), 12)["position"]
        self.assert_rejected(12, move_request(*destination), "already present")

    def test_move_rejects_wall(self):
        self.assert_rejected(12, move_request(0, 0), "impassable")

    def test_move_rejects_out_of_bounds_coordinates(self):
        for x, y in [(-1, 0), (25, 0), (0, 25), (0, -1)]:
            with self.subTest(x=x, y=y):
                self.assert_rejected(12, move_request(x, y), "grid bounds")

    def test_move_rejects_non_integer_coordinates(self):
        for x, y in [("1", 2), (1.5, 2), (True, 2), (None, 2), (1, False)]:
            with self.subTest(x=x, y=y):
                self.assert_rejected(12, move_request(x, y), "integers")

    def test_move_rejects_out_of_range_target(self):
        snapshot = self.game.get_snapshot()
        player = get_entity(snapshot, 12)
        sx, sy = player["position"]
        occupied = [entity["position"] for entity in snapshot["entities"]]
        target = next(
            [x, y]
            for y, row in enumerate(snapshot["terrain"])
            for x, tile in enumerate(row)
            if tile.lower() != "wall"
            and [x, y] not in occupied
            and abs(x - sx) + abs(y - sy) > player["speed"]
        )
        self.assert_rejected(12, move_request(*target), "out of player's range")

    def test_move_rejects_spoofed_entity_id(self):
        self.assert_rejected(
            12,
            move_request(*self.available_move(), entity_id=1),
            "Invalid move command",
        )

    def test_move_rejects_missing_coordinates(self):
        self.assert_rejected(
            12,
            {"type": "game_command", "command": "move", "x": 1},
            "Invalid move command",
        )

    def test_move_rejects_unregistered_and_disconnected_players(self):
        self.assert_rejected(999, move_request(1, 1), "not connected")
        self.game.remove_player(12)
        self.assert_rejected(12, move_request(1, 1), "not connected")

    def test_unknown_command_is_rejected(self):
        self.assert_rejected(
            12, {"type": "game_command", "command": "undo"}, "Unknown game command"
        )

    def test_movement_hints_in_hud(self):
        session = Mock()
        session.get_game_snapshot.return_value = self.game.get_snapshot()
        session.get_client_id.return_value = 12
        session.get_display_name.return_value = "Alex (12)"
        session.get_messages.return_value = ()
        screen = MultiplayerUI().render_dungeon(session)
        self.assertIn("Available movement positions:", screen)
        self.assertIn(str(tuple(self.available_move())), screen)
        self.assertIn("move <x> <y>", screen)


class TestMultiplayerMovementIntegration(unittest.TestCase):

    def setUp(self):
        self.host = Session()
        self.guest = Session()
        self.addCleanup(self.host.leave)
        self.addCleanup(self.guest.leave)
        self.host.host_game("Tony", port=0, host="127.0.0.1")
        self.guest.join_game("127.0.0.1", self.host.get_address()[1], "Alex")

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for movement update!")

    def start_game(self):
        self.host.select_class("Warrior")
        self.host.set_ready(True)
        self.guest.select_class("Mage")
        self.guest.set_ready(True)
        self.wait_for(self.host, lambda: self.host.get_lobby_info()["can_start_game"])
        self.host.start_game(25, 25)
        for session in (self.host, self.guest):
            self.wait_for(session, lambda: session.get_game_snapshot() is not None)
        return self.host.get_game_snapshot()

    def wait_for_revision(self, revision):
        for session in (self.host, self.guest):
            self.wait_for(
                session, lambda: session.get_game_snapshot()["revision"] >= revision
            )

    def test_guest_and_host_movement_synchronize(self):
        snapshot = self.start_game()
        for expected_turn, session in enumerate((self.guest, self.host), start=1):
            revision = snapshot["revision"] + 1
            player_id = session.get_client_id()
            destination = get_entity(snapshot, player_id)["available_moves"][0]
            session.move_player(*destination)
            self.wait_for_revision(revision)
            snapshot = self.host.get_game_snapshot()
            self.assertEqual(snapshot, self.guest.get_game_snapshot())
            self.assertEqual(get_entity(snapshot, player_id)["position"], destination)
            self.assertEqual(snapshot["revision"], revision)
            self.assertEqual(snapshot["turn_number"], expected_turn)

    def test_invalid_request_does_not_disconnect_or_change_game(self):
        snapshot = self.start_game()
        self.guest.move_player(0, 0)
        self.wait_for(
            self.guest,
            lambda: any("impassable" in msg for msg in self.guest.get_messages()),
        )
        self.assertTrue(self.guest.is_connected())
        self.assertEqual(self.guest.get_game_snapshot(), snapshot)
        self.assertEqual(self.host.get_game_snapshot(), snapshot)

        # Bypass the normal Client method to attempt spoofing on the wire.
        host_destination = get_entity(snapshot, self.host.get_client_id())[
            "available_moves"
        ][0]
        self.guest._Session__client.send(
            move_request(*host_destination, entity_id=self.host.get_client_id())
        )
        self.wait_for(
            self.guest,
            lambda: any(
                "Invalid move command" in msg for msg in self.guest.get_messages()
            ),
        )
        self.assertTrue(self.guest.is_connected())
        self.assertEqual(self.host.get_game_snapshot(), snapshot)
        self.assertEqual(self.guest.get_game_snapshot(), snapshot)

        destination = get_entity(snapshot, self.guest.get_client_id())[
            "available_moves"
        ][0]
        self.guest.move_player(*destination)
        self.wait_for_revision(snapshot["revision"] + 1)

    def test_move_before_start_is_recoverable(self):
        self.guest.move_player(1, 1)
        self.wait_for(
            self.guest,
            lambda: any(
                "Game has not started" in msg for msg in self.guest.get_messages()
            ),
        )
        self.assertTrue(self.guest.is_connected())
        self.assertIsNone(self.guest.get_game_snapshot())

    def test_ui_move_sends_correct_coordinates(self):
        snapshot = self.start_game()
        destination = get_entity(snapshot, self.guest.get_client_id())[
            "available_moves"
        ][0]
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.guest), patch(
            "builtins.input",
            side_effect=[f"move {destination[0]} {destination[1]}", "leave"],
        ), redirect_stdout(io.StringIO()):
            self.assertEqual(
                ui._MultiplayerUI__run_dungeon(), (False, "Left multiplayer dungeon.")
            )
        self.wait_for_revision(snapshot["revision"] + 1)
        self.assertEqual(
            get_entity(self.host.get_game_snapshot(), self.guest.get_client_id())[
                "position"
            ],
            destination,
        )

    def test_ui_rejects_invalid_move_arguments(self):
        self.start_game()
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.guest), patch(
            "builtins.input", side_effect=["move 1", "move a b", "leave"]
        ), redirect_stdout(io.StringIO()) as output:
            ui._MultiplayerUI__run_dungeon()
        self.assertIn("Use move <x> <y>!", output.getvalue())
        self.assertIn("Dungeon coordinates must be integers!", output.getvalue())

    def test_concurrent_moves_serialize(self):
        snapshot = self.start_game()
        first = get_entity(snapshot, self.host.get_client_id())
        second = get_entity(snapshot, self.guest.get_client_id())
        shared = sorted(
            set(map(tuple, first["available_moves"]))
            & set(map(tuple, second["available_moves"]))
        )
        self.assertTrue(shared, "Players spawning together must share a reachable tile")
        target = shared[0]
        threads = [
            threading.Thread(target=session.move_player, args=target)
            for session in (self.host, self.guest)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
        self.wait_for_revision(snapshot["revision"] + 1)
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            self.host.poll_messages(timeout=0.05)
            self.guest.poll_messages(timeout=0.05)
            if any(
                "already present" in msg
                for session in (self.host, self.guest)
                for msg in session.get_messages()
            ):
                break
        else:
            self.fail("One of the two competing moves must be rejected!")
        result = self.host.get_game_snapshot()
        self.assertEqual(result, self.guest.get_game_snapshot())
        self.assertEqual(result["revision"], snapshot["revision"] + 1)
        self.assertEqual(
            sum(entity["position"] == list(target) for entity in result["entities"]), 1
        )


if __name__ == "__main__":
    unittest.main()
