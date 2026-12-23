"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 23, 2026
Filename: test_multiplayer_auto_refresh.py
Purpose: Utilizes unittest to test auto dashboard updates during keyboard input for multiplayer
"""

# Imports
import io
import sys
import time
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from multiplayer import Session
from ui import MultiplayerUI, LiveTerminalInput


class TestLiveRefresh(unittest.TestCase):

    def setUp(self):
        self.ui = MultiplayerUI()
        self.session = Mock()
        self.session.is_connected.return_value = True
        self.session.get_game_snapshot.return_value = None
        self.session.poll_messages.return_value = 0
        self.ui._MultiplayerUI__session = self.session

    def read_command(self, keys, updates, snapshot=None, notice=""):
        self.session.poll_messages.side_effect = updates
        self.session.get_game_snapshot.return_value = snapshot
        with (
            patch("ui.multiplayer_ui.is_interactive_terminal", return_value=True),
            patch("ui.multiplayer_ui.clear_interactive_screen") as clear,
            patch("ui.multiplayer_ui.LiveTerminalInput") as terminal,
            redirect_stdout(io.StringIO()) as output,
        ):
            keyboard = terminal.return_value.__enter__.return_value
            keyboard.read_key.side_effect = keys
            result = self.ui._MultiplayerUI__read_session_input(
                "lobby> ", lambda: "UPDATED DASHBOARD", ("lobby",), notice
            )
            self.assertTrue(terminal.return_value.__exit__.called)
        return result, output.getvalue(), clear.call_count, keyboard.read_key.call_count

    def test_idle_keyboard_does_not_need_enter_to_redraw(self):
        result, output, redraws, _ = self.read_command([None, None, "\n"], [0, 1, 0])
        self.assertEqual(result, "")
        self.assertIn("UPDATED DASHBOARD", output)
        self.assertEqual(redraws, 1)

    def test_redraw_restores_partially_typed_command(self):
        result, output, redraws, _ = self.read_command(
            ["c", "h", "a", "t", " ", "h", "i", "\n"],
            [0, 0, 0, 0, 0, 0, 1, 0],
        )
        self.assertEqual(result, "chat hi")
        self.assertIn("UPDATED DASHBOARD\nlobby> chat h", output)
        self.assertEqual(redraws, 1)

    def test_many_queued_messages_are_drawn_once(self):
        result, _, redraws, _ = self.read_command(["\n"], [10])
        self.assertEqual(result, "")
        self.assertEqual(redraws, 1)

    def test_idle_poll_without_updates_does_not_redraw(self):
        _, output, redraws, _ = self.read_command(
            [None, None, None, "\n"], [0, 0, 0, 0]
        )
        self.assertNotIn("UPDATED DASHBOARD", output)
        self.assertEqual(redraws, 0)

    def test_notice_preserved_during_redraw(self):
        _, output, _, _ = self.read_command(
            ["\n"], [1], notice="Error: Invalid command!"
        )
        self.assertIn("Error: Invalid command!\nlobby> ", output)

    def test_backspace_after_refresh(self):
        result, output, redraws, _ = self.read_command(
            ["a", "b", "\x08", "c", "\r"], [0, 0, 1, 0, 0]
        )
        self.assertEqual(result, "ac")
        self.assertIn("lobby> ab", output)
        self.assertIn("lobby> a", output)
        self.assertEqual(redraws, 2)

    def test_clear_line_with_control_u(self):
        result, _, _, _ = self.read_command(["a", "\x15", "b", "\r"], [0, 0, 0, 0])
        self.assertEqual(result, "b")

    def test_game_start_interrupts_unfinished_lobby_input(self):
        result, _, redraws, key_reads = self.read_command(
            ["c"],
            [0, 1],
            snapshot={"run_id": 1, "floor_number": 1, "game_over": False},
        )
        self.assertIsNone(result)
        self.assertEqual(key_reads, 1)
        self.assertEqual(redraws, 0)

    def test_disconnect_interrupts_idle_input(self):
        self.session.is_connected.return_value = False
        result, _, redraws, key_reads = self.read_command([], [0])
        self.assertIsNone(result)
        self.assertEqual(redraws, 0)
        self.assertEqual(key_reads, 0)

    def test_screen_context_distinguishes_runs_floors_and_game_over(self):
        context = self.ui._MultiplayerUI__get_screen_context
        initial = {"game_over": False, "run_id": 1, "floor_number": 1}
        for updated in (
            None,
            dict(initial, game_over=True),
            dict(initial, run_id=2),
            dict(initial, floor_number=2),
        ):
            self.assertNotEqual(context(initial), context(updated))

        # Ordinary turn revisions do not discard unfinished input
        self.assertEqual(context(initial), context(dict(initial, revision=8)))

    def test_redirected_input_uses_original_input(self):
        with (
            patch("ui.multiplayer_ui.is_interactive_terminal", return_value=False),
            patch("ui.multiplayer_ui.LiveTerminalInput") as terminal,
            patch("builtins.input", return_value="ready") as read,
        ):
            result = self.ui._MultiplayerUI__read_session_input(
                "lobby> ", lambda: "", ("lobby",), ""
            )
        self.assertEqual(result, "ready")
        read.assert_called_once_with()
        terminal.assert_not_called()

    def test_interrupt_and_eof_close_terminal_input(self):
        for key, exception in (
            ("\x03", KeyboardInterrupt),
            ("\x04", EOFError),
            ("\x1a", EOFError),
        ):
            with (
                self.subTest(key=key),
                patch("ui.multiplayer_ui.is_interactive_terminal", return_value=True),
                patch("ui.multiplayer_ui.LiveTerminalInput") as terminal,
                redirect_stdout(io.StringIO()),
            ):
                terminal.return_value.__enter__.return_value.read_key.return_value = key
                with self.assertRaises(exception):
                    self.ui._MultiplayerUI__read_session_input(
                        "lobby> ", lambda: "", ("lobby",), ""
                    )
                terminal.return_value.__exit__.assert_called_once()


class TestLiveTerminalKeyboard(unittest.TestCase):

    def test_windows_keyboard_returns_without_enter(self):
        module = types.SimpleNamespace(
            kbhit=Mock(return_value=True), getwch=Mock(return_value="r")
        )
        with (
            patch("ui.live_terminal_input.os.name", "nt"),
            patch.dict(sys.modules, {"msvcrt": module}),
        ):
            with LiveTerminalInput() as keyboard:
                self.assertEqual(keyboard.read_key(), "r")

    def test_windows_no_key_yields_without_blocking(self):
        module = types.SimpleNamespace(kbhit=Mock(return_value=False), getwch=Mock())
        with (
            patch("ui.live_terminal_input.os.name", "nt"),
            patch.dict(sys.modules, {"msvcrt": module}),
            patch("ui.live_terminal_input.time.sleep") as sleep,
        ):
            with LiveTerminalInput() as keyboard:
                self.assertIsNone(keyboard.read_key())
            module.getwch.assert_not_called()
            sleep.assert_called_once_with(LiveTerminalInput.POLL_INTERVAL)

    def test_windows_extended_key_is_not_added_to_command(self):
        module = types.SimpleNamespace(
            kbhit=Mock(return_value=True), getwch=Mock(side_effect=["\xe0", "K", "x"])
        )
        with (
            patch("ui.live_terminal_input.os.name", "nt"),
            patch.dict(sys.modules, {"msvcrt": module}),
        ):
            with LiveTerminalInput() as keyboard:
                self.assertIsNone(keyboard.read_key())
                self.assertEqual(keyboard.read_key(), "x")

    def test_windows_unicode_pair_is_joined(self):
        module = types.SimpleNamespace(
            kbhit=Mock(return_value=True), getwch=Mock(side_effect=["\ud83d", "\ude00"])
        )
        with (
            patch("ui.live_terminal_input.os.name", "nt"),
            patch.dict(sys.modules, {"msvcrt": module}),
        ):
            with LiveTerminalInput() as keyboard:
                self.assertIsNone(keyboard.read_key())
                self.assertEqual(keyboard.read_key(), "😀")


class TestLiveRefreshIntegration(unittest.TestCase):

    def test_guest_auto_updates_through_entire_run(self):
        # Use real sockets while simulating an idle guest keyboard
        host, guest = Session(), Session()
        self.addCleanup(host.leave)
        self.addCleanup(guest.leave)
        host.host_game("Tony", port=0, host="127.0.0.1")
        guest.join_game("127.0.0.1", host.get_address()[1], "Alex")
        ui = MultiplayerUI()
        ui._MultiplayerUI__session = guest
        server = host._Session__server

        guest.select_class("Mage")
        guest.set_ready(True)
        host.select_class("Warrior")
        host.set_ready(True)
        phase = 0
        leave_keys = iter("leave\n")
        deadline = time.monotonic() + 12

        def next_key():
            nonlocal phase

            if time.monotonic() > deadline:
                self.fail(f"Idle guest did not update during phase {phase}!")

            host.poll_messages()
            lobby = guest.get_lobby_info()
            snapshot = guest.get_game_snapshot()
            screen = output.getvalue()

            if (
                phase == 0
                and lobby["can_start_game"]
                and "Everyone is ready!" in screen
            ):
                host.send_chat_message("Live lobby chat!")
                phase += 1

            elif phase == 1 and "Tony (1): Live lobby chat!" in screen:
                host.start_game(15, 15)
                phase += 1

            elif (
                phase == 2 and snapshot is not None and "MULTIPLAYER DUNGEON" in screen
            ):
                host_snapshot = host.get_game_snapshot()
                if host_snapshot is not None:
                    host.wait_turn()
                    phase += 1

            elif (
                phase == 3
                and snapshot is not None
                and 1 in snapshot["acted_player_ids"]
            ):
                self.assertIn("Acted", screen)
                host.send_chat_message("Live dungeon chat!")
                phase += 1

            elif phase == 4 and "Tony (1): Live dungeon chat!" in screen:
                # Stage a party wipe on the server to exercise the Game Over transition
                with server._Server__lobby_lock:
                    state = server._Server__game._MultiplayerGame__game_state
                    for player_id in state.get_living_player_ids():
                        state.update_single_entity_stat(player_id, "Health", 0)
                    server._Server__broadcast_game_snapshot()
                phase += 1

            elif phase == 5 and "GAME OVER - PARTY DEFEATED" in screen:
                host_snapshot = host.get_game_snapshot()
                if host_snapshot is not None and host_snapshot["game_over"]:
                    host.return_to_lobby()
                    phase += 1

            elif (
                phase == 6
                and snapshot is None
                and not lobby["game_started"]
                and "Returned to lobby. Ready up for a new dungeon!" in screen
                and screen.rfind("MULTIPLAYER LOBBY")
                > screen.rfind("GAME OVER - PARTY DEFEATED")
            ):
                phase += 1

            if phase == 7:
                return next(leave_keys)

            # No keyboard input while all of the above server changes occur
            time.sleep(0.01)
            return None

        with (
            patch("ui.multiplayer_ui.is_interactive_terminal", return_value=True),
            patch("ui.multiplayer_ui.clear_interactive_screen"),
            patch("ui.multiplayer_ui.LiveTerminalInput") as terminal,
            redirect_stdout(io.StringIO()) as output,
        ):
            terminal.return_value.__enter__.return_value.read_key.side_effect = next_key
            result = ui._MultiplayerUI__run_lobby()

        self.assertEqual(phase, 7)
        self.assertEqual(result, (False, "Left multiplayer lobby."))
        self.assertTrue(guest.is_connected())
        self.assertIsNone(guest.get_game_snapshot())


if __name__ == "__main__":
    unittest.main()
