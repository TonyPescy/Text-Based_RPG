"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 17, 2026
Filename: test_multiplayer_game.py
Purpose: Utilizes unittest to test shared dungeon snapshots, snycing, and multiplayer rendering.
"""

# Imports
import io
import json
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from multiplayer import MultiplayerGame, Session
from multiplayer.message_protocol import MAX_MESSAGE_SIZE
from ui import MultiplayerUI


class TestMultiplayerGame(unittest.TestCase):

    def make_game(self, width=20, height=15):
        return MultiplayerGame(
            width,
            height,
            [
                {"player_id": 1, "player_name": "Tony", "player_class": "Warrior"},
                {"player_id": 12, "player_name": "Alex", "player_class": "Mage"},
            ],
        )

    def test_snapshot_dimensions_and_positions(self):
        snapshot = self.make_game().get_snapshot()
        self.assertEqual((snapshot["width"], snapshot["height"]), (20, 15))
        self.assertEqual(len(snapshot["terrain"]), 15)
        self.assertTrue(all(len(row) == 20 for row in snapshot["terrain"]))
        self.assertEqual(snapshot["floor_number"], 1)
        self.assertEqual(snapshot["turn_number"], 1)
        self.assertEqual(snapshot["player_ids"], [1, 12])
        self.assertEqual(snapshot["living_player_ids"], [1, 12])
        entities = {entity["id"]: entity for entity in snapshot["entities"]}
        self.assertEqual(entities[1]["name"], "Tony")
        self.assertEqual(entities[12]["name"], "Alex")
        self.assertEqual(entities[1]["type"], "warrior")
        self.assertEqual(entities[12]["type"], "mage")
        self.assertEqual(entities[12]["mana"], 100)
        self.assertNotEqual(entities[1]["position"], entities[12]["position"])
        for entity in entities.values():
            x, y = entity["position"]
            self.assertNotEqual(snapshot["terrain"][y][x].lower(), "wall")
        self.assertEqual(len(entities[1]["inventory"]), 3)
        self.assertFalse(snapshot["game_over"])

    def test_snapshot_json_roundtrip_and_protocol_limit(self):
        snapshot = self.make_game(50, 50).get_snapshot()
        payload = json.dumps({"type": "game_state", "game": snapshot})
        self.assertLess(len(payload.encode()), MAX_MESSAGE_SIZE)
        self.assertEqual(json.loads(payload)["game"], snapshot)

    def test_snapshot_is_detached(self):
        game = self.make_game()
        original = game.get_snapshot()
        snapshot = game.get_snapshot()
        snapshot["terrain"][0][0] = "Changed"
        snapshot["entities"][0]["health"] = -100
        snapshot["players"][0]["player_name"] = "Changed"
        self.assertEqual(game.get_snapshot(), original)

    def test_remove_player_updates_roster_and_revision(self):
        game = self.make_game()
        before = game.get_snapshot()
        self.assertTrue(game.remove_player(12))
        after = game.get_snapshot()
        self.assertEqual(after["revision"], before["revision"] + 1)
        self.assertEqual(after["player_ids"], [1, 12])
        self.assertEqual(after["living_player_ids"], [1])
        self.assertFalse(after["players"][1]["connected"])
        self.assertNotIn(12, [entity["id"] for entity in after["entities"]])
        self.assertFalse(game.remove_player(12))
        self.assertFalse(game.remove_player(999))
        self.assertEqual(game.get_snapshot(), after)

    def test_render_map_supports_multi_digit_player_ids(self):
        snapshot = self.make_game().get_snapshot()
        result = MultiplayerUI.render_dungeon_map(snapshot, 12, full_map=True)
        lines = result.splitlines()
        self.assertEqual(len(lines), snapshot["height"] + 1)
        for entity in snapshot["entities"]:
            if entity["id"] in snapshot["player_ids"]:
                x, y = entity["position"]
                self.assertEqual(lines[y + 1].split()[x + 1], str(entity["id"]))

    def test_local_viewport_is_eleven_tiles(self):
        snapshot = self.make_game().get_snapshot()
        lines = MultiplayerUI.render_dungeon_map(snapshot, 12).splitlines()
        self.assertEqual(len(lines), 12)
        self.assertEqual(len(lines[0].split()), 11)
        self.assertTrue(all(len(line.split()) == 12 for line in lines[1:]))

    def test_dungeon_hud_uses_local_character_and_party(self):
        session = Mock()
        session.get_game_snapshot.return_value = self.make_game().get_snapshot()
        session.get_client_id.return_value = 12
        session.get_display_name.return_value = "Alex (12)"
        session.get_messages.return_value = ("Tony (1): Hello!",)
        screen = MultiplayerUI().render_dungeon(session)
        for value in (
            "MULTIPLAYER DUNGEON",
            "Floor: 1",
            "Alex (12) - Mage",
            "MP: 100/100",
            "HP: 70/70",
            "Tony (1) | Warrior",
            "Weapon:",
            "ACTION LOG",
            "Tony (1): Hello!",
        ):
            self.assertIn(value, screen)


class TestSharedDungeonIntegration(unittest.TestCase):

    def setUp(self):
        self.host = self.make_session()
        self.host.host_game("Tony", port=0, host="127.0.0.1")
        self.guest = self.make_session()
        self.guest.join_game("127.0.0.1", self.host.get_address()[1], "Alex")

    def make_session(self):
        session = Session()
        self.addCleanup(session.leave)
        return session

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for game snapshot!")

    def prepare_game(self):
        self.host.select_class("Warrior")
        self.host.set_ready(True)
        self.guest.select_class("Mage")
        self.guest.set_ready(True)
        self.wait_for(self.host, lambda: self.host.get_lobby_info()["can_start_game"])

    def start_game(self, width=None, height=None):
        self.prepare_game()
        self.host.start_game(width, height)
        for session in (self.host, self.guest):
            self.wait_for(session, lambda: session.get_game_snapshot() is not None)
        return self.host.get_game_snapshot()

    def test_start_synchronizes_one_shared_dungeon(self):
        snapshot = self.start_game(20, 17)
        self.assertEqual(snapshot, self.guest.get_game_snapshot())
        self.assertEqual((snapshot["width"], snapshot["height"]), (20, 17))
        self.assertEqual(
            snapshot["player_ids"],
            [
                self.host.get_client_id(),
                self.guest.get_client_id(),
            ],
        )
        self.assertEqual(snapshot["revision"], 1)
        # Clear the cached view so only an actual server reply can pass.
        self.guest._Session__game_snapshot = None
        self.guest.request_game_state()
        self.wait_for(self.guest, lambda: self.guest.get_game_snapshot() == snapshot)
        self.assertEqual(self.host.get_game_snapshot(), snapshot)

    def test_invalid_start_recoverable_and_default_size(self):
        self.prepare_game()
        self.guest.start_game()
        self.wait_for(
            self.guest,
            lambda: any("Only the host" in msg for msg in self.guest.get_messages()),
        )
        self.host.start_game(1, 20)
        self.wait_for(
            self.host,
            lambda: any(
                "Invalid dungeon dimensions" in msg for msg in self.host.get_messages()
            ),
        )
        self.assertTrue(self.host.get_lobby_info()["can_start_game"])
        self.assertIsNone(self.host.get_game_snapshot())
        self.assertTrue(self.host.is_connected())
        self.host.start_game()
        self.wait_for(self.host, lambda: self.host.get_game_snapshot() is not None)
        snapshot = self.host.get_game_snapshot()
        self.assertEqual((snapshot["width"], snapshot["height"]), (15, 15))

    def test_request_before_game_start_reports_error(self):
        self.guest.request_game_state()
        self.wait_for(
            self.guest,
            lambda: any(
                "Game has not started" in msg for msg in self.guest.get_messages()
            ),
        )
        self.assertTrue(self.guest.is_connected())
        self.assertIsNone(self.guest.get_game_snapshot())

    def test_disconnect_removes_player_and_updates_remaining_client(self):
        initial = self.start_game()
        guest_id = self.guest.get_client_id()
        self.guest.leave()
        self.wait_for(
            self.host,
            lambda: self.host.get_game_snapshot()["revision"] > initial["revision"],
        )
        snapshot = self.host.get_game_snapshot()
        self.assertIsNone(self.guest.get_game_snapshot())
        self.assertNotIn(guest_id, snapshot["living_player_ids"])
        self.assertNotIn(guest_id, [entity["id"] for entity in snapshot["entities"]])
        self.assertFalse(snapshot["players"][1]["connected"])
        self.assertTrue(self.host.is_connected())

    def test_host_leave_clears_game_and_disconnects_guest(self):
        self.start_game()
        self.host.leave()
        self.wait_for(self.guest, lambda: not self.guest.is_connected())
        self.assertIsNone(self.host.get_game_snapshot())
        self.guest.leave()
        self.assertIsNone(self.guest.get_game_snapshot())

    def test_lobby_to_dungeon_ui_transition(self):
        self.start_game()
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.guest), patch(
            "builtins.input", side_effect=["map", "refresh", "leave"]
        ), redirect_stdout(io.StringIO()) as output:
            result = ui._MultiplayerUI__run_lobby()
        self.assertEqual(result, (False, "Left multiplayer dungeon."))
        self.assertIn("MULTIPLAYER DUNGEON", output.getvalue())
        self.assertIn("Alex (2) - Mage", output.getvalue())

    def test_session_snapshot_is_detached_and_ignores_older_revision(self):
        original = self.start_game()
        copy = self.guest.get_game_snapshot()
        copy["terrain"][0][0] = "Changed"
        self.assertEqual(self.guest.get_game_snapshot(), original)
        stale = dict(original, revision=0, turn_number=999)
        self.guest._Session__update_game_snapshot(stale)
        self.assertEqual(self.guest.get_game_snapshot(), original)


if __name__ == "__main__":
    unittest.main()
