"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 14, 2026
Filename: test_message_protocol.py
Purpose: Utilizes unittest to test different message protocol functions.
"""

# Imports
import socket
import unittest
from multiplayer import (
    send_message,
    receive_message,
    ProtocolError,
)


class TestMessageProtocol(unittest.TestCase):

    # Helper functions
    def setUp(self):
        self.sender, self.receiver = socket.socketpair()

    def tearDown(self):
        self.sender.close()
        self.receiver.close()

    # Tests
    def test_send_and_receive_message(self):
        message = {
            "type": "chat",
            "sender": "Tony",
            "message": "Hello dungeon!",
        }

        send_message(self.sender, message)

        self.assertEqual(receive_message(self.receiver), message)

    def test_multiple_messages(self):
        messages = [
            {"type": "chat", "message": "First"},
            {"type": "chat", "message": "Second"},
            {"type": "chat", "message": "Third"},
        ]

        for message in messages:
            send_message(self.sender, message)

        for message in messages:
            self.assertEqual(receive_message(self.receiver), message)

    def test_invalid_message_type(self):
        with self.assertRaises(ProtocolError):
            send_message(self.sender, "Not a dictionary")

    def test_connection_closed(self):
        self.sender.close()

        self.assertIsNone(receive_message(self.receiver))

    def test_malformed_json(self):
        import struct

        payload = b"{invalid json"

        self.sender.sendall(struct.pack("!I", len(payload)) + payload)

        with self.assertRaises(ProtocolError):
            receive_message(self.receiver)

    def test_invalid_message_length(self):
        import struct

        self.sender.sendall(struct.pack("!I", 0))

        with self.assertRaises(ProtocolError):
            receive_message(self.receiver)


if __name__ == "__main__":
    unittest.main()
