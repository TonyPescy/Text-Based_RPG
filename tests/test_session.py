"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: test_session.py
Purpose: Tests session lifecycle and lobby synchronization.
"""

# Imports
import socket
import time
import unittest
from multiplayer import Session, ProtocolError


class TestSession(unittest.TestCase):

    def setUp(self):
        self.host = self.make_session()

    def make_session(self):
        session = Session()
        self.addCleanup(session.leave)
        return session

    def host_lobby(self):
        self.host.host_game("Tony", port=0, host="127.0.0.1")
        return self.host.get_address()[1]

    def join_lobby(self, name="Alex"):
        guest = self.make_session()
        guest.join_game("127.0.0.1", self.host.get_address()[1], name)
        return guest

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for session update!")

    def test_host_receives_initial_lobby(self):
        port = self.host_lobby()
        self.assertTrue(self.host.is_connected())
        self.assertTrue(self.host.is_hosting())
        self.assertGreater(port, 0)
        self.assertEqual(self.host.get_client_id(), 1)
        self.assertEqual(self.host.get_display_name(), "Tony (1)")
        self.assertEqual(self.host.get_lobby_info()["host_id"], 1)
        self.assertEqual(self.host.get_lobby_info()["player_count"], 1)

    def test_join_updates_both_lobbies(self):
        self.host_lobby()
        guest = self.join_lobby()
        self.assertFalse(guest.is_hosting())
        self.assertEqual(guest.get_client_id(), 2)
        self.wait_for(
            self.host, lambda: self.host.get_lobby_info()["player_count"] == 2
        )
        self.assertEqual(self.host.get_lobby_info(), guest.get_lobby_info())

    def test_lobby_snapshot_cannot_mutate_session(self):
        self.host_lobby()
        snapshot = self.host.get_lobby_info()
        snapshot["players"][0]["player_name"] = "Changed"
        self.assertEqual(
            self.host.get_lobby_info()["players"][0]["player_name"], "Tony"
        )

    def test_class_ready_and_start_synchronize(self):
        self.host_lobby()
        guest = self.join_lobby()
        self.host.select_class("Warrior")
        self.host.set_ready(True)
        guest.select_class("Mage")
        guest.set_ready(True)
        for session in (self.host, guest):
            self.wait_for(session, lambda: session.get_lobby_info()["can_start_game"])
        guest.start_game()
        self.wait_for(
            guest,
            lambda: any("Only the host" in msg for msg in guest.get_messages()),
        )
        self.assertFalse(guest.get_lobby_info()["game_started"])
        self.host.start_game()
        for session in (self.host, guest):
            self.wait_for(session, lambda: session.get_lobby_info()["game_started"])
            self.wait_for(
                session,
                lambda: "The host started the game!" in session.get_messages(),
            )

    def test_ready_without_class_reports_error(self):
        self.host_lobby()
        self.host.set_ready(True)
        self.wait_for(
            self.host,
            lambda: any("select a class" in msg for msg in self.host.get_messages()),
        )
        self.assertTrue(self.host.is_connected())
        self.assertFalse(self.host.get_lobby_info()["players"][0]["ready"])

    def test_chat_contains_sender_name_and_id(self):
        self.host_lobby()
        guest = self.join_lobby()
        guest.send_chat_message("Hello Tony!")
        for session in (self.host, guest):
            self.wait_for(
                session, lambda: "Alex (2): Hello Tony!" in session.get_messages()
            )

    def test_chat_removes_terminal_control_characters(self):
        self.host_lobby()
        self.host.send_chat_message("Hello\x1b[2J")
        self.wait_for(self.host, lambda: bool(self.host.get_messages()))
        self.assertNotIn("\x1b", self.host.get_messages()[-1])

    def test_duplicate_name_rejected_and_session_can_retry(self):
        port = self.host_lobby()
        guest = self.make_session()
        with self.assertRaises(ProtocolError):
            guest.join_game("127.0.0.1", port, "TONY")
        self.assertFalse(guest.is_connected())
        self.assertIsNone(guest.get_address())
        guest.join_game("127.0.0.1", port, "Alex")
        self.assertTrue(guest.is_connected())

    def test_guest_leave_keeps_host_running(self):
        self.host_lobby()
        guest = self.join_lobby()
        guest.leave()
        self.wait_for(
            self.host, lambda: self.host.get_lobby_info()["player_count"] == 1
        )
        self.assertTrue(self.host.is_connected())
        self.assertIn("Alex (2) disconnected!", self.host.get_messages())
        self.assertTrue(self.join_lobby("NewGuest").is_connected())

    def test_host_leave_disconnects_guest_and_clears_state(self):
        self.host_lobby()
        guest = self.join_lobby()
        self.host.leave()
        self.wait_for(guest, lambda: not guest.is_connected())
        self.assertFalse(self.host.is_hosting())
        self.assertIsNone(self.host.get_lobby_info())
        self.assertEqual(self.host.get_messages(), ())
        self.assertIsNone(self.host.get_address())

    def test_host_can_create_a_new_lobby_after_leaving(self):
        self.host_lobby()
        self.host.leave()
        self.host_lobby()
        self.assertEqual(self.host.get_client_id(), 1)
        self.assertEqual(self.host.get_lobby_info()["player_count"], 1)

    def test_invalid_names_and_ports(self):
        for port in (-1, 65536, True, "5000"):
            with self.subTest(port=port), self.assertRaises(ValueError):
                self.host.host_game("Tony", port)
        for name in ("", " ", "A" * 13, "A\x1b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.host.host_game(name, 0)
        with self.assertRaises(ValueError):
            self.host.join_game("127.0.0.1", 0, "Tony")
        self.assertFalse(self.host.is_hosting())

    def test_second_connection_requires_leave(self):
        port = self.host_lobby()
        with self.assertRaises(ValueError):
            self.host.host_game("Other", 0)
        with self.assertRaises(ValueError):
            self.host.join_game("127.0.0.1", port, "Other")
        self.assertTrue(self.host.is_connected())

    def test_occupied_port_reports_failure_and_cleans_session(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            with self.assertRaises(OSError):
                self.host.host_game("Tony", port, "127.0.0.1")
        self.assertFalse(self.host.is_hosting())
        self.assertFalse(self.host.is_connected())
        self.host_lobby()

    def test_leave_without_connection_is_safe(self):
        self.host.leave()
        self.host.leave()
        self.assertFalse(self.host.is_connected())


if __name__ == "__main__":
    unittest.main()
