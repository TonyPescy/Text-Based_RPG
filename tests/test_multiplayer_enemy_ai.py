"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 21, 2026
Filename: test_multiplayer_enemy_ai.py
Purpose: Utilizes unittest to test enemy behavior and shared multiplayer synchronization.
"""

# Imports
import threading
import time
import unittest
from unittest.mock import Mock, patch
from commands import CommandManager
from dungeons import DungeonFloor, DungeonGenerator, DungeonPopulationManager
from entities import AttackingState
from game.game_state import GameState
from multiplayer import MultiplayerGame, Session
from ui import MultiplayerUI


def create_floor():
    floor = DungeonFloor(1, 25, 25)
    floor.set_entrance(1, 1)
    floor.set_exit(23, 23)
    grid = floor.get_grid()
    for index in range(25):
        for position in ((0, index), (24, index), (index, 0), (index, 24)):
            grid.set_tile(*position, "Wall")
    return floor


def populate_test_floor(manager, state):
    # Use fixed positions rather than randomized enemy placement.
    for player_id, position in zip(
        state.get_player_ids(), ((5, 5), (5, 6), (4, 5), (4, 6))
    ):
        state.move_entity(player_id, *position)


def populate_network_floor(manager, state):
    populate_test_floor(manager, state)
    enemy_id = state.spawn_entity(6, 6, "goblin")
    state.get_entity_from_list(enemy_id).transition_entity_state(AttackingState())


def wait_request(turn=1):
    return {"type": "game_command", "command": "wait", "turn_number": turn}


def find_entity(snapshot, entity_id):
    return next(entity for entity in snapshot["entities"] if entity["id"] == entity_id)


class TestMultiplayerEnemyAI(unittest.TestCase):

    def make_game(self, player_ids=(1, 12)):
        with patch.object(
            DungeonGenerator, "generate", return_value=create_floor()
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_test_floor
        ):
            return MultiplayerGame(
                25,
                25,
                [
                    {
                        "player_id": player_id,
                        "player_name": f"Player{player_id}",
                        "player_class": "Warrior" if index == 0 else "Mage",
                    }
                    for index, player_id in enumerate(player_ids)
                ],
            )

    def setUp(self):
        self.game = self.make_game()
        self.state = self.game._MultiplayerGame__game_state

    def enemy(self, position, kind="goblin", speed=None, attacking=False):
        enemy_id = self.state.spawn_entity(*position, kind)
        enemy = self.state.get_entity_from_list(enemy_id)
        if speed is not None:
            enemy.update_single_stat("Speed", speed)
        if attacking:
            enemy.transition_entity_state(AttackingState())
        return enemy

    def wait(self, player_id, turn=1):
        self.game.execute_game_command(player_id, wait_request(turn))

    def points(self):
        return dict(
            self.state.create_memento(CommandManager(), False).enemy_action_points
        )

    def test_enemy_phase_only_after_all_players_act(self):
        enemy = self.enemy((6, 6), attacking=True)
        before = self.state.get_player_info(12).health
        self.wait(1)
        self.assertEqual(self.state.get_player_info(12).health, before)
        self.assertEqual(self.points(), {})
        self.wait(12)
        self.assertLess(self.state.get_player_info(12).health, before)
        self.assertEqual(self.game.get_snapshot()["turn_number"], 2)
        self.assertIn("attacked", self.game.get_snapshot()["action_log"][-1][1])
        self.assertEqual(self.points()[enemy.get_info().id], 1)

    def test_four_players_trigger_only_one_enemy_phase(self):
        self.game = self.make_game((1, 6, 12, 27))
        with patch.object(GameState, "process_ai_for_all_entities") as phase:
            for player_id in (27, 6, 12):
                self.wait(player_id)
            phase.assert_not_called()
            self.wait(1)
            phase.assert_called_once_with()

    def test_action_point_frequency_and_speed_priority(self):
        slow = self.enemy((10, 10), speed=2)
        fast = self.enemy((11, 10), speed=6)
        equal = self.enemy((12, 10), speed=5)
        stopped = self.enemy((13, 10), speed=0)
        order = []
        with patch.object(
            type(fast),
            "update_entity_state",
            autospec=True,
            side_effect=lambda entity: order.append(entity.get_info().id),
        ):
            for _ in range(5):
                self.state.process_ai_for_all_entities()
        s, f, e, z = [enemy.get_info().id for enemy in (slow, fast, equal, stopped)]
        self.assertEqual(order[:2], [f, e])
        self.assertEqual(order.count(s), 2)
        self.assertEqual(order.count(f), 6)
        self.assertEqual(order.count(e), 5)
        self.assertNotIn(z, order)
        self.assertEqual(self.points(), {s: 0, f: 0, e: 0})

    def test_speed_ties_resolve_by_id(self):
        first = self.enemy((10, 10), speed=5)
        second = self.enemy((11, 10), speed=5)
        order = []
        with patch.object(
            type(first),
            "update_entity_state",
            autospec=True,
            side_effect=lambda entity: order.append(entity.get_info().id),
        ):
            self.state.process_ai_for_all_entities()
        self.assertEqual(order, [first.get_info().id, second.get_info().id])

    def test_party_average_speed_rounds_up(self):
        self.state.update_single_entity_stat(1, "Speed", 3)
        self.state.update_single_entity_stat(12, "Speed", 4)
        enemy = self.enemy((10, 10), speed=3)
        with patch.object(enemy, "update_entity_state") as action:
            self.state.process_ai_for_all_entities()
            action.assert_not_called()
            self.assertEqual(self.points()[enemy.get_info().id], 3)
            self.state.process_ai_for_all_entities()
            action.assert_called_once()
        self.assertEqual(self.points()[enemy.get_info().id], 2)

    def test_minimum_party_speed_prevents_zero_cost(self):
        for player_id in (1, 12):
            self.state.update_single_entity_stat(player_id, "Speed", 0)
        enemy = self.enemy((10, 10), speed=2)
        with patch.object(enemy, "update_entity_state") as action:
            self.state.process_ai_for_all_entities()
            self.assertEqual(action.call_count, 2)

    def test_dead_player_speed_excluded(self):
        self.state.update_single_entity_stat(1, "Health", 0)
        self.state.update_single_entity_stat(1, "Speed", 1)
        enemy = self.enemy((10, 10), speed=4)
        with patch.object(enemy, "update_entity_state") as action:
            self.state.process_ai_for_all_entities()
            action.assert_not_called()
        self.assertEqual(self.points()[enemy.get_info().id], 4)

    def test_disconnected_first_player_does_not_break_enemy_phase(self):
        enemy = self.enemy((6, 6), attacking=True)
        self.game.remove_player(1)
        before = self.state.get_player_info(12).health
        self.wait(12)
        self.assertLess(self.state.get_player_info(12).health, before)
        self.assertEqual(self.game.get_snapshot()["pending_player_ids"], [12])
        self.assertEqual(self.points()[enemy.get_info().id], 1)

    def test_pending_disconnect_triggers_enemy_phase_once(self):
        self.enemy((6, 5), attacking=True)
        before = self.state.get_player_info(1).health
        self.wait(1)
        self.game.remove_player(12)
        after = self.game.get_snapshot()
        self.assertEqual(after["turn_number"], 2)
        self.assertLess(find_entity(after, 1)["health"], before)
        self.assertFalse(self.game.remove_player(12))
        self.assertEqual(self.game.get_snapshot(), after)

    def test_nearest_reachable_player_is_targeted(self):
        enemy = self.enemy((6, 6), attacking=True)
        warrior = self.state.get_player_info(1).health
        mage = self.state.get_player_info(12).health
        self.state.process_ai_for_all_entities()
        self.assertEqual(self.state.get_player_info(1).health, warrior)
        self.assertLess(self.state.get_player_info(12).health, mage)
        self.assertEqual(self.state.get_nearest_player(enemy.get_info()).id, 12)

    def test_enemy_ignores_player_blocked_by_walls(self):
        self.state.move_entity(1, 9, 9)
        for position in ((8, 9), (10, 9), (9, 8), (9, 10)):
            self.state.set_game_grid_tile(*position, "Wall")
        enemy = self.enemy((9, 11), attacking=True)
        self.assertEqual(self.state.get_nearest_player(enemy.get_info()).id, 12)

    def test_defending_enemy_detects_party_then_attacks(self):
        enemy = self.enemy((6, 5))
        before = self.state.get_player_info(1).health
        self.wait(1)
        self.wait(12)
        after = self.game.get_snapshot()
        self.assertEqual(find_entity(after, enemy.get_info().id)["state"], "Attacking")
        self.assertEqual(find_entity(after, 1)["health"], before)
        self.assertTrue(
            any("Defending -> Attacking" in entry[1] for entry in after["action_log"])
        )
        self.wait(1, 2)
        self.wait(12, 2)
        self.assertLess(self.state.get_player_info(1).health, before)

    def test_enemy_moves_toward_party_and_stops_in_range(self):
        enemy = self.enemy((10, 5), attacking=True)
        before = enemy.get_info()
        self.state.process_ai_for_all_entities()
        after = enemy.get_info()
        self.assertNotEqual(before.position, after.position)
        self.assertEqual(
            self.state.get_distance_between_entities(
                after, self.state.get_player_info(1)
            ),
            1,
        )

    def test_fleeing_enemy_uses_existing_retreat_state(self):
        enemy = self.enemy((6, 5), attacking=True)
        enemy.update_single_stat("Health", 1)
        self.state.process_ai_for_all_entities()
        self.assertEqual(enemy.get_entity_state_name(), "Fleeing")
        start = enemy.get_info().position
        self.state.process_ai_for_all_entities()
        self.assertNotEqual(enemy.get_info().position, start)
        self.assertEqual(enemy.get_entity_state_name(), "Attacking")
        self.assertFalse(enemy.create_state_manager_memento().can_retreat)

    def test_raging_ogre_gains_existing_speed_buff(self):
        ogre = self.enemy((10, 10), kind="ogre")
        base_speed = ogre.get_info().speed
        ogre.update_single_stat("Health", 10)
        # Build enough points for the Ogre to enter Raging naturally.
        for _ in range(5):
            self.state.process_ai_for_all_entities()
            if ogre.get_entity_state_name() == "Raging":
                break
        self.assertEqual(ogre.get_entity_state_name(), "Raging")
        self.assertEqual(ogre.get_info().speed, base_speed + 3)
        self.assertIn(
            "Raging", [dict(buff)["Name"] for buff in ogre.get_info().temp_buffs]
        )

    def test_frostbolt_applies_before_enemy_phase_and_expires_after(self):
        enemy = self.enemy((6, 5), attacking=True)
        enemy_id = enemy.get_info().id
        self.game.execute_game_command(
            12,
            {
                "type": "game_command",
                "command": "cast",
                "target_id": enemy_id,
                "spell_name": "Frostbolt",
                "turn_number": 1,
            },
        )
        before = self.state.get_player_info(1).health
        self.wait(1)
        self.assertEqual(self.state.get_player_info(1).health, before)
        self.assertEqual(self.points()[enemy_id], 4)
        self.assertNotIn(
            "Frostbolt", find_entity(self.game.get_snapshot(), enemy_id)["buffs"]
        )
        self.assertEqual(enemy.get_info().speed, 6)

    def test_dead_enemy_never_acts_and_points_are_removed(self):
        enemy = self.enemy((10, 10), speed=2)
        entity_id = enemy.get_info().id
        self.state.process_ai_for_all_entities()
        self.assertEqual(self.points()[entity_id], 2)
        enemy.update_single_stat("Health", 0)
        enemy.handle_death()
        with patch.object(enemy, "update_entity_state") as action:
            self.state.process_ai_for_all_entities()
            action.assert_not_called()
        self.assertNotIn(entity_id, self.points())

    def test_defeated_player_is_excluded_from_next_round(self):
        self.enemy((6, 5), attacking=True)
        self.state.update_single_entity_stat(1, "Health", 1)
        self.wait(1)
        self.wait(12)
        snapshot = self.game.get_snapshot()
        self.assertEqual(snapshot["living_player_ids"], [12])
        self.assertEqual(snapshot["pending_player_ids"], [12])
        self.assertFalse(snapshot["game_over"])
        self.assertFalse(find_entity(snapshot, 1)["alive"])
        with self.assertRaisesRegex(ValueError, "not alive"):
            self.wait(1, 2)
        self.wait(12, 2)
        self.assertEqual(self.game.get_snapshot()["turn_number"], 3)

    def test_party_wipe_stops_ai_and_rejects_further_actions(self):
        self.enemy((6, 5), attacking=True)
        self.enemy((6, 6), attacking=True)
        remaining = self.enemy((7, 6), speed=5, attacking=True)
        for player_id in (1, 12):
            self.state.update_single_entity_stat(player_id, "Health", 1)
        with patch.object(remaining, "update_entity_state") as action:
            self.wait(1)
            self.wait(12)
            action.assert_not_called()
        snapshot = self.game.get_snapshot()
        self.assertTrue(snapshot["game_over"])
        self.assertEqual(snapshot["pending_player_ids"], [])
        self.assertEqual(snapshot["turn_number"], 2)
        with self.assertRaisesRegex(ValueError, "not alive"):
            self.wait(12, 2)
        self.assertEqual(self.game.get_snapshot(), snapshot)

    def test_hud_show_enemy_state_and_defeated_players(self):
        enemy = self.enemy((6, 5), attacking=True)
        session = Mock()
        session.get_game_snapshot.side_effect = self.game.get_snapshot
        session.get_client_id.return_value = 1
        session.get_display_name.return_value = "Player1 (1)"
        session.get_messages.return_value = ()
        ui = MultiplayerUI()
        self.assertIn("State: Attacking", ui.render_dungeon(session))
        self.state.update_single_entity_stat(1, "Health", 0)
        self.assertIn("Spectating", ui.render_dungeon(session))
        self.state.update_single_entity_stat(12, "Health", 0)
        self.assertIn("PARTY DEFEATED", ui.render_dungeon(session))


class TestMultiplayerEnemyAIIntegration(unittest.TestCase):

    def setUp(self):
        self.host = Session()
        self.guest = Session()
        self.addCleanup(self.host.leave)
        self.addCleanup(self.guest.leave)
        self.host.host_game("Tony", port=0, host="127.0.0.1")
        self.guest.join_game("127.0.0.1", self.host.get_address()[1], "Alex")
        self.host.select_class("Warrior")
        self.host.set_ready(True)
        self.guest.select_class("Mage")
        self.guest.set_ready(True)
        self.wait_for(self.host, lambda: self.host.get_lobby_info()["can_start_game"])
        with patch.object(
            DungeonGenerator, "generate", return_value=create_floor()
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_network_floor
        ):
            self.host.start_game(25, 25)
            for session in (self.host, self.guest):
                self.wait_for(session, lambda: session.get_game_snapshot() is not None)

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for enemy phase!")

    def wait_for_revision(self, revision):
        for session in (self.host, self.guest):
            self.wait_for(
                session, lambda: session.get_game_snapshot()["revision"] >= revision
            )
        self.assertEqual(self.host.get_game_snapshot(), self.guest.get_game_snapshot())

    def test_clients_receive_same_enemy_damage_and_action_log(self):
        guest_id = self.guest.get_client_id()
        health = find_entity(self.host.get_game_snapshot(), guest_id)["health"]
        self.host.wait_turn()
        self.wait_for_revision(2)
        self.assertEqual(
            find_entity(self.guest.get_game_snapshot(), guest_id)["health"], health
        )
        self.guest.wait_turn()
        self.wait_for_revision(3)
        after = self.guest.get_game_snapshot()
        self.assertLess(find_entity(after, guest_id)["health"], health)
        self.assertEqual(after["turn_number"], 2)
        self.assertTrue(
            any("attacked mage" in entry[1] for entry in after["action_log"])
        )

    def test_concurrent_final_actions_only_trigger_one_enemy_phase(self):
        with patch.object(
            GameState,
            "process_ai_for_all_entities",
            autospec=True,
            side_effect=GameState.process_ai_for_all_entities,
        ) as ai:
            threads = [
                threading.Thread(target=session.wait_turn)
                for session in (self.host, self.guest)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=2)
                self.assertFalse(thread.is_alive())
            self.wait_for_revision(3)
            ai.assert_called_once()
        self.assertEqual(self.host.get_game_snapshot()["turn_number"], 2)

    def test_enemy_death_of_guest_synchronized(self):
        guest_id = self.guest.get_client_id()
        server = self.host._Session__server
        with server._Server__lobby_lock:
            state = server._Server__game._MultiplayerGame__game_state
            state.update_single_entity_stat(guest_id, "Health", 1)
        self.host.wait_turn()
        self.wait_for_revision(2)
        self.guest.wait_turn()
        self.wait_for_revision(3)
        after = self.guest.get_game_snapshot()
        self.assertFalse(find_entity(after, guest_id)["alive"])
        self.assertEqual(after["pending_player_ids"], [self.host.get_client_id()])
        self.assertTrue(self.guest.is_connected())


if __name__ == "__main__":
    unittest.main()
