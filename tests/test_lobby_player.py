"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: test_lobby_player.py
Purpose: Utilizes unittest to test multiplayer lobby player functionality.
"""

# Import
import unittest
from multiplayer import LobbyPlayer


class TestLobbyPlayer(unittest.TestCase):

    def setUp(self):
        self.player = LobbyPlayer(1, "Tony")

    def test_initialization(self):
        self.assertEqual(self.player.get_player_id(), 1)
        self.assertEqual(self.player.get_player_name(), "Tony")
        self.assertIsNone(self.player.get_player_class())
        self.assertFalse(self.player.is_ready())

    def test_get_display_name(self):
        self.assertEqual(
            self.player.get_display_name(),
            "Tony (1)",
        )

    def test_select_warrior(self):
        self.player.set_player_class("Warrior")

        self.assertEqual(
            self.player.get_player_class(),
            "Warrior",
        )

    def test_select_mage(self):
        self.player.set_player_class("Mage")

        self.assertEqual(
            self.player.get_player_class(),
            "Mage",
        )

    def test_invalid_player_class(self):
        for player_class in ("Goblin", "Ogre", "", None, 123):
            with self.subTest(player_class=player_class):
                with self.assertRaisesRegex(
                    ValueError,
                    "Invalid player class!",
                ):
                    self.player.set_player_class(player_class)

        self.assertIsNone(self.player.get_player_class())

    def test_change_player_class(self):
        self.player.set_player_class("Warrior")
        self.player.set_player_class("Mage")

        self.assertEqual(
            self.player.get_player_class(),
            "Mage",
        )

    def test_ready_without_class(self):
        with self.assertRaisesRegex(
            ValueError,
            "Player must select a class before becoming ready!",
        ):
            self.player.set_ready(True)

        self.assertFalse(self.player.is_ready())

    def test_set_ready(self):
        self.player.set_player_class("Warrior")
        self.player.set_ready(True)

        self.assertTrue(self.player.is_ready())

    def test_set_unready(self):
        self.player.set_player_class("Warrior")
        self.player.set_ready(True)
        self.player.set_ready(False)

        self.assertFalse(self.player.is_ready())

    def test_set_unready_without_class(self):
        self.player.set_ready(False)

        self.assertFalse(self.player.is_ready())

    def test_invalid_ready_status(self):
        self.player.set_player_class("Warrior")

        for ready in (1, 0, "True", "False", None, []):
            with self.subTest(ready=ready):
                with self.assertRaisesRegex(
                    ValueError,
                    "Invalid ready status!",
                ):
                    self.player.set_ready(ready)

        self.assertFalse(self.player.is_ready())

    def test_class_change_resets_ready(self):
        self.player.set_player_class("Warrior")
        self.player.set_ready(True)

        self.player.set_player_class("Mage")

        self.assertFalse(self.player.is_ready())

    def test_same_class_preserves_ready(self):
        self.player.set_player_class("Warrior")
        self.player.set_ready(True)

        self.player.set_player_class("Warrior")

        self.assertTrue(self.player.is_ready())

    def test_invalid_class_preserves_player_state(self):
        self.player.set_player_class("Warrior")
        self.player.set_ready(True)

        with self.assertRaises(ValueError):
            self.player.set_player_class("Skeleton")

        self.assertEqual(
            self.player.get_player_class(),
            "Warrior",
        )
        self.assertTrue(self.player.is_ready())

    def test_get_info(self):
        self.player.set_player_class("Mage")
        self.player.set_ready(True)

        self.assertEqual(
            self.player.get_info(),
            {
                "player_id": 1,
                "player_name": "Tony",
                "player_class": "Mage",
                "ready": True,
            },
        )

    def test_get_info_is_independent(self):
        info = self.player.get_info()

        info["player_id"] = 99
        info["player_name"] = "Alex"
        info["player_class"] = "Mage"
        info["ready"] = True

        self.assertEqual(self.player.get_player_id(), 1)
        self.assertEqual(self.player.get_player_name(), "Tony")
        self.assertIsNone(self.player.get_player_class())
        self.assertFalse(self.player.is_ready())


if __name__ == "__main__":
    unittest.main()
