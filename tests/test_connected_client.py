"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 16, 2026
Filename: test_connected_client.py
Purpose: Utilizes unittest to test connected client functions.
"""

# Imports
import socket
import unittest
from multiplayer import ConnectedClient


class TestConnectedClient(unittest.TestCase):
    def setUp(self):
        self.sock = socket.socket()
        self.addCleanup(self.sock.close)
        self.client = ConnectedClient(1, self.sock)

    def test_client_id(self):
        self.assertEqual(self.client.get_client_id(), 1)

    def test_client_socket(self):
        self.assertIs(self.client.get_client_socket(), self.sock)

    def test_default_name(self):
        self.assertIsNone(self.client.get_client_name())

    def test_default_class(self):
        self.assertIsNone(self.client.get_player_class())

    def test_set_name(self):
        self.client.set_client_name("Tony")
        self.assertEqual(self.client.get_client_name(), "Tony")

    def test_set_class(self):
        for name in ("Warrior", "Mage"):
            self.client.set_player_class(name)
            self.assertEqual(self.client.get_player_class(), name)

    def test_display_name(self):
        self.client.set_client_name("Tony")
        self.assertEqual(self.client.get_display_name(), "Tony (1)")

    def test_unregistered_display_name(self):
        self.assertEqual(self.client.get_display_name(), "Unregistered Client (1)")

    def test_registration_status(self):
        self.assertFalse(self.client.is_registered())
        self.client.set_client_name("Tony")
        self.assertTrue(self.client.is_registered())


if __name__ == "__main__":
    unittest.main()
