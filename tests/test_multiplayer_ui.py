"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: test_multiplayer_ui.py
Purpose: Tests multiplayer menus and application integration.
"""

# Imports
import io
import socket
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from main import main
from multiplayer import Session
from ui import DungeonUI, MultiplayerUI


class TestMultiplayerUI(unittest.TestCase):

    def test_menu_has_host_join_and_return_commands(self):
        menu = DungeonUI().render_multiplayer_menu()
        self.assertIn("create [port]", menu)
        self.assertIn("join <server IP> [port]", menu)
        self.assertIn("return", menu)

    def test_render_lobby_contains_name_class_and_host(self):
        session = Session()
        self.addCleanup(session.leave)
        session.host_game("Tony", port=0, host="127.0.0.1")
        output = MultiplayerUI().render_lobby(session)
        self.assertIn("Tony (1) [HOST / YOU]", output)
        self.assertIn("Players: 1/4", output)
        self.assertIn("Not selected", output)
        self.assertIn("NOT READY", output)
        self.assertIn("start -", output)

    def test_main_can_return_to_single_player(self):
        with patch(
            "builtins.input",
            side_effect=["multiplayer", "return", "init map 5 5", "quit"],
        ), redirect_stdout(io.StringIO()) as output:
            main()
        self.assertIn("MULTIPLAYER", output.getvalue())
        self.assertIn("ok:", output.getvalue())
        self.assertIn("Thank you for playing!", output.getvalue())

    def test_multiplayer_quit_exits_main(self):
        with patch(
            "builtins.input", side_effect=["multiplayer", "quit"]
        ), redirect_stdout(io.StringIO()) as output:
            main()
        self.assertIn("Thank you for playing!", output.getvalue())

    def test_eof_in_multiplayer_menu_exits_cleanly(self):
        with patch(
            "builtins.input", side_effect=["multiplayer", EOFError]
        ), redirect_stdout(io.StringIO()) as output:
            main()
        self.assertIn("Thank you for playing!", output.getvalue())

    def test_bad_port_displays_error_and_returns(self):
        with patch(
            "builtins.input", side_effect=["create abc", "return"]
        ), redirect_stdout(io.StringIO()) as output:
            self.assertFalse(MultiplayerUI().run())
        self.assertIn("Port must be an integer", output.getvalue())

    def test_join_and_leave_with_real_server(self):
        host = Session()
        self.addCleanup(host.leave)
        host.host_game("Tony", port=0, host="127.0.0.1")
        port = host.get_address()[1]
        with patch(
            "builtins.input",
            side_effect=[
                f"join 127.0.0.1 {port}",
                "Alex",
                "class mage",
                "ready",
                "chat Hello Tony!",
                "leave",
                "return",
            ],
        ), redirect_stdout(io.StringIO()) as output:
            self.assertFalse(MultiplayerUI().run())
        self.assertIn("Alex (2)", output.getvalue())
        self.assertIn("Left multiplayer lobby.", output.getvalue())
        self.assertTrue(host.is_connected())

    def test_host_and_quit_releases_local_port(self):
        # Choose an available port for the UI (port 0 is internal-only).
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        with patch(
            "builtins.input",
            side_effect=["multiplayer", f"create {port}", "Tony", "quit"],
        ), redirect_stdout(io.StringIO()) as output:
            main()
        self.assertIn("Tony (1) [HOST / YOU]", output.getvalue())
        self.assertIn("Thank you for playing!", output.getvalue())
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.settimeout(0.5)
            self.assertNotEqual(probe.connect_ex(("127.0.0.1", port)), 0)


if __name__ == "__main__":
    unittest.main()
