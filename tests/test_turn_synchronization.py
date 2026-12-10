"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 9, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_turn_synchronization.py
Purpose: Utilizes unittest to test different turn actions, situations, and functionality.
"""

# Imports
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
import io
from commands.command_line_interface import CLI


class TestTurnSynchronization(unittest.TestCase):
    def setUp(self):
        self.cli = CLI()
        self.gs = self.cli.game_state
        with redirect_stdout(io.StringIO()):
            self.cli.process_command("new game 9 9 warrior")
        for info in self.gs.get_all_entities_info():
            if info.id != 1:
                self.gs.remove_entity_from_game(info.id)
        self.gs.update_single_entity_stat(1, "speed", 3)

    def enemy(self, speed, kind="goblin"):
        for x in range(1, 8):
            for y in range(1, 8):
                if self.gs.is_tile_passable(x, y) and not self.gs.is_grid_tile_occupied(
                    x, y
                ):
                    self.gs.set_game_grid_tile(x, y, "floor")
                    eid = self.gs.spawn_entity(x, y, kind)
                    if speed is not None:
                        self.gs.update_single_entity_stat(eid, "speed", speed)
                    return self.gs.get_entity_from_list(eid)
        self.fail("No enemy spawn tile")

    def snapshot(self):
        return self.gs.create_memento(self.cli.command_manager, False)

    def test_frequency_and_priority(self):
        slow, fast, equal, stopped = [self.enemy(s) for s in (2, 6, 3, 0)]
        order = []
        with patch.object(
            type(fast),
            "update_entity_state",
            autospec=True,
            side_effect=lambda e: order.append(e.get_info().id),
        ):
            for _ in range(3):
                self.gs.process_ai_for_all_entities()
        f, e, s = [x.get_info().id for x in (fast, equal, slow)]
        self.assertEqual(order, [f, e, f, f, e, s, f, f, e, s, f])

    def test_roundtrip_partial_credit(self):
        enemy = self.enemy(2)
        eid = enemy.get_info().id
        with patch.object(type(enemy), "update_entity_state", autospec=True) as action:
            self.gs.process_ai_for_all_entities()
            action.assert_not_called()
        m = self.snapshot()
        self.assertEqual(dict(m.enemy_action_points), {eid: 2})
        manager = self.cli.game_state_manager
        data = manager.memento_to_data(m)
        manager.validate_save_data(data)
        restored = manager.data_to_memento(data)
        self.assertEqual(restored.enemy_action_points, m.enemy_action_points)
        self.gs.restore(restored, self.cli.command_manager, manager, False)
        with patch.object(type(enemy), "update_entity_state", autospec=True) as action:
            self.gs.process_ai_for_all_entities()
            action.assert_called_once()
        self.assertEqual(dict(self.snapshot().enemy_action_points), {eid: 1})
        self.gs.remove_entity_from_game(eid)
        self.assertEqual(self.snapshot().enemy_action_points, ())

    def test_new_run_resets_points(self):
        self.enemy(2)
        self.gs.process_ai_for_all_entities()
        self.assertTrue(self.snapshot().enemy_action_points)
        with redirect_stdout(io.StringIO()):
            self.cli.process_command("new game 9 9 mage")
        self.assertEqual(self.snapshot().enemy_action_points, ())

    def test_rage_speed_and_credit_roundtrip(self):
        from entities.ogre_state import RagingState, OgreAttackingState

        ogre = self.enemy(None, "ogre")
        eid = ogre.get_info().id
        base = ogre.get_info().speed
        threshold = base + 4
        self.gs.update_single_entity_stat(1, "speed", threshold)
        with patch.object(type(ogre), "update_entity_state", autospec=True) as action:
            self.gs.process_ai_for_all_entities()
            action.assert_not_called()
        self.assertEqual(dict(self.snapshot().enemy_action_points)[eid], base)
        ogre.transition_entity_state(RagingState())
        self.assertEqual(ogre.get_info().speed, base + 3)
        self.assertEqual(dict(self.snapshot().enemy_action_points)[eid], base)
        manager = self.cli.game_state_manager
        data = manager.memento_to_data(self.snapshot())
        manager.validate_save_data(data)
        self.gs.restore(
            manager.data_to_memento(data), self.cli.command_manager, manager, False
        )
        ogre = self.gs.get_entity_from_list(eid)
        self.assertEqual(ogre.get_entity_state_name(), "Raging")
        self.assertEqual(ogre.get_info().speed, base + 3)
        self.gs.update_single_entity_stat(1, "speed", threshold)
        with patch.object(type(ogre), "update_entity_state", autospec=True) as action:
            self.gs.process_ai_for_all_entities()
            self.assertEqual(action.call_count, (2 * base + 3) // threshold)
        remaining = (2 * base + 3) % threshold
        self.assertEqual(dict(self.snapshot().enemy_action_points)[eid], remaining)
        ogre.transition_entity_state(OgreAttackingState())
        self.assertEqual(ogre.get_info().speed, base)
        self.assertEqual(dict(self.snapshot().enemy_action_points)[eid], remaining)
