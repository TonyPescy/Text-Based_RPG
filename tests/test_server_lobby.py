"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: test_server_lobby.py
Purpose: Utilizes unittest to test integration between lobby, server, and clients
"""

# Imports
import unittest
import threading
import time
from multiplayer import Client, Server, Lobby, ProtocolError


class TestServerLobby(unittest.TestCase):

    def setUp(self):
        self.server = Server(host="127.0.0.1", port=0)
        self.clients = []

        self.server_thread = threading.Thread(
            target=self.server.start,
            daemon=True,
        )

        self.addCleanup(self.cleanup_connections)

        self.server_thread.start()

        self.wait_for(lambda: self.server.is_running())

        self.port = self.server._Server__server_socket.getsockname()[1]

    def cleanup_connections(self):
        for client in self.clients:
            client.disconnect()

        self.server.stop()

        if self.server_thread.ident is not None:
            self.server_thread.join(timeout=3)
            self.assertFalse(self.server_thread.is_alive())

    def wait_for(self, condition, timeout=3):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            if condition():
                return

            time.sleep(0.01)

        self.fail("Timed out waiting for condition!")

    def create_client(self):
        client = Client()
        self.clients.append(client)

        return client

    def connect_client(self, name="Tony"):
        client = self.create_client()

        client.connect("127.0.0.1", self.port, name)

        return client

    def receive_message(self, client, message_type, condition=None):
        received = []

        def message_received():
            for message in client.get_received_messages():
                if message.get("type") != message_type:
                    continue

                if condition is None or condition(message):
                    received.append(message)

            return bool(received)

        self.wait_for(message_received)

        return received[-1]

    def get_player_info(self, player_id):
        lobby = self.server.get_lobby_info()

        for player in lobby["players"]:
            if player["player_id"] == player_id:
                return player

        return None

    def ready_client(self, client, player_class):
        client_id = client.get_client_id()

        client.select_class(player_class)
        client.set_ready(True)

        self.wait_for(lambda: self.get_player_info(client_id)["ready"])

    def prepare_lobby(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        self.ready_client(first, "Warrior")
        self.ready_client(second, "Mage")

        self.wait_for(lambda: self.server.get_lobby_info()["can_start_game"])

        return first, second

    # Registration tests

    def test_empty_lobby(self):
        info = self.server.get_lobby_info()

        self.assertEqual(info["player_count"], 0)
        self.assertIsNone(info["host_id"])
        self.assertFalse(info["game_started"])

    def test_registered_client_added_to_lobby(self):
        client = self.connect_client()

        player = self.get_player_info(client.get_client_id())

        self.assertEqual(
            player,
            {
                "player_id": client.get_client_id(),
                "player_name": "Tony",
                "player_class": None,
                "ready": False,
            },
        )

    def test_first_registered_client_becomes_host(self):
        client = self.connect_client()

        self.assertEqual(
            self.server.get_lobby_info()["host_id"],
            client.get_client_id(),
        )

    def test_multiple_registered_clients(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        info = self.server.get_lobby_info()

        self.assertEqual(info["player_count"], 2)
        self.assertEqual(info["host_id"], first.get_client_id())

        self.assertIsNotNone(self.get_player_info(second.get_client_id()))

    def test_duplicate_name_not_added_to_lobby(self):
        original = self.connect_client("Tony")
        duplicate = self.create_client()

        with self.assertRaises(ProtocolError):
            duplicate.connect("127.0.0.1", self.port, "TONY")

        self.assertEqual(
            self.server.get_lobby_info()["player_count"],
            1,
        )

        self.assertTrue(original.is_connected())
        self.assertFalse(duplicate.is_connected())

    def test_invalid_registration_not_added_to_lobby(self):
        client = self.create_client()

        with self.assertRaises(ProtocolError):
            client.connect("127.0.0.1", self.port, "")

        self.assertEqual(
            self.server.get_lobby_info()["player_count"],
            0,
        )

    def test_lobby_capacity(self):
        for index in range(Lobby.MAX_PLAYERS):
            self.connect_client(f"Player{index + 1}")

        self.assertEqual(
            self.server.get_lobby_info()["player_count"],
            Lobby.MAX_PLAYERS,
        )

    def test_full_lobby_rejects_registration(self):
        for index in range(Lobby.MAX_PLAYERS):
            self.connect_client(f"Player{index + 1}")

        extra = self.create_client()

        with self.assertRaises(ProtocolError):
            extra.connect("127.0.0.1", self.port, "Extra")

        self.assertFalse(extra.is_connected())

        self.assertEqual(
            self.server.get_lobby_info()["player_count"],
            Lobby.MAX_PLAYERS,
        )

    # Lobby synchronization tests

    def test_initial_lobby_update(self):
        client = self.connect_client()

        message = self.receive_message(
            client,
            "lobby_update",
        )

        self.assertEqual(
            message["lobby"],
            self.server.get_lobby_info(),
        )

    def test_new_player_broadcasts_lobby_update(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first_update = self.receive_message(
            first,
            "lobby_update",
            lambda message: message["lobby"]["player_count"] == 2,
        )

        second_update = self.receive_message(
            second,
            "lobby_update",
            lambda message: message["lobby"]["player_count"] == 2,
        )

        self.assertEqual(first_update, second_update)

    def test_request_lobby_info(self):
        client = self.connect_client()

        # Consume initial registration update
        self.receive_message(client, "lobby_update")

        client.request_lobby_info()

        message = self.receive_message(
            client,
            "lobby_update",
        )

        self.assertEqual(
            message["lobby"],
            self.server.get_lobby_info(),
        )

    # Character selection tests

    def test_select_warrior(self):
        client = self.connect_client()
        client_id = client.get_client_id()

        client.select_class("Warrior")

        self.wait_for(
            lambda: (self.get_player_info(client_id)["player_class"] == "Warrior")
        )

    def test_select_mage(self):
        client = self.connect_client()
        client_id = client.get_client_id()

        client.select_class("Mage")

        self.wait_for(
            lambda: (self.get_player_info(client_id)["player_class"] == "Mage")
        )

    def test_invalid_class_does_not_disconnect(self):
        client = self.connect_client()

        client.select_class("Goblin")

        message = self.receive_message(client, "error")

        self.assertEqual(
            message["message"],
            "Invalid player class!",
        )

        self.assertTrue(client.is_connected())

        self.assertIsNone(self.get_player_info(client.get_client_id())["player_class"])

    def test_class_selection_broadcast(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first.select_class("Warrior")

        def class_selected(message):
            return any(
                player["player_id"] == first.get_client_id()
                and player["player_class"] == "Warrior"
                for player in message["lobby"]["players"]
            )

        first_update = self.receive_message(
            first,
            "lobby_update",
            class_selected,
        )

        second_update = self.receive_message(
            second,
            "lobby_update",
            class_selected,
        )

        self.assertEqual(first_update, second_update)

    def test_class_selection_impersonation(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first.send(
            {
                "type": "select_class",
                "player_id": second.get_client_id(),
                "player_class": "Mage",
            }
        )

        self.wait_for(
            lambda: (
                self.get_player_info(first.get_client_id())["player_class"] == "Mage"
            )
        )

        self.assertIsNone(self.get_player_info(second.get_client_id())["player_class"])

    # Ready status tests

    def test_set_ready(self):
        client = self.connect_client()

        self.ready_client(client, "Warrior")

        self.assertTrue(self.get_player_info(client.get_client_id())["ready"])

    def test_set_unready(self):
        client = self.connect_client()
        client_id = client.get_client_id()

        self.ready_client(client, "Warrior")

        client.set_ready(False)

        self.wait_for(lambda: not self.get_player_info(client_id)["ready"])

    def test_ready_without_class(self):
        client = self.connect_client()

        client.set_ready(True)

        message = self.receive_message(client, "error")

        self.assertEqual(
            message["message"],
            "Player must select a class before becoming ready!",
        )

        self.assertTrue(client.is_connected())

    def test_invalid_ready_status(self):
        client = self.connect_client()

        client.select_class("Warrior")
        client.set_ready("True")

        message = self.receive_message(client, "error")

        self.assertEqual(
            message["message"],
            "Invalid ready status!",
        )

        self.assertTrue(client.is_connected())

    def test_ready_status_impersonation(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first.select_class("Warrior")
        second.select_class("Mage")

        first.send(
            {
                "type": "set_ready",
                "player_id": second.get_client_id(),
                "ready": True,
            }
        )

        self.wait_for(lambda: self.get_player_info(first.get_client_id())["ready"])

        self.assertFalse(self.get_player_info(second.get_client_id())["ready"])

    def test_class_change_resets_ready(self):
        client = self.connect_client()
        client_id = client.get_client_id()

        self.ready_client(client, "Warrior")

        client.select_class("Mage")

        self.wait_for(
            lambda: (self.get_player_info(client_id)["player_class"] == "Mage")
        )

        self.assertFalse(self.get_player_info(client_id)["ready"])

    def test_all_players_ready_broadcast(self):
        first, second = self.prepare_lobby()

        first_update = self.receive_message(
            first,
            "lobby_update",
            lambda message: message["lobby"]["can_start_game"],
        )

        second_update = self.receive_message(
            second,
            "lobby_update",
            lambda message: message["lobby"]["can_start_game"],
        )

        self.assertEqual(first_update, second_update)

    # Game start tests

    def test_host_starts_game(self):
        first, second = self.prepare_lobby()

        first.start_game()

        self.wait_for(lambda: self.server.get_lobby_info()["game_started"])

        self.assertTrue(first.is_connected())
        self.assertTrue(second.is_connected())

    def test_nonhost_cannot_start_game(self):
        first, second = self.prepare_lobby()

        second.start_game()

        message = self.receive_message(second, "error")

        self.assertEqual(
            message["message"],
            "Only the host can start the game!",
        )

        self.assertFalse(self.server.get_lobby_info()["game_started"])

        self.assertTrue(second.is_connected())

    def test_host_cannot_start_unready_lobby(self):
        first = self.connect_client("Tony")
        self.connect_client("Alex")

        first.start_game()

        message = self.receive_message(first, "error")

        self.assertEqual(
            message["message"],
            "Lobby is not ready to start!",
        )

        self.assertTrue(first.is_connected())

    def test_host_cannot_start_single_player_game(self):
        client = self.connect_client()

        self.ready_client(client, "Warrior")

        client.start_game()

        message = self.receive_message(client, "error")

        self.assertEqual(
            message["message"],
            "Lobby is not ready to start!",
        )

    def test_game_started_broadcast(self):
        first, second = self.prepare_lobby()

        first.start_game()

        first_message = self.receive_message(
            first,
            "game_started",
        )

        second_message = self.receive_message(
            second,
            "game_started",
        )

        self.assertEqual(first_message, second_message)

        self.assertTrue(first_message["lobby"]["game_started"])

    def test_cannot_start_game_twice(self):
        first, second = self.prepare_lobby()

        first.start_game()

        self.receive_message(first, "game_started")

        first.start_game()

        message = self.receive_message(first, "error")

        self.assertEqual(
            message["message"],
            "Game has already started!",
        )

        self.assertTrue(first.is_connected())

    def test_cannot_join_started_game(self):
        first, second = self.prepare_lobby()

        first.start_game()

        self.receive_message(first, "game_started")

        third = self.create_client()

        with self.assertRaises(ProtocolError):
            third.connect("127.0.0.1", self.port, "Chris")

        self.assertFalse(third.is_connected())

        self.assertEqual(
            self.server.get_lobby_info()["player_count"],
            2,
        )

    def test_cannot_change_class_after_start(self):
        first, second = self.prepare_lobby()

        first.start_game()

        self.receive_message(first, "game_started")

        first.select_class("Mage")

        message = self.receive_message(first, "error")

        self.assertEqual(
            message["message"],
            "Game has already started!",
        )

        self.assertEqual(
            self.get_player_info(first.get_client_id())["player_class"],
            "Warrior",
        )

    def test_cannot_change_ready_after_start(self):
        first, second = self.prepare_lobby()

        first.start_game()

        self.receive_message(first, "game_started")

        second.set_ready(False)

        message = self.receive_message(second, "error")

        self.assertEqual(
            message["message"],
            "Game has already started!",
        )

        self.assertTrue(self.get_player_info(second.get_client_id())["ready"])

    # Disconnection tests

    def test_disconnected_client_removed_from_lobby(self):
        client = self.connect_client()

        client.disconnect()

        self.wait_for(lambda: (self.server.get_lobby_info()["player_count"] == 0))

        self.assertIsNone(self.server.get_lobby_info()["host_id"])

    def test_host_disconnect_reassigns_host(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first.disconnect()

        self.wait_for(
            lambda: (self.server.get_lobby_info()["host_id"] == second.get_client_id())
        )

        self.assertTrue(second.is_connected())

    def test_disconnect_broadcasts_lobby_update(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first.disconnect()

        message = self.receive_message(
            second,
            "lobby_update",
            lambda message: message["lobby"]["player_count"] == 1,
        )

        self.assertEqual(
            message["lobby"]["host_id"],
            second.get_client_id(),
        )

    def test_player_can_join_after_disconnect(self):
        clients = [
            self.connect_client(f"Player{index + 1}")
            for index in range(Lobby.MAX_PLAYERS)
        ]

        clients[-1].disconnect()

        self.wait_for(
            lambda: (
                self.server.get_lobby_info()["player_count"] == Lobby.MAX_PLAYERS - 1
            )
        )

        replacement = self.connect_client("Replacement")

        self.assertTrue(replacement.is_connected())

        self.assertEqual(
            self.server.get_lobby_info()["player_count"],
            Lobby.MAX_PLAYERS,
        )

    def test_server_shutdown_clears_lobby(self):
        self.connect_client("Tony")
        self.connect_client("Alex")

        self.server.stop()

        self.assertEqual(
            self.server.get_lobby_info()["player_count"],
            0,
        )

        self.assertIsNone(self.server.get_lobby_info()["host_id"])

    # Chat compatibility tests

    def test_chat_inside_lobby(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first.send_chat_message("Ready to play?")

        expected = {
            "type": "chat",
            "sender": first.get_client_id(),
            "sender_name": "Tony",
            "message": "Ready to play?",
        }

        self.assertEqual(
            self.receive_message(first, "chat"),
            expected,
        )

        self.assertEqual(
            self.receive_message(second, "chat"),
            expected,
        )

    def test_chat_after_game_start(self):
        first, second = self.prepare_lobby()

        first.start_game()

        self.receive_message(first, "game_started")
        self.receive_message(second, "game_started")

        second.send_chat_message("Let's go!")

        message = self.receive_message(first, "chat")

        self.assertEqual(message["message"], "Let's go!")
        self.assertEqual(message["sender_name"], "Alex")


if __name__ == "__main__":
    unittest.main()
