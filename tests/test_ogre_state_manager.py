"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 8, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_ogre_state_manager.py
Purpose: Utilizes unittest to test all of the classes and methods in ogre_state_manager.py file
"""

"""
NOTE: These commands are written with the idea that they will only be called with
the correct typing or the expected correct parameters from the CLIs process command. 
As such this testing may lack certain cases. This is handled in the CLI, which is
why the CLI test file is far larger than any other test file. To avoid the extra 
redundant code in this file as well as the grid.py, we will only be looking at 
cases that can be tested without an entire refactor of all of the entire game logic.

TLDR: This will primarily test only success cases as any and all error handling of 
these functions are handled within the CLI prior to calling this function.
"""

# Imports
import unittest
from unittest.mock import MagicMock
from itertools import product
from entity import Entity, Ogre, Goblin, Skeleton, Warrior, Mage
from entity_state import DefendingState, AttackingState, FleeingState
from entity_state_manager import EntityStateManager
from ogre_state import OgreDefendingState, OgreAttackingState, RagingState
from ogre_state_manager import OgreStateManager
from game_state import GameState


class TestOgreStateManager(unittest.TestCase):
    STATES = {
        "Defending": OgreDefendingState,
        "Attacking": OgreAttackingState,
        "Raging": RagingState,
    }

    def mock_state(self, name):
        state = self.STATES[name]()
        for hook in ("enter", "exit", "update"):
            setattr(state, hook, MagicMock())
        return state

    def make_world(self, player_position=(4, 2)):
        game = GameState()
        game.create_grid(15, 7)
        game.spawn_entity(*player_position, "Warrior")
        game.spawn_entity(2, 2, "Ogre")
        return game, game.get_entity_from_list(2), game.get_entity_from_list(1)

    def rage_buffs(self, ogre):
        return [
            dict(b)
            for b in ogre.get_info().temp_buffs
            if dict(b).get("Name") == "Raging"
        ]

    def test_factory(self):
        for name, cls in self.STATES.items():
            with self.subTest(name=name):
                first = OgreStateManager.create_state(name)
                self.assertIs(type(first), cls)
                self.assertIsNot(first, OgreStateManager.create_state(name))

    def test_factory_rejects_invalid_names(self):
        for name in ("", "raging", "Unknown", None, 1):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "Invalid entity state:"):
                    OgreStateManager.create_state(name)
        with self.assertRaisesRegex(
            ValueError, "Ogres cannot enter the Fleeing state!"
        ):
            OgreStateManager.create_state("Fleeing")

    def test_manager_class_isolation(self):
        self.assertTrue(issubclass(OgreStateManager, EntityStateManager))
        self.assertEqual(set(OgreStateManager.STATE_CLASSES), set(self.STATES))
        self.assertEqual(
            set(EntityStateManager.STATE_CLASSES), {"Defending", "Attacking", "Fleeing"}
        )
        for cls, expected in (
            (Ogre, OgreStateManager),
            (Goblin, EntityStateManager),
            (Skeleton, EntityStateManager),
            (Warrior, None),
            (Mage, None),
        ):
            with self.subTest(cls=cls):
                self.assertIs(cls(1, (1, 1)).get_state_manager_class(), expected)

    def test_initialization_and_restoration_hooks(self):
        for name, restoring in product(self.STATES, (True, False)):
            with self.subTest(name=name, restoring=restoring):
                state = self.mock_state(name)
                entity, game = MagicMock(), MagicMock()
                manager = OgreStateManager(entity, game, state, restoring=restoring)
                self.assertIs(manager.get_current_state(), state)
                self.assertEqual(manager.get_current_state_name(), name)
                self.assertIs(manager.get_entity(), entity)
                self.assertIs(manager.get_game_state(), game)
                if restoring:
                    state.enter.assert_not_called()
                else:
                    state.enter.assert_called_once_with(manager)
                state.exit.assert_not_called()
                state.update.assert_not_called()

    def test_invalid_initial_states(self):
        for cls in (DefendingState, AttackingState, FleeingState):
            with self.subTest(cls=cls):
                with self.assertRaisesRegex(
                    ValueError, "Invalid initial entity state!"
                ):
                    OgreStateManager(MagicMock(), None, cls())

    def test_transition_matrix_and_hook_order(self):
        for source, target in product(self.STATES, repeat=2):
            with self.subTest(source=source, target=target):
                old, new = self.mock_state(source), self.mock_state(target)
                manager = OgreStateManager(MagicMock(), None, old)
                old.enter.reset_mock()
                events = []
                old.exit.side_effect = lambda ctx: events.append(
                    ("exit", ctx.get_current_state())
                )
                new.enter.side_effect = lambda ctx: events.append(
                    ("enter", ctx.get_current_state())
                )
                self.assertEqual(manager.is_valid_transition(new), source != target)
                if source == target:
                    with self.assertRaisesRegex(
                        ValueError, "Invalid state transition!"
                    ):
                        manager.transition_to(new)
                    self.assertIs(manager.get_current_state(), old)
                    self.assertEqual(events, [])
                else:
                    manager.transition_to(new)
                    self.assertIs(manager.get_current_state(), new)
                    self.assertEqual(events, [("exit", old), ("enter", new)])
                old.update.assert_not_called()
                new.update.assert_not_called()

    def test_rejects_generic_states_and_subclasses(self):
        class Derived(OgreAttackingState):
            pass

        for name, cls in product(
            self.STATES, (DefendingState, AttackingState, FleeingState, Derived)
        ):
            with self.subTest(name=name, cls=cls):
                old = self.mock_state(name)
                manager = OgreStateManager(MagicMock(), None, old)
                new = cls()
                self.assertFalse(manager.is_valid_transition(new))
                with self.assertRaisesRegex(ValueError, "Invalid state transition!"):
                    manager.transition_to(new)
                with self.assertRaisesRegex(
                    ValueError, "Invalid previous entity state!"
                ):
                    manager.restore_previous_state(new)
                self.assertIs(manager.get_current_state(), old)
                old.exit.assert_not_called()

    def test_restore_previous_state_matrix(self):
        for source, target in product(self.STATES, repeat=2):
            with self.subTest(source=source, target=target):
                old, new = self.mock_state(source), self.mock_state(target)
                manager = OgreStateManager(MagicMock(), None, old)
                manager.restore_previous_state(new)
                old.exit.assert_called_once_with(manager)
                new.enter.assert_called_once_with(manager)
                self.assertIs(manager.get_current_state(), new)

    def test_update_delegation_and_reconnection(self):
        for name in self.STATES:
            with self.subTest(name=name):
                state = self.mock_state(name)
                manager = OgreStateManager(MagicMock(), None, state)
                game = MagicMock()
                manager.set_game_state(game)
                self.assertIs(manager.get_game_state(), game)
                self.assertIs(manager.get_current_state(), state)
                self.assertIs(manager.update(), state.update.return_value)
                state.update.assert_called_once_with(manager)
                state.enter.assert_called_once_with(manager)
                state.exit.assert_not_called()

    def test_real_rage_transition_and_undo(self):
        game, ogre, _ = self.make_world()
        base = ogre.get_info().attack
        base_speed = ogre.get_info().speed
        ogre.transition_entity_state(RagingState())
        self.assertEqual(ogre.get_entity_state_name(), "Raging")
        self.assertAlmostEqual(ogre.get_info().attack, base * 1.25)
        self.assertEqual(ogre.get_info().speed, base_speed + 3)
        self.assertEqual(len(self.rage_buffs(ogre)), 1)
        ogre.restore_previous_entity_state(OgreDefendingState())
        self.assertEqual(ogre.get_info().attack, base)
        self.assertEqual(ogre.get_info().speed, base_speed)
        self.assertEqual(self.rage_buffs(ogre), [])
        ogre.restore_previous_entity_state(RagingState())
        self.assertAlmostEqual(ogre.get_info().attack, base * 1.25)
        self.assertEqual(ogre.get_info().speed, base_speed + 3)
        self.assertEqual(len(self.rage_buffs(ogre)), 1)

    def test_real_memento_round_trip_all_states(self):
        for name in self.STATES:
            with self.subTest(name=name):
                game, ogre, _ = self.make_world()
                if name != "Defending":
                    ogre.transition_entity_state(ogre.create_entity_state(name))
                snapshot = ogre.create_memento()
                restored = Ogre(99, (0, 0))
                restored.restore(snapshot)
                restored.reconnect_state_manager(game)
                self.assertEqual(restored.create_memento(), snapshot)
                self.assertEqual(restored.get_entity_state_name(), name)
                self.assertEqual(len(self.rage_buffs(restored)), int(name == "Raging"))
                self.assertIs(
                    type(restored.create_entity_state(name)), self.STATES[name]
                )
                self.assertEqual(ogre.create_memento(), snapshot)

    def test_invalid_state_mementos_preserve_state(self):
        game, ogre, _ = self.make_world()
        ogre.transition_entity_state(RagingState())
        before = ogre.create_memento()
        for name in (None, "Fleeing", "Unknown"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    ogre.restore_state_manager(
                        Entity.StateManagerMemento(state_name=name), game
                    )
                self.assertEqual(ogre.create_memento(), before)
        with self.assertRaisesRegex(TypeError, "Invalid State Manager memento"):
            ogre.restore_state_manager(None, game)
        self.assertEqual(ogre.create_memento(), before)

    def test_real_rage_pursuit_beyond_detection(self):
        game, ogre, player = self.make_world((12, 2))
        ogre.update_single_stat("Health", 50)
        ogre.update_entity_state()
        self.assertEqual(ogre.get_entity_state_name(), "Raging")
        before = ogre.get_info().position
        ogre.update_entity_state()
        after = ogre.get_info().position
        self.assertGreater(after[0], before[0])
        self.assertEqual(ogre.get_entity_state_name(), "Raging")
        self.assertEqual(len(self.rage_buffs(ogre)), 1)

    def test_real_rage_attack_and_recovery(self):
        game, ogre, player = self.make_world((3, 2))
        ogre.update_single_stat("Health", 50)
        ogre.update_entity_state()
        before = player.get_info().health
        ogre.update_entity_state()
        self.assertLess(player.get_info().health, before)
        ogre.update_single_stat("Health", ogre.get_info().max_health / 2)
        ogre.update_entity_state()
        self.assertEqual(ogre.get_entity_state_name(), "Attacking")
        self.assertEqual(self.rage_buffs(ogre), [])


if __name__ == "__main__":
    unittest.main()
