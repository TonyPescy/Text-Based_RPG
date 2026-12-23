"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: test_multiplayer_client.py
Purpose: Utilizes unittest to test client functions and client-server communication.
"""

# Imports
import unittest
import threading
import time
from multiplayer import Client, Server, ProtocolError


class TestMultiplayerClient(unittest.TestCase):

    def setUp(self):
        # Start server on an available local port
        self.server = Server(host="127.0.0.1", port=0)

        self.server_thread = threading.Thread(
            target=self.server.start,
            daemon=True,
        )

        self.clients = []

        # Register cleanup before starting the server
        self.addCleanup(self.cleanup_connections)

        self.server_thread.start()

        self.wait_for(lambda: self.server.is_running())

        # Retrieve dynamically assigned port
        self.port = self.server._Server__server_socket.getsockname()[1]

    def receive_messages(
        self,
        client,
        count=1,
        timeout=3,
        message_type="chat",
    ):
        messages = []

        def messages_received():
            for message in client.get_received_messages():
                # Collect messages of the requested type
                if message.get("type") == message_type:
                    messages.append(message)

                # Ignore expected asynchronous lobby updates
                elif message.get("type") != "lobby_update":
                    self.fail(f"Unexpected message received: {message}")

            return len(messages) >= count

        self.wait_for(messages_received, timeout)

        return tuple(messages)

    def cleanup_connections(self):
        # Disconnect all created clients
        for client in self.clients:
            client.disconnect()

        # Stop server
        self.server.stop()

        if self.server_thread.ident is not None:
            self.server_thread.join(timeout=3)

            self.assertFalse(self.server_thread.is_alive())

    def wait_for(self, condition, timeout=3):
        # Wait for asynchronous operation to complete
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

        client.connect(
            "127.0.0.1",
            self.port,
            name,
        )

        return client

    # Initialization tests

    def test_client_initialization(self):
        client = self.create_client()

        self.assertFalse(client.is_connected())
        self.assertIsNone(client.get_client_id())
        self.assertIsNone(client.get_client_name())
        self.assertIsNone(client.get_display_name())
        self.assertEqual(client.get_received_messages(), ())

    # Connection tests

    def test_client_connection(self):
        client = self.connect_client()

        self.assertTrue(client.is_connected())
        self.assertEqual(client.get_client_id(), 1)
        self.assertEqual(client.get_client_name(), "Tony")
        self.assertEqual(client.get_display_name(), "Tony (1)")

        self.assertEqual(
            self.server.get_connected_clients(),
            (1,),
        )

    def test_multiple_client_connections(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")
        third = self.connect_client("Chris")

        self.assertEqual(first.get_client_id(), 1)
        self.assertEqual(second.get_client_id(), 2)
        self.assertEqual(third.get_client_id(), 3)

        self.assertEqual(
            self.server.get_connected_clients(),
            (1, 2, 3),
        )

    def test_client_name_trimmed(self):
        client = self.connect_client("  Tony  ")

        self.assertEqual(client.get_client_name(), "Tony")
        self.assertEqual(client.get_display_name(), "Tony (1)")

    def test_client_already_connected(self):
        client = self.connect_client()

        with self.assertRaisesRegex(
            ValueError,
            "Client is already connected!",
        ):
            client.connect(
                "127.0.0.1",
                self.port,
                "Alex",
            )

        self.assertTrue(client.is_connected())
        self.assertEqual(client.get_client_name(), "Tony")

    # Registration validation tests

    def test_duplicate_client_name(self):
        original = self.connect_client("Tony")
        duplicate = self.create_client()

        with self.assertRaises(ProtocolError):
            duplicate.connect(
                "127.0.0.1",
                self.port,
                "Tony",
            )

        self.assertFalse(duplicate.is_connected())
        self.assertIsNone(duplicate.get_client_id())
        self.assertIsNone(duplicate.get_client_name())

        self.assertTrue(original.is_connected())

        self.wait_for(lambda: self.server.get_connected_clients() == (1,))

    def test_case_insensitive_duplicate_name(self):
        original = self.connect_client("Tony")
        duplicate = self.create_client()

        with self.assertRaises(ProtocolError):
            duplicate.connect(
                "127.0.0.1",
                self.port,
                "TONY",
            )

        self.assertFalse(duplicate.is_connected())
        self.assertTrue(original.is_connected())

    def test_invalid_client_names(self):
        invalid_names = (
            "",
            "   ",
            "A" * 13,
            "Tony\nAlex",
            123,
            None,
        )

        for name in invalid_names:
            with self.subTest(name=name):
                client = self.create_client()

                with self.assertRaises(ProtocolError):
                    client.connect(
                        "127.0.0.1",
                        self.port,
                        name,
                    )

                self.assertFalse(client.is_connected())
                self.assertIsNone(client.get_client_id())
                self.assertIsNone(client.get_client_name())

                self.wait_for(lambda: not self.server.get_connected_clients())

    def test_retry_after_failed_registration(self):
        self.connect_client("Tony")
        client = self.create_client()

        # Attempt duplicate registration
        with self.assertRaises(ProtocolError):
            client.connect(
                "127.0.0.1",
                self.port,
                "Tony",
            )

        # Retry with a valid nickname
        client.connect(
            "127.0.0.1",
            self.port,
            "Alex",
        )

        self.assertTrue(client.is_connected())
        self.assertEqual(client.get_client_name(), "Alex")

    # Chat tests

    def test_send_chat_message(self):
        client = self.connect_client()

        client.send_chat_message("Hello!")

        messages = self.receive_messages(client)

        self.assertEqual(
            messages,
            (
                {
                    "type": "chat",
                    "sender": client.get_client_id(),
                    "sender_name": "Tony",
                    "message": "Hello!",
                },
            ),
        )

    def test_chat_between_clients(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first.send_chat_message("Hello Alex!")

        expected = {
            "type": "chat",
            "sender": first.get_client_id(),
            "sender_name": "Tony",
            "message": "Hello Alex!",
        }

        self.assertEqual(
            self.receive_messages(first),
            (expected,),
        )

        self.assertEqual(
            self.receive_messages(second),
            (expected,),
        )

    def test_chat_from_multiple_clients(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first.send_chat_message("Hello Alex!")

        first_messages = self.receive_messages(first)
        second_messages = self.receive_messages(second)

        self.assertEqual(first_messages, second_messages)
        self.assertEqual(first_messages[0]["sender_name"], "Tony")

        second.send_chat_message("Hello Tony!")

        first_messages = self.receive_messages(first)
        second_messages = self.receive_messages(second)

        self.assertEqual(first_messages, second_messages)
        self.assertEqual(first_messages[0]["sender_name"], "Alex")

    def test_multiple_chat_messages(self):
        client = self.connect_client()

        expected = [
            "Message 1",
            "Message 2",
            "Message 3",
        ]

        for message in expected:
            client.send_chat_message(message)

        messages = self.receive_messages(client, count=3)

        self.assertEqual(
            [message["message"] for message in messages],
            expected,
        )

    def test_invalid_chat_message(self):
        client = self.connect_client()
        self.receive_messages(client, message_type="lobby_update")

        for message in (123, None, [], {}):
            with self.subTest(message=message):
                with self.assertRaisesRegex(
                    ValueError,
                    "Invalid chat message!",
                ):
                    client.send_chat_message(message)

        self.assertTrue(client.is_connected())
        self.assertEqual(client.get_received_messages(), ())

    def test_sender_impersonation(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        # Attempt to impersonate another client
        first.send(
            {
                "type": "chat",
                "sender": second.get_client_id(),
                "sender_name": "Alex",
                "message": "Fake message!",
            }
        )

        messages = self.receive_messages(second)

        self.assertEqual(
            messages[0]["sender"],
            first.get_client_id(),
        )

        self.assertEqual(
            messages[0]["sender_name"],
            "Tony",
        )

    # Message queue tests

    def test_received_messages_queue_empty(self):
        client = self.connect_client()
        self.receive_messages(
            client,
            message_type="lobby_update",
        )

        self.assertEqual(
            client.get_received_messages(),
            (),
        )

    def test_received_messages_queue_cleared(self):
        client = self.connect_client()

        client.send_chat_message("Hello!")

        messages = self.receive_messages(client)

        self.assertEqual(len(messages), 1)

        # Retrieved messages should no longer be queued
        self.assertEqual(
            client.get_received_messages(),
            (),
        )

    def test_received_messages_queue_order(self):
        client = self.connect_client()

        for index in range(10):
            client.send_chat_message(str(index))

        messages = self.receive_messages(client, count=10)

        self.assertEqual(
            [message["message"] for message in messages],
            [str(index) for index in range(10)],
        )

    # Disconnection tests

    def test_client_disconnect(self):
        client = self.connect_client()

        client.disconnect()

        self.assertFalse(client.is_connected())
        self.assertIsNone(client.get_client_id())
        self.assertIsNone(client.get_client_name())
        self.assertIsNone(client.get_display_name())

        self.wait_for(lambda: not self.server.get_connected_clients())

    def test_disconnect_unconnected_client(self):
        client = self.create_client()

        client.disconnect()

        self.assertFalse(client.is_connected())

    def test_multiple_disconnect_calls(self):
        client = self.connect_client()

        client.disconnect()
        client.disconnect()

        self.assertFalse(client.is_connected())

    def test_disconnect_notification(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        first_id = first.get_client_id()

        first.disconnect()

        messages = self.receive_messages(second, message_type="disconnected")

        self.assertEqual(
            messages,
            (
                {
                    "type": "disconnected",
                    "client_id": first_id,
                    "client_name": "Tony",
                    "message": f"Tony ({first_id}) disconnected!",
                },
            ),
        )

        self.assertTrue(second.is_connected())

    def test_send_while_disconnected(self):
        client = self.create_client()

        with self.assertRaisesRegex(
            ValueError,
            "Client is not connected!",
        ):
            client.send_chat_message("Hello!")

    def test_send_after_disconnect(self):
        client = self.connect_client()

        client.disconnect()

        with self.assertRaisesRegex(
            ValueError,
            "Client is not connected!",
        ):
            client.send_chat_message("Hello!")

    def test_reconnect_client(self):
        client = self.connect_client("Tony")

        original_id = client.get_client_id()

        client.disconnect()

        self.wait_for(lambda: not self.server.get_connected_clients())

        client.connect(
            "127.0.0.1",
            self.port,
            "Tony",
        )

        self.assertTrue(client.is_connected())
        self.assertEqual(client.get_client_name(), "Tony")
        self.assertGreater(client.get_client_id(), original_id)

        # Ensure reconnected client can communicate
        client.send_chat_message("Reconnected!")

        messages = self.receive_messages(client)

        self.assertEqual(
            messages[0]["message"],
            "Reconnected!",
        )

    def test_server_shutdown_disconnects_client(self):
        client = self.connect_client()

        self.server.stop()

        self.wait_for(lambda: not client.is_connected())

        self.assertIsNone(client.get_client_id())
        self.assertIsNone(client.get_client_name())

    def test_server_shutdown_disconnects_multiple_clients(self):
        first = self.connect_client("Tony")
        second = self.connect_client("Alex")

        self.server.stop()

        self.wait_for(lambda: (not first.is_connected() and not second.is_connected()))

        self.assertEqual(
            self.server.get_connected_clients(),
            (),
        )


if __name__ == "__main__":
    unittest.main()
