"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: test_lobby.py
Purpose: Utilizes unittest to test multiplayer lobby functionality and management.
"""

# Imports
import unittest
import threading
from queue import Queue
from multiplayer import Lobby


class TestLobby(unittest.TestCase):

    def setUp(self):
        self.lobby = Lobby()

    def add_two_players(self):
        self.lobby.add_player(1, "Tony")
        self.lobby.add_player(2, "Alex")

    def ready_player(self, player_id, player_class="Warrior"):
        self.lobby.set_player_class(player_id, player_class)
        self.lobby.set_player_ready(player_id, True)

    def prepare_lobby(self):
        self.add_two_players()
        self.ready_player(1, "Warrior")
        self.ready_player(2, "Mage")

    # Initialization tests

    def test_initialization(self):
        self.assertEqual(self.lobby.get_player_count(), 0)
        self.assertIsNone(self.lobby.get_host_id())
        self.assertFalse(self.lobby.is_full())
        self.assertFalse(self.lobby.has_game_started())
        self.assertFalse(self.lobby.can_start_game())

    def test_empty_lobby_has_no_host(self):
        self.assertFalse(self.lobby.is_host(1))
        self.assertFalse(self.lobby.is_host(None))

    # Player management tests

    def test_add_player(self):
        self.lobby.add_player(1, "Tony")

        self.assertEqual(self.lobby.get_player_count(), 1)

        self.assertEqual(
            self.lobby.get_player_info(1),
            {
                "player_id": 1,
                "player_name": "Tony",
                "player_class": None,
                "ready": False,
            },
        )

    def test_add_multiple_players(self):
        self.add_two_players()

        self.assertEqual(self.lobby.get_player_count(), 2)

        self.assertEqual(
            self.lobby.get_player_info(1)["player_name"],
            "Tony",
        )

        self.assertEqual(
            self.lobby.get_player_info(2)["player_name"],
            "Alex",
        )

    def test_duplicate_player_id(self):
        self.lobby.add_player(1, "Tony")

        with self.assertRaisesRegex(
            ValueError,
            "Player is already in the lobby!",
        ):
            self.lobby.add_player(1, "Alex")

        self.assertEqual(self.lobby.get_player_count(), 1)

        self.assertEqual(
            self.lobby.get_player_info(1)["player_name"],
            "Tony",
        )

    def test_remove_player(self):
        self.add_two_players()

        self.lobby.remove_player(2)

        self.assertEqual(self.lobby.get_player_count(), 1)

        with self.assertRaisesRegex(
            ValueError,
            "Player is not in the lobby!",
        ):
            self.lobby.get_player_info(2)

    def test_remove_nonexistent_player(self):
        self.lobby.add_player(1, "Tony")

        self.lobby.remove_player(99)

        self.assertEqual(self.lobby.get_player_count(), 1)

    def test_remove_all_players(self):
        self.add_two_players()

        self.lobby.remove_player(1)
        self.lobby.remove_player(2)

        self.assertEqual(self.lobby.get_player_count(), 0)
        self.assertIsNone(self.lobby.get_host_id())

    def test_nonsequential_player_ids(self):
        self.lobby.add_player(3, "Tony")
        self.lobby.add_player(7, "Alex")

        self.assertEqual(self.lobby.get_host_id(), 3)

        self.assertEqual(
            self.lobby.get_player_info(7)["player_id"],
            7,
        )

    # Host tests

    def test_first_player_becomes_host(self):
        self.lobby.add_player(1, "Tony")

        self.assertEqual(self.lobby.get_host_id(), 1)
        self.assertTrue(self.lobby.is_host(1))

    def test_second_player_is_not_host(self):
        self.add_two_players()

        self.assertTrue(self.lobby.is_host(1))
        self.assertFalse(self.lobby.is_host(2))

    def test_host_reassignment(self):
        self.add_two_players()

        self.lobby.remove_player(1)

        self.assertEqual(self.lobby.get_host_id(), 2)
        self.assertTrue(self.lobby.is_host(2))
        self.assertFalse(self.lobby.is_host(1))

    def test_host_reassignment_multiple_players(self):
        self.add_two_players()
        self.lobby.add_player(3, "Chris")

        self.lobby.remove_player(1)

        self.assertEqual(self.lobby.get_host_id(), 2)

        self.lobby.remove_player(2)

        self.assertEqual(self.lobby.get_host_id(), 3)

    def test_remove_nonhost_preserves_host(self):
        self.add_two_players()

        self.lobby.remove_player(2)

        self.assertEqual(self.lobby.get_host_id(), 1)

    def test_new_host_after_empty_lobby(self):
        self.lobby.add_player(1, "Tony")
        self.lobby.remove_player(1)

        self.lobby.add_player(2, "Alex")

        self.assertEqual(self.lobby.get_host_id(), 2)

    # Capacity tests

    def test_lobby_capacity(self):
        for player_id in range(1, self.lobby.MAX_PLAYERS + 1):
            self.lobby.add_player(
                player_id,
                f"Player{player_id}",
            )

        self.assertTrue(self.lobby.is_full())

        self.assertEqual(
            self.lobby.get_player_count(),
            self.lobby.MAX_PLAYERS,
        )

    def test_lobby_capacity_exceeded(self):
        for player_id in range(1, self.lobby.MAX_PLAYERS + 1):
            self.lobby.add_player(
                player_id,
                f"Player{player_id}",
            )

        with self.assertRaisesRegex(
            ValueError,
            "Multiplayer lobby is full!",
        ):
            self.lobby.add_player(99, "Extra")

        self.assertEqual(
            self.lobby.get_player_count(),
            self.lobby.MAX_PLAYERS,
        )

    def test_player_can_join_after_removal(self):
        for player_id in range(1, self.lobby.MAX_PLAYERS + 1):
            self.lobby.add_player(
                player_id,
                f"Player{player_id}",
            )

        self.lobby.remove_player(2)

        self.assertFalse(self.lobby.is_full())

        self.lobby.add_player(99, "NewPlayer")

        self.assertTrue(self.lobby.is_full())

    # Class selection tests

    def test_set_player_class(self):
        self.lobby.add_player(1, "Tony")

        self.lobby.set_player_class(1, "Warrior")

        self.assertEqual(
            self.lobby.get_player_info(1)["player_class"],
            "Warrior",
        )

    def test_invalid_player_class(self):
        self.lobby.add_player(1, "Tony")

        with self.assertRaisesRegex(
            ValueError,
            "Invalid player class!",
        ):
            self.lobby.set_player_class(1, "Goblin")

    def test_set_class_nonexistent_player(self):
        with self.assertRaisesRegex(
            ValueError,
            "Player is not in the lobby!",
        ):
            self.lobby.set_player_class(99, "Mage")

    def test_multiple_players_same_class(self):
        self.add_two_players()

        self.lobby.set_player_class(1, "Warrior")
        self.lobby.set_player_class(2, "Warrior")

        for player_id in (1, 2):
            self.assertEqual(
                self.lobby.get_player_info(player_id)["player_class"],
                "Warrior",
            )

    def test_class_selection_is_independent(self):
        self.add_two_players()

        self.lobby.set_player_class(1, "Warrior")

        self.assertIsNone(self.lobby.get_player_info(2)["player_class"])

    # Ready status tests

    def test_set_player_ready(self):
        self.lobby.add_player(1, "Tony")

        self.ready_player(1)

        self.assertTrue(self.lobby.get_player_info(1)["ready"])

    def test_set_player_unready(self):
        self.lobby.add_player(1, "Tony")

        self.ready_player(1)
        self.lobby.set_player_ready(1, False)

        self.assertFalse(self.lobby.get_player_info(1)["ready"])

    def test_ready_without_class(self):
        self.lobby.add_player(1, "Tony")

        with self.assertRaisesRegex(
            ValueError,
            "Player must select a class before becoming ready!",
        ):
            self.lobby.set_player_ready(1, True)

    def test_invalid_ready_status(self):
        self.lobby.add_player(1, "Tony")
        self.lobby.set_player_class(1, "Warrior")

        with self.assertRaisesRegex(
            ValueError,
            "Invalid ready status!",
        ):
            self.lobby.set_player_ready(1, "True")

    def test_ready_nonexistent_player(self):
        with self.assertRaisesRegex(
            ValueError,
            "Player is not in the lobby!",
        ):
            self.lobby.set_player_ready(99, True)

    def test_ready_status_is_independent(self):
        self.add_two_players()

        self.ready_player(1)

        self.assertTrue(self.lobby.get_player_info(1)["ready"])

        self.assertFalse(self.lobby.get_player_info(2)["ready"])

    def test_class_change_resets_ready(self):
        self.lobby.add_player(1, "Tony")

        self.ready_player(1, "Warrior")
        self.lobby.set_player_class(1, "Mage")

        self.assertFalse(self.lobby.get_player_info(1)["ready"])

    def test_same_class_preserves_ready(self):
        self.lobby.add_player(1, "Tony")

        self.ready_player(1, "Warrior")
        self.lobby.set_player_class(1, "Warrior")

        self.assertTrue(self.lobby.get_player_info(1)["ready"])

    # Game start eligibility tests

    def test_cannot_start_empty_lobby(self):
        self.assertFalse(self.lobby.can_start_game())

    def test_cannot_start_single_player(self):
        self.lobby.add_player(1, "Tony")
        self.ready_player(1)

        self.assertFalse(self.lobby.can_start_game())

    def test_cannot_start_without_class_selection(self):
        self.add_two_players()

        self.assertFalse(self.lobby.can_start_game())

    def test_cannot_start_with_unready_player(self):
        self.add_two_players()

        self.ready_player(1)
        self.lobby.set_player_class(2, "Mage")

        self.assertFalse(self.lobby.can_start_game())

    def test_cannot_start_with_unready_host(self):
        self.add_two_players()

        self.lobby.set_player_class(1, "Warrior")
        self.ready_player(2, "Mage")

        self.assertFalse(self.lobby.can_start_game())

    def test_can_start_with_all_players_ready(self):
        self.prepare_lobby()

        self.assertTrue(self.lobby.can_start_game())

    def test_can_start_full_lobby(self):
        for player_id in range(1, self.lobby.MAX_PLAYERS + 1):
            self.lobby.add_player(
                player_id,
                f"Player{player_id}",
            )

            self.ready_player(player_id)

        self.assertTrue(self.lobby.can_start_game())

    def test_new_player_prevents_game_start(self):
        self.prepare_lobby()

        self.assertTrue(self.lobby.can_start_game())

        self.lobby.add_player(3, "Chris")

        self.assertFalse(self.lobby.can_start_game())

    def test_unready_player_prevents_game_start(self):
        self.prepare_lobby()

        self.lobby.set_player_ready(2, False)

        self.assertFalse(self.lobby.can_start_game())

    def test_class_change_prevents_game_start(self):
        self.prepare_lobby()

        self.lobby.set_player_class(1, "Mage")

        self.assertFalse(self.lobby.can_start_game())

    def test_player_removal_below_minimum(self):
        self.prepare_lobby()

        self.lobby.remove_player(2)

        self.assertFalse(self.lobby.can_start_game())

    def test_remove_unready_player_allows_start(self):
        self.prepare_lobby()
        self.lobby.add_player(3, "Chris")

        self.assertFalse(self.lobby.can_start_game())

        self.lobby.remove_player(3)

        self.assertTrue(self.lobby.can_start_game())

    # Game start tests

    def test_host_starts_game(self):
        self.prepare_lobby()

        self.lobby.start_game(1)

        self.assertTrue(self.lobby.has_game_started())
        self.assertFalse(self.lobby.can_start_game())

    def test_nonhost_cannot_start_game(self):
        self.prepare_lobby()

        with self.assertRaisesRegex(
            ValueError,
            "Only the host can start the game!",
        ):
            self.lobby.start_game(2)

        self.assertFalse(self.lobby.has_game_started())

    def test_nonexistent_player_cannot_start_game(self):
        self.prepare_lobby()

        with self.assertRaisesRegex(
            ValueError,
            "Player is not in the lobby!",
        ):
            self.lobby.start_game(99)

        self.assertFalse(self.lobby.has_game_started())

    def test_host_cannot_start_unready_lobby(self):
        self.add_two_players()

        with self.assertRaisesRegex(
            ValueError,
            "Lobby is not ready to start!",
        ):
            self.lobby.start_game(1)

        self.assertFalse(self.lobby.has_game_started())

    def test_reassigned_host_can_start_game(self):
        self.prepare_lobby()

        self.lobby.add_player(3, "Chris")
        self.ready_player(3)

        self.lobby.remove_player(1)

        self.assertEqual(self.lobby.get_host_id(), 2)

        self.lobby.start_game(2)

        self.assertTrue(self.lobby.has_game_started())

    # Active game restrictions

    def test_cannot_start_game_twice(self):
        self.prepare_lobby()
        self.lobby.start_game(1)

        with self.assertRaisesRegex(
            ValueError,
            "Game has already started!",
        ):
            self.lobby.start_game(1)

    def test_cannot_join_started_game(self):
        self.prepare_lobby()
        self.lobby.start_game(1)

        with self.assertRaisesRegex(
            ValueError,
            "Game has already started!",
        ):
            self.lobby.add_player(3, "Chris")

        self.assertEqual(self.lobby.get_player_count(), 2)

    def test_cannot_change_class_after_start(self):
        self.prepare_lobby()
        self.lobby.start_game(1)

        with self.assertRaisesRegex(
            ValueError,
            "Game has already started!",
        ):
            self.lobby.set_player_class(1, "Mage")

        self.assertEqual(
            self.lobby.get_player_info(1)["player_class"],
            "Warrior",
        )

    def test_cannot_change_ready_after_start(self):
        self.prepare_lobby()
        self.lobby.start_game(1)

        with self.assertRaisesRegex(
            ValueError,
            "Game has already started!",
        ):
            self.lobby.set_player_ready(1, False)

        self.assertTrue(self.lobby.get_player_info(1)["ready"])

    def test_remove_player_after_start(self):
        self.prepare_lobby()
        self.lobby.start_game(1)

        self.lobby.remove_player(2)

        self.assertEqual(self.lobby.get_player_count(), 1)
        self.assertTrue(self.lobby.has_game_started())

    # Information and encapsulation tests

    def test_get_lobby_info(self):
        self.prepare_lobby()

        self.assertEqual(
            self.lobby.get_info(),
            {
                "host_id": 1,
                "player_count": 2,
                "min_players": self.lobby.MIN_PLAYERS,
                "max_players": self.lobby.MAX_PLAYERS,
                "game_started": False,
                "can_start_game": True,
                "players": [
                    {
                        "player_id": 1,
                        "player_name": "Tony",
                        "player_class": "Warrior",
                        "ready": True,
                    },
                    {
                        "player_id": 2,
                        "player_name": "Alex",
                        "player_class": "Mage",
                        "ready": True,
                    },
                ],
            },
        )

    def test_get_lobby_info_after_start(self):
        self.prepare_lobby()
        self.lobby.start_game(1)

        info = self.lobby.get_info()

        self.assertTrue(info["game_started"])
        self.assertFalse(info["can_start_game"])

    def test_get_player_info_is_independent(self):
        self.lobby.add_player(1, "Tony")

        info = self.lobby.get_player_info(1)

        info["player_name"] = "Alex"
        info["player_class"] = "Mage"
        info["ready"] = True

        original = self.lobby.get_player_info(1)

        self.assertEqual(original["player_name"], "Tony")
        self.assertIsNone(original["player_class"])
        self.assertFalse(original["ready"])

    def test_get_lobby_info_is_independent(self):
        self.prepare_lobby()

        info = self.lobby.get_info()

        info["host_id"] = 99
        info["players"][0]["ready"] = False
        info["players"].clear()

        self.assertEqual(self.lobby.get_host_id(), 1)
        self.assertEqual(self.lobby.get_player_count(), 2)
        self.assertTrue(self.lobby.can_start_game())

    # Concurrency tests

    def test_concurrent_player_additions(self):
        player_count = self.lobby.MAX_PLAYERS * 2

        barrier = threading.Barrier(player_count + 1)
        results = Queue()

        def add_player(player_id):
            try:
                barrier.wait(timeout=3)

                self.lobby.add_player(
                    player_id,
                    f"Player{player_id}",
                )

                results.put(("success", player_id))

            except ValueError as error:
                results.put(("rejected", str(error)))

            except Exception as error:
                results.put(("error", str(error)))

        threads = [
            threading.Thread(
                target=add_player,
                args=(player_id,),
                daemon=True,
            )
            for player_id in range(1, player_count + 1)
        ]

        for thread in threads:
            thread.start()

        barrier.wait(timeout=3)

        for thread in threads:
            thread.join(timeout=3)
            self.assertFalse(thread.is_alive())

        outcomes = [results.get_nowait() for _ in range(player_count)]

        successful = [value for status, value in outcomes if status == "success"]

        rejected = [value for status, value in outcomes if status == "rejected"]

        self.assertEqual(
            len(successful),
            self.lobby.MAX_PLAYERS,
        )

        self.assertEqual(
            len(rejected),
            player_count - self.lobby.MAX_PLAYERS,
        )

        self.assertTrue(
            all(message == "Multiplayer lobby is full!" for message in rejected)
        )

        self.assertTrue(self.lobby.is_full())

        self.assertIn(
            self.lobby.get_host_id(),
            successful,
        )

    def test_concurrent_duplicate_player_ids(self):
        barrier = threading.Barrier(3)
        results = Queue()

        def add_player(name):
            try:
                barrier.wait(timeout=3)
                self.lobby.add_player(1, name)

                results.put(("success", name))

            except ValueError as error:
                results.put(("rejected", str(error)))

            except Exception as error:
                results.put(("error", str(error)))

        threads = [
            threading.Thread(
                target=add_player,
                args=(name,),
                daemon=True,
            )
            for name in ("Tony", "Alex")
        ]

        for thread in threads:
            thread.start()

        barrier.wait(timeout=3)

        for thread in threads:
            thread.join(timeout=3)
            self.assertFalse(thread.is_alive())

        outcomes = [
            results.get_nowait(),
            results.get_nowait(),
        ]

        self.assertCountEqual(
            [status for status, _ in outcomes],
            ["success", "rejected"],
        )

        self.assertIn(
            ("rejected", "Player is already in the lobby!"),
            outcomes,
        )

        self.assertEqual(self.lobby.get_player_count(), 1)

    def test_concurrent_game_start(self):
        self.prepare_lobby()

        barrier = threading.Barrier(3)
        results = Queue()

        def start_game():
            try:
                barrier.wait(timeout=3)
                self.lobby.start_game(1)

                results.put("success")

            except Exception as error:
                results.put(str(error))

        threads = [
            threading.Thread(
                target=start_game,
                daemon=True,
            )
            for _ in range(2)
        ]

        for thread in threads:
            thread.start()

        barrier.wait(timeout=3)

        for thread in threads:
            thread.join(timeout=3)
            self.assertFalse(thread.is_alive())

        outcomes = [
            results.get_nowait(),
            results.get_nowait(),
        ]

        self.assertCountEqual(
            outcomes,
            [
                "success",
                "Game has already started!",
            ],
        )

        self.assertTrue(self.lobby.has_game_started())

    def test_concurrent_ready_status_updates(self):
        self.add_two_players()

        self.lobby.set_player_class(1, "Warrior")
        self.lobby.set_player_class(2, "Mage")

        barrier = threading.Barrier(3)
        results = Queue()

        def set_ready(player_id):
            try:
                barrier.wait(timeout=3)
                self.lobby.set_player_ready(player_id, True)

                results.put("success")

            except Exception as error:
                results.put(str(error))

        threads = [
            threading.Thread(
                target=set_ready,
                args=(player_id,),
                daemon=True,
            )
            for player_id in (1, 2)
        ]

        for thread in threads:
            thread.start()

        barrier.wait(timeout=3)

        for thread in threads:
            thread.join(timeout=3)
            self.assertFalse(thread.is_alive())

        self.assertEqual(results.get_nowait(), "success")
        self.assertEqual(results.get_nowait(), "success")

        self.assertTrue(self.lobby.can_start_game())


if __name__ == "__main__":
    unittest.main()
