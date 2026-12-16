"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 16, 2026
Filename: test_multiplayer_server.py
Purpose: Utilizes unittest to test different multiplayer server functions and use cases.
"""

# Imports
import socket
import threading
import time
import unittest
from multiplayer import send_message, receive_message
from multiplayer.server import Server


class TestMultiplayerServer(unittest.TestCase):
    def setUp(self):
        self.server = Server(host="127.0.0.1", port=0)
        self.sockets = []
        self.errors = []
        self.thread = threading.Thread(target=self.run_server, daemon=True)
        self.addCleanup(self.cleanup_server)
        self.thread.start()
        self.wait_for(self.server.is_running)
        # Read the bound ephemeral port; no public getter exists yet.
        self.port = self.server._Server__server_socket.getsockname()[1]

    def run_server(self):
        try:
            self.server.start()
        except Exception as error:
            self.errors.append(error)

    def cleanup_server(self):
        self.server.stop()
        for sock in self.sockets:
            sock.close()
        self.thread.join(3)
        self.assertFalse(self.thread.is_alive())
        self.assertEqual(self.errors, [])

    def wait_for(self, condition):
        deadline = time.monotonic() + 2
        while not condition():
            if time.monotonic() >= deadline:
                self.fail("Timed out waiting for server state")
            time.sleep(0.01)

    def connect(self):
        sock = socket.create_connection(("127.0.0.1", self.port), timeout=2)
        self.sockets.append(sock)
        return sock

    def register(self, name="Tony"):
        sock = self.connect()
        send_message(sock, {"type": "register", "client_name": name})
        reply = receive_message(sock)
        self.assertEqual(reply["type"], "connected")
        self.assertEqual(reply["client_name"], name.strip())
        return sock, reply["client_id"]

    def assert_no_message(self, sock):
        sock.settimeout(0.15)
        try:
            with self.assertRaises(socket.timeout):
                receive_message(sock)
        finally:
            sock.settimeout(2)

    def reject(self, message):
        sock = self.connect()
        send_message(sock, message)
        self.assertIsNone(receive_message(sock))
        self.wait_for(lambda: not self.server.get_connected_clients())
        self.assertTrue(self.server.is_running())

    def test_startup(self):
        self.assertTrue(self.server.is_running())

    def test_registration(self):
        _, client_id = self.register()
        self.assertEqual(client_id, 1)
        self.assertEqual(self.server.get_connected_clients(), (1,))

    def test_multiple_clients(self):
        _, first = self.register()
        _, second = self.register("Alex")
        self.assertEqual((first, second), (1, 2))

    def test_name_boundaries(self):
        self.register("A")
        self.register("A" * 12)

    def test_trim_name(self):
        self.register("  Tony  ")

    def test_empty_name(self):
        self.reject({"type": "register", "client_name": "   "})

    def test_long_name(self):
        self.reject({"type": "register", "client_name": "A" * 13})

    def test_invalid_name_type(self):
        self.reject({"type": "register", "client_name": 123})

    def test_invalid_name_characters(self):
        self.reject({"type": "register", "client_name": "A\nB"})

    def test_registration_required(self):
        self.reject({"type": "chat", "message": "Hello"})

    def test_chat_broadcast(self):
        first, cid = self.register()
        second, _ = self.register("Alex")
        send_message(first, {"type": "chat", "message": "Hello"})
        expected = {
            "type": "chat",
            "sender": cid,
            "sender_name": "Tony",
            "message": "Hello",
        }
        self.assertEqual(receive_message(first), expected)
        self.assertEqual(receive_message(second), expected)

    def test_sender_impersonation(self):
        first, cid = self.register()
        second, other = self.register("Alex")
        send_message(
            first,
            {
                "type": "chat",
                "message": "Hello",
                "sender": other,
                "sender_name": "Alex",
            },
        )
        reply = receive_message(second)
        self.assertEqual((reply["sender"], reply["sender_name"]), (cid, "Tony"))

    def test_unregistered_client_excluded(self):
        first, _ = self.register()
        pending = self.connect()
        self.wait_for(lambda: len(self.server.get_connected_clients()) == 2)
        send_message(first, {"type": "chat", "message": "Hello"})
        self.assertEqual(receive_message(first)["message"], "Hello")
        self.assert_no_message(pending)

    def test_excluded_client(self):
        first, cid = self.register()
        second, _ = self.register("Alex")
        message = {"type": "notice", "message": "Hello"}
        self.server.broadcast(message, excluded_client_id=cid)
        self.assertEqual(receive_message(second), message)
        self.assert_no_message(first)

    def test_disconnect_notification(self):
        first, cid = self.register()
        second, other = self.register("Alex")
        first.shutdown(socket.SHUT_RDWR)
        first.close()
        self.assertEqual(
            receive_message(second),
            {
                "type": "disconnected",
                "client_id": cid,
                "client_name": "Tony",
                "message": "Tony (1) disconnected!",
            },
        )
        self.assertEqual(self.server.get_connected_clients(), (other,))
        self.assertTrue(self.server.is_running())

    def test_unknown_message(self):
        first, _ = self.register()
        send_message(first, {"type": "unknown"})
        self.assertIsNone(receive_message(first))
        self.wait_for(lambda: not self.server.get_connected_clients())

    def test_invalid_chat(self):
        first, _ = self.register()
        send_message(first, {"type": "chat", "message": 42})
        self.assertIsNone(receive_message(first))
        self.wait_for(lambda: not self.server.get_connected_clients())

    def test_shutdown(self):
        first, _ = self.register()
        second, _ = self.register("Alex")
        self.server.stop()
        self.assertIsNone(receive_message(first))
        self.assertIsNone(receive_message(second))
        self.assertFalse(self.server.is_running())
        self.assertEqual(self.server.get_connected_clients(), ())

    def test_concurrent_chat(self):
        first, cid = self.register()
        second, other = self.register("Alex")
        barrier = threading.Barrier(3)

        def send(sock, text):
            barrier.wait(timeout=2)
            send_message(sock, {"type": "chat", "message": text})

        threads = [
            threading.Thread(target=send, args=(first, "One")),
            threading.Thread(target=send, args=(second, "Two")),
        ]
        for thread in threads:
            thread.start()
        barrier.wait(timeout=2)
        for thread in threads:
            thread.join(2)
            self.assertFalse(thread.is_alive())
        for sock in (first, second):
            replies = [receive_message(sock), receive_message(sock)]
            self.assertEqual(
                {(r["sender"], r["message"]) for r in replies},
                {(cid, "One"), (other, "Two")},
            )


if __name__ == "__main__":
    unittest.main()
